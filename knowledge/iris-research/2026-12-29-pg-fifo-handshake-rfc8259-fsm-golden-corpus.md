# 2026-12-29 — Zero-sleep PG FIFO handshake, RFC 8259 primitive FSM and Python/Node golden corpus

ต่อจาก [แผนผัง integration รอบ 15](2026-12-29-chunk-sweep-strict-fsm-integration-map.md). Gemini รอบ 16 รายงาน Node primitive FSM 9/9 และ Python/Node byte parity; PostgreSQL/Swift UNEXECUTED. ไอรินสร้างไฟล์ corpus จากผลจริงและคำนวณ exact digests จาก bytes ใน Cloud ให้เป็นชิ้นงานส่งต่อได้จริง. ไม่แก้ production.

## 1. PostgreSQL FIFO handshake (candidate, not executed)

Gemini ส่ง script ใช้ FIFO A_READY/A_GO แทน sleep: A ทำ revoke active Alice และ bump epoch ใน tx เดียว, signal UPDATED; B อ่าน old snapshot แล้ว signal GO; A rollback หรือ commit; B อ่านใหม่. Baseline seed/function อยู่ใน [round 13](2026-12-29-single-pass-sha256-rls-ci-swift-reader.md).

~~~bash
#!/usr/bin/env bash
# Experimental only: isolated DB, seeded with round-13 SQL.
set -euo pipefail
: "$PG_URL"
psql "$PG_URL" -v ON_ERROR_STOP=1 -f tests/rls_harness_2session.sql
fifo_dir="$(mktemp -d)"
A_READY="$fifo_dir/ready"
A_GO="$fifo_dir/go"
mkfifo "$A_READY" "$A_GO"
trap 'rm -rf "$fifo_dir"' EXIT

read_alice() {
  psql "$PG_URL" -q -tA -v ON_ERROR_STOP=1 \
    -c "BEGIN; SET LOCAL ROLE app_caller; SET LOCAL app.subject_id='alice'; SELECT allowed, COALESCE(acl_epoch::text,'NULL'), fresh FROM lab.read_policy_and_epoch('s1',$1); COMMIT;"
}
test "$(read_alice 1)" = "t|1|t"
(
 psql "$PG_URL" -v ON_ERROR_STOP=1 <<SQL
BEGIN;
UPDATE lab.scope_acl_epochs SET acl_epoch=acl_epoch+1 WHERE scope_id='s1';
UPDATE lab.scope_members SET revoked_at=now() WHERE scope_id='s1' AND subject_id='alice';
\! echo UPDATED_1 > "$A_READY"
\! read -r _ < "$A_GO"
ROLLBACK;
SQL
) &
PID1=$!
read -r _ < "$A_READY"
test "$(read_alice 2)" = "t|1|f"
echo GO > "$A_GO"
wait "$PID1"
test "$(read_alice 2)" = "t|1|f"

(
 psql "$PG_URL" -v ON_ERROR_STOP=1 <<SQL
BEGIN;
UPDATE lab.scope_acl_epochs SET acl_epoch=acl_epoch+1 WHERE scope_id='s1';
UPDATE lab.scope_members SET revoked_at=now() WHERE scope_id='s1' AND subject_id='alice';
\! echo UPDATED_2 > "$A_READY"
\! read -r _ < "$A_GO"
COMMIT;
SQL
) &
PID2=$!
read -r _ < "$A_READY"
test "$(read_alice 2)" = "t|1|f"
echo GO > "$A_GO"
wait "$PID2"
test "$(read_alice 2)" = "f|NULL|f"
echo ZERO_SLEEP_FIFO_HANDSHAKE_PASSED
~~~

จัดรูปจาก code Gemini: ใช้ mktemp directory แทน mktemp -u และ -q สำหรับ assertion output. ยังไม่มี PG execution. เป็น deterministic success-path concept; ต้องมี timeout/child cleanup หาก session fail ก่อน signal เพื่อไม่ค้าง FIFO. ไม่ใช้ connection production, ไม่อ้างว่า grant หรือ current policy ถูกแก้.

## 2. Primitive grammar FSM (Gemini-reported execution)

เพิ่ม number states MINUS/ZERO/INT/DOT/FRAC/E/ESIGN/EXP; literal true,false,null; delimiter/EOF/root completion. Node v18.20.4, chunk 2 bytes; 9/9 ตามรายงาน:

| Fixture | Verdict |
|---|---|
| {"n":-0.5e-2,"z":0e0,"t":true,"f":false,"u":null} | ACCEPT |
| true + space | ACCEPT |
| {"n":01} | INVALID_NUMBER_LEADING_ZERO |
| - | INVALID_NUMBER |
| 1. | INVALID_NUMBER |
| 1e+ | INVALID_NUMBER |
| tru | INVALID_LITERAL |
| nullx | INVALID_LITERAL |
| 1.23 true | REJECT |

