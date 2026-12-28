# 2026-12-29 — End-to-end 20MB stream maxRSS benchmark, ephemeral Postgres CI suite and Swift state machine

แหล่ง Gemini รอบ 14 (29 ธ.ค. 2026) ต่อจาก [รอบ 13](2026-12-29-single-pass-sha256-rls-ci-swift-reader.md). Node.js benchmark เป็น GEMINI-REPORTED SANDBOX EXECUTION; Postgres CI และ Swift เป็น UNEXECUTED. ไม่แก้ production, ไม่ย้าย owner.

## 1. End-to-end file-stream benchmark

Input file สร้างนอก subprocess ที่วัด; createReadStream highWaterMark=65536 เทียบ readFileSync, Gemini รายงานว่าใช้ validator เดียวกัน (BOM rejection, fatal UTF-8, surrogate, per-object duplicate keys) และ incremental SHA-256 ของ representation bytes. Linux process.resourceUsage().maxRSS หน่วย KiB แปลงเป็น MiB.

| Input bytes | Stream ms / maxRSS MiB | Full ms / maxRSS MiB | SHA-256 match |
|---:|---:|---:|---|
| 1,057,791 | 57.06 / 57.62 | 44.58 / 57.62 | true |
| 8,077,791 | 133.64 / 57.62 | 215.42 / 57.62 | true |
| 20,477,791 | 286.13 / 57.62 | 435.67 / 112.20 | true |

Full digest ตามลำดับที่ Gemini ให้:
~~~text
cabac537a7e51663356f068b91b1b877fe369ed5b697fce3b5e597f41ee215e3
f7365739e014de1a613152d547f1b2654d331b58764e0839d91bc4d76b8847dc
ef856393e2681ca7ff46c497891ead8e7c3f9fd132354a844207082d58c7fc10
~~~
ผลใหม่เปลี่ยนข้อสรุปจากรอบ 13: เมื่อ input ไม่ materialize ใน measured subprocess, reported stream path ที่ 20 MB เร็วกว่า 1.52 เท่า และ maxRSS ลด 54.58 MiB หรือ 48.6%. ที่ 1 MB กลับช้ากว่าและ memory เท่ากัน. ขอบเขต: fixture นี้เท่านั้น; source benchmark/fixture file ไม่ได้ส่งมาในผล ไม่อ้างเป็นการรับรอง OS/browser/device อื่นหรือ arbitrary huge objects.

## 2. Ephemeral Postgres CI: executable direction (unexecuted)

ใช้ SQL seed/roles/RLS/function จาก [round 13 §1](2026-12-29-single-pass-sha256-rls-ci-swift-reader.md). ตัวอย่าง workflow ที่ Gemini ให้เพื่อรัน PostgreSQL 17 service:
~~~yaml
name: Lab RLS Epoch Harness (Ephemeral PG)
on: workflow_dispatch
permissions:
  contents: read
jobs:
  verify-rls:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    services:
      postgres:
        image: postgres:17
        env:
          POSTGRES_PASSWORD: ephemeral_ci_only
          POSTGRES_DB: iris_lab
        ports:
          - 5432:5432
        options: >-
          --health-cmd pg_isready
          --health-interval 5s
          --health-timeout 3s
          --health-retries 10
    steps:
      - name: Run RLS harness
        env:
          PGPASSWORD: ephemeral_ci_only
          PG_URL: postgres://postgres@localhost:5432/iris_lab
        run: bash tests/rls_2session_assert.sh
~~~
ค่ารหัสด้านบนเป็น dummy ของ local disposable test service เท่านั้น, ไม่ใช่ secret จริง. YAML ที่ Gemini ส่งขาด checkout step จึงยังไม่ self-contained. SQL seed ต้องจัดเก็บคู่ script ใน lab หรือใช้ checkout ที่อนุญาต; ห้ามเรียก production.

~~~bash
#!/usr/bin/env bash
set -euo pipefail
psql "$PG_URL" -v ON_ERROR_STOP=1 -f tests/rls_harness_2session.sql
q() {
  psql "$PG_URL" -tA -q -v ON_ERROR_STOP=1 \
    -c "BEGIN; SET LOCAL ROLE app_caller; SET LOCAL app.subject_id='$1'; SELECT allowed, COALESCE(acl_epoch::text,'NULL'), fresh FROM lab.read_policy_and_epoch('$2',$3); COMMIT;"
}
test "$(q alice s1 1)" = "t|1|t"
test "$(q bob s1 1)" = "f|NULL|f"
test "$(q alice missing 1)" = "f|NULL|f"
test "$(q eve s1 1)" = "f|NULL|f"
psql "$PG_URL" -v ON_ERROR_STOP=1 -c "BEGIN; UPDATE lab.scope_acl_epochs SET acl_epoch=acl_epoch+1 WHERE scope_id='s1'; ROLLBACK;"
test "$(q alice s1 2)" = "t|1|f"
psql "$PG_URL" -v ON_ERROR_STOP=1 -c "BEGIN; UPDATE lab.scope_acl_epochs SET acl_epoch=acl_epoch+1 WHERE scope_id='s1'; SELECT pg_sleep(1.5); COMMIT;" &
PID=$!
sleep 0.3
test "$(q alice s1 2)" = "t|1|f"
wait "$PID"
test "$(q alice s1 2)" = "t|2|t"
echo ALL_RLS_CASES_PASSED
~~~