Mixed primitive 1,088,900 bytes / 25,000 rows / 64KiB = 91.00 ms. ตัว FSM source เต็มไม่ได้ให้มาในคำตอบ; หลังทดสอบ 9 cases ยังต้องส่ง module ที่นำมาใช้ได้จริง. RFC 8259 syntax valid ไม่รับรอง I-JSON/JCS number semantics หรือ application schema; แยกหน้าที่ parser, canonicalizer, owner semantic contract.

## 3. Golden corpus: actual reusable fixture

[golden-corpus-r16.json](fixtures/golden-corpus-r16.json) บันทึกเป็น JSON actual artifact ใน GitBook กลาง; blob 3d947f9c3f974c1524b182e1a4b655660b7562ac, commit a47f2870decb08164d903079e914ac3b219bf041. เนื้อหา exact raw payload ไม่มี newline:
~~~json
{"blobs":{"docs/a.md":"sha256:aaa"},"dirs":{"docs/":["docs/a.md"]},"scope":"s1"}
~~~
payload_type: application/vnd.in-toto+json; 80 UTF-8 bytes; DSSE PAE 122 bytes.

| Field | Exact value |
|---|---|
| payload_sha256 | 0961a877d1e33b1c968d414eab06400d07b33687ce67adc8c00d60a6de21e908 |
| RFC 9530 Repr-Digest | sha-256=:CWGod9HjOxyWjUFOqwZADQezNofOZ63IwA1gpt4h6Qg=: |
| DSSE PAE SHA-256 | 0cc9d714852297465e2fab7f60e656015dd11abe1d4e543ad6c1bd15e9205fdc |

Gemini รายงาน Python 3.11.2 และ Node v18.20.4 ตรงทั้งสาม. ไอรินคำนวณจาก bytes ที่ได้รับจริงใน Python: exact matching ทั้งสาม และบันทึก fixture ข้างต้น (ไม่ใช่การยืนยัน signature). ตัวอย่างสำหรับใช้ corpus:
~~~python
import base64, hashlib, json
from pathlib import Path
v = json.loads(Path("fixtures/golden-corpus-r16.json").read_text(encoding="utf-8"))
p = v["payload_utf8"].encode("utf-8")
t = v["payload_type"].encode("utf-8")
pae = b"DSSEv1 " + str(len(t)).encode() + b" " + t + b" " + str(len(p)).encode() + b" " + p
d = hashlib.sha256(p).digest()
assert len(p) == v["payload_length"]
assert d.hex() == v["payload_sha256"]
assert "sha-256=:" + base64.b64encode(d).decode() + ":" == v["repr_digest"]
assert hashlib.sha256(pae).hexdigest() == v["pae_sha256"]
~~~
snapshot_task_key ยังไม่มีค่าจริงใน Gemini result จึงเป็น null ใน fixture; sha256:aaa เป็น placeholder ไม่ใช่ actual blob or owner receipt. ต้องกำหนด task-key domain separations จาก contract จริงก่อนใช้. Swift parity ยังไม่ run. ไม่ถือ payload digest = DSSE signature, ไม่ถือ raw digest = canonicalization.

## 4. Boundaries

- Workflow Manual read-only runner ≠ iris-core-runtime; ความสัมพันธ์ข้าม repo ยังไม่ใช่ live E2E.
- CK checkpoint ≠ existing IRIS evidence ledger; derived cache GC ไม่แตะ owner evidence.
- Native cursor ≠ owner sequence; expired device cursor ต้อง refetch เท่านั้น.
- Authorization owner แยกจาก cache/reuse.

แหล่ง: [RFC 8259](https://www.rfc-editor.org/rfc/rfc8259#section-6), [RFC 9530](https://www.rfc-editor.org/rfc/rfc9530), [DSSE PAE](https://github.com/secure-systems-lab/dsse/blob/master/protocol.md), [Apple CryptoKit SHA256](https://developer.apple.com/documentation/cryptokit/sha256), [PostgreSQL RLS](https://www.postgresql.org/docs/current/ddl-rowsecurity.html).

## รอบ 17

ต่อจาก artifact ที่บันทึกจริง: 1) ephemeral Ed25519 sign PAE ใน Python → Node verify, no production key; 2) RFC 9421 signatures with proxy gzip mutation and digest distinctions; 3) ขยาย corpus ให้ครบ actual snapshot task key + signature/verification metadata and reusable executable source, ไม่เขียนทับ fixture R16.