จัดรูปจากผล Gemini โดยเพิ่ม -q ให้ query output ไม่มี command tags; ยังไม่ได้รัน. Fixed sleep ไม่ใช่ deterministic synchronization proof; ให้ใช้ barrier/transaction signal ใน fixture ต่อไป. การอัปเดต epoch ตัวอย่างอย่างเดียวไม่พิสูจน์ atomic policy+epoch mutation; owner transaction ต้องทำทั้งสองจริง. Parameters ใน fixture เป็นค่าคงที่ ไม่ส่ง untrusted input เข้า string SQL. ไม่มี CI run receipt.

## 3. Swift incremental byte/token state machine (unexecuted)

Gemini ส่ง StrictJsonStreamFSM ใช้ CryptoKit.SHA256, ScalarKey([UInt32]), UTF8 carry สูงสุด 3 bytes, BOM prefix buffer, stack ของ object/array, Set<ScalarKey> ต่อ object, pending escape/surrogate, maxKeyScalars=4096. ส่วนประกอบที่ส่งมาคือ candidate ไม่ใช่ compiler-tested code. สาระสำหรับต่อ implementation:
~~~swift
import Foundation
import CryptoKit

struct ScalarKey: Hashable {
    let scalars: [UInt32]
}

enum JcsStreamError: Error {
    case utf8BomRejected, malformedUtf8, unpairedSurrogate
    case duplicateKey, unexpectedContainerEnd, truncatedInput
}

// Extracted from Gemini candidate design; state declarations only.
final class StrictJsonStreamState {
    var hasher = SHA256()
    var bomBuf: [UInt8] = []
    var bomDone = false
    var utf8Carry: [UInt8] = []
    struct Frame {
        var isObj: Bool
        var keys: Set<ScalarKey>
        var expectKey: Bool
    }
    var stack: [Frame] = []
    var inStr = false, inKey = false, pendingEsc = false
    var uHex: [UInt8] = []
    var pendingHigh: UInt16? = nil
    var keyScalars: [UInt32] = []
    let maxKeyScalars = 4096
}
~~~
ตัว code ที่ Gemini แสดงยังมีช่องว่างเชิง implementation ที่ส่งผลต่อการใช้จริง: unicode escape เริ่มด้วย uHex.removeAll แล้วไม่มี explicit hex-mode flag จึงไม่เก็บ hex digit แรกอย่างถูกต้อง; simple escapes ถูก append เป็น raw character (เช่น n ไม่ใช่ newline). Stack ไม่ตรวจ JSON grammar เต็มรูปแบบ. ต้องแยก escape FSM (normal/escape/uhex/high-surrogate-await-low), strict UTF-8 state, EOF completion, all object token grammar; limit maxKeyScalars เป็น resource-budget ของ adapter ไม่ใช่ architecture gate หรือ JCS standard limit, และไม่ได้จำกัด total distinct keys. ไม่ถือ candidate นี้ usable จนแก้และรัน conformance ใหม่. ยังไม่ compile/runtest ใน Swift.

## 4. Integration relationship

~~~text
Existing Native/Cloud reader
 -> stream input representation bytes
 -> strict token validation + incremental SHA-256
 -> existing owner storage / receipt
 -> existing workflow runner: reuse by actual dependency graph
 -> policy owner: fresh authorization only where needed
~~~

แนวทางนี้ไม่เพิ่มเจ้าของสถานะหรือรวม lifecycle; read path และ compute path ใช้ข้อมูลเดิมตาม contract. แหล่ง: [Node.js process resourceUsage](https://nodejs.org/api/process.html#processresourceusage), [nodejs issue #44332](https://github.com/nodejs/node/issues/44332), [Apple SHA256](https://developer.apple.com/documentation/cryptokit/sha256), [Apple SHA256.Digest](https://developer.apple.com/documentation/cryptokit/sha256/digest), [GitHub PostgreSQL service container](https://docs.github.com/actions/guides/creating-postgresql-service-containers). แหล่งที่ใช้ต่อ ไม่ได้อ้างว่าไอรินเปิดทวนทุกลิงก์.

## รอบ 15

1. Sweep chunk size ใหม่ 16 KiB / 64 KiB / 256 KiB / 1 MiB กับ 20MB fixture, ใช้ full digest และ same parser contract.
2. Resource budgeting ต่อ adapter ตาม memory/capabilities จริง (max depth, object keys, total input), ไม่กำหนด global restrictions; แก้ escape state และ grammar เพื่อต่อ Swift/JS conformance.
3. Single-page integration map รวมความรู้ทั้งหมดรอบ 7–14 กับ CK, Supabase RLS, GitHub Runner, Native Swift/iOS และ canonical owner data. เลือกจุด implement จริง ไม่วน audit.
