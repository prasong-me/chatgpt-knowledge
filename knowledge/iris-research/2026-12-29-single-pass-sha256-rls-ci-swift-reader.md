# 2026-12-29 — Single-pass SHA-256 maxRSS, 2-session RLS CI harness and Swift scalar chunk reader

ผล Gemini รอบ 13 จาก [รอบ 12](2026-12-29-streaming-scanner-invoker-rls-cycle-gc.md). Node.js และ Python: GEMINI-REPORTED SANDBOX EXECUTION. PostgreSQL และ Swift: UNEXECUTED; ไม่มี runtime ใน Gemini sandbox. ไม่แก้ production หรือย้าย owner.

## 1. Ephemeral RLS harness (ยังไม่ได้รัน)

เพิ่ม RLS ฝั่ง epoch table เพื่อไม่เปิด epoch ของ scope ที่ caller ไม่มีสิทธิ์. ใช้ SECURITY INVOKER และให้ backend ที่เชื่อถือได้ตั้ง subject หลัง authenticate; custom setting ไม่ใช่หลักฐานตัวตนในตัวเอง. ตัวอย่าง SQL ของ Gemini (เฉพาะ database ทดลอง):
~~~sql
CREATE ROLE app_caller NOINHERIT LOGIN;
CREATE SCHEMA lab;
CREATE TABLE lab.scope_members (
  scope_id text NOT NULL, subject_id text NOT NULL,
  revoked_at timestamptz NULL, PRIMARY KEY(scope_id, subject_id)
);
CREATE TABLE lab.scope_acl_epochs (
  scope_id text PRIMARY KEY, acl_epoch bigint NOT NULL DEFAULT 1,
  updated_at timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE lab.scope_members ENABLE ROW LEVEL SECURITY;
ALTER TABLE lab.scope_members FORCE ROW LEVEL SECURITY;
ALTER TABLE lab.scope_acl_epochs ENABLE ROW LEVEL SECURITY;
ALTER TABLE lab.scope_acl_epochs FORCE ROW LEVEL SECURITY;
CREATE POLICY members_self_read ON lab.scope_members FOR SELECT TO app_caller
 USING (subject_id=current_setting('app.subject_id',true) AND revoked_at IS NULL);
CREATE POLICY epoch_member_read ON lab.scope_acl_epochs FOR SELECT TO app_caller
 USING (EXISTS(SELECT 1 FROM lab.scope_members m
                WHERE m.scope_id=scope_acl_epochs.scope_id));
GRANT USAGE ON SCHEMA lab TO app_caller;
GRANT SELECT ON lab.scope_members,lab.scope_acl_epochs TO app_caller;
INSERT INTO lab.scope_members(scope_id,subject_id,revoked_at)
 VALUES('s1','alice',NULL),('s1','bob',now());
INSERT INTO lab.scope_acl_epochs(scope_id,acl_epoch) VALUES('s1',1);
CREATE OR REPLACE FUNCTION lab.read_policy_and_epoch(p_scope_id text,p_req_epoch bigint)
RETURNS TABLE(allowed boolean,acl_epoch bigint,fresh boolean)
LANGUAGE sql STABLE SECURITY INVOKER AS $$
 SELECT EXISTS(SELECT 1 FROM lab.scope_members m WHERE m.scope_id=p_scope_id),
   (SELECT e.acl_epoch FROM lab.scope_acl_epochs e WHERE e.scope_id=p_scope_id),
   COALESCE((SELECT e.acl_epoch FROM lab.scope_acl_epochs e
             WHERE e.scope_id=p_scope_id)>=p_req_epoch,false);
$$;
~~~

Gemini ให้ตัวอย่างคำสั่ง psql:
~~~bash
# ใช้ connection ของฐานทดลองเท่านั้น
psql "$PG_URL" -c "BEGIN; SET LOCAL ROLE app_caller; SET LOCAL app.subject_id='alice'; SELECT * FROM lab.read_policy_and_epoch('s1',1); COMMIT;"
psql "$PG_URL" -c "BEGIN; SET LOCAL ROLE app_caller; SET LOCAL app.subject_id='bob'; SELECT * FROM lab.read_policy_and_epoch('s1',1); COMMIT;"
psql "$PG_URL" -c "BEGIN; SET LOCAL ROLE app_caller; SET LOCAL app.subject_id='alice'; SELECT * FROM lab.read_policy_and_epoch('missing',1); COMMIT;"
psql "$PG_URL" -c "BEGIN; SET LOCAL ROLE app_caller; SET LOCAL app.subject_id='eve'; SELECT * FROM lab.read_policy_and_epoch('s1',1); COMMIT;"
# Session A (owner): update epoch + commit.
# Session B (caller): read required epoch 2 after commit.
~~~
คาดหมาย alice true/1/true; bob revoked false/null/false; missing false/null/false; eve unauthorized false/null/false; after owner commit true/2/true. ยังไม่ใช่ automated concurrency assertion harness: ต้อง assert before/while/after commit และ rollback ด้วยหากใช้ยืนยัน atomicity; owner writes ต้องเปลี่ยน policy+epoch ใน transaction เดียวตามรอบก่อน. หลีกเลี่ยงเปิด DB credentials หรือ ability to set GUC ให้ end user. No database execution evidence in this round.

## 2. Incremental raw SHA-256 และ peak process RSS

Web Crypto digest เป็น one-shot; Node createHash.update(chunk) และ Cloudflare DigestStream (nonstandard) รองรับ incremental path. Digest อยู่บน representation bytes ตาม contract; ไม่ใช่ JCS digest โดยอัตโนมัติ.

~~~js
import {createHash} from "node:crypto";
const hash = createHash("sha256");
// skeleton: สำหรับ chunk ที่มาจาก stream จริง
// hash.update(chunk); scanner.update(chunk);
// เมื่อ EOF: scanner.finish(); const digest = hash.digest("hex");
~~~

Gemini รายงาน isolated subprocess Node v18.20.4, payload 5,827,791 bytes/65,000 objects:
| Mode | elapsed | maxRSS |
|---|---:|---:|
| streaming 64 KB chunks + scanner + hash | 160.85 ms | 67.63 MB |
| full decode + JSON.parse + hash | 126.14 ms | 64.80 MB |
Digest ทั้งคู่ตรงกันตามรายงาน (prefix da6d3beaa228ce52…; ไม่ได้ให้ full hex). ตัว producer materialize payload ใน process ก่อนแล้ว ดังนั้นวัด peak process RSS แบบนี้ไม่ได้แสดง memory saving ของ streaming; ใน fixture stream สูงกว่า full 2.83 MB. Full comparator ที่ใช้ JSON.parse อย่างเดียวไม่ได้ตรวจ duplicate key/strict surrogate เท่า stream จึงยังไม่ใช่ equivalent validator. ต้องวัด end-to-end จากไฟล์/network โดยไม่ materialize ล่วงหน้าและใช้ contract เดียวกันเพื่อเปรียบเทียบ.

## 3. Reverse-edge invalidation และ feedback ข้าม epoch

ผล Python 3.11.2 ที่ Gemini รายงาน:
~~~text
MUTATE_A_EP1_CHANGED = True
DIRTY = [(1, 'B'), (1, 'C')]
A_EP1_FULL_DIGEST_LEN = 71
EP2_A_PRESENT = True
~~~
D ไม่เกี่ยว; epoch 2 A ยังไม่ถูก invalidate เพราะ fixture จำกัด dirty propagation ไว้ภายใน epoch. ใช้ full digest เป็น reference, epoch-scoped DAG เฉพาะ computation ไม่ห้าม feedback ของ workflow. เมื่อ epoch 2 พึ่งผล epoch 1 ที่เป็น immutable identity เดิม จะรักษาประวัติไว้; หากผู้เรียกต้องการผลจาก revision ใหม่ ให้สร้าง execution ใหม่จาก resolved dependencies ไม่แก้ย้อนหลัง. อย่าตีความข้าม epoch เป็นห้าม dependency freshness โดยทั่วไป.

## 4. Swift native stream reader (unexecuted)

Gemini เสนอ Swift ScalarKey ใช้ array ของ scalar values แทน String equality ซึ่งมี canonical-equivalence behavior. ตัวอย่างปรับรูปจากคำตอบ:
~~~swift
import Foundation
import CryptoKit
struct ScalarKey: Hashable {
    let scalars: [UInt32]
    init(_ s: String) { self.scalars = s.unicodeScalars.map(\.value) }
}

func streamDigestAndValidate(url: URL) async throws -> String {
    var hasher = SHA256()
    var buffer = Data()
    buffer.reserveCapacity(65_536)
    var bomChecked = false
    let (bytes, _) = try await URLSession.shared.bytes(from:url)
    for try await b in bytes {
        buffer.append(b)
        if buffer.count >= 65_536 {
            if !bomChecked && buffer.count >= 3 {
                if buffer[0] == 0xEF && buffer[1] == 0xBB && buffer[2] == 0xBF {
                    throw NSError(domain:"iris.jcs", code:1,
                      userInfo:[NSLocalizedDescriptionKey:"UTF-8 BOM rejected"])
                }
                bomChecked = true
            }
            hasher.update(data:buffer)
            // Feed UTF-8 incremental decoder, token state machine/ScalarKey.
            buffer.removeAll(keepingCapacity:true)
        }
    }
    if !buffer.isEmpty { hasher.update(data:buffer) }
    return hasher.finalize().map { String(format:"%02x",$0) }.joined()
}
~~~
นี่คือ skeleton hash reader ไม่ใช่ complete validator: ต้องตรวจ prefix/final chunk สำหรับไฟล์เล็กกว่า 64 KiB ด้วย, validate HTTP status, handle incremental strict UTF-8 and JSON syntax, duplicate keys, invalid surrogate/EOF, digest only when validated. ไม่มี Swift compile evidence. ScalarKey หลัง successful scalar decode รักษา NFC/NFD distinct; malformed Unicode ต้อง reject ก่อน comparison.

## แหล่งเอกสาร

- [GitHub PostgreSQL service container](https://docs.github.com/actions/guides/creating-postgresql-service-containers), [PostgreSQL RLS](https://www.postgresql.org/docs/current/ddl-rowsecurity.html)
- [Node.js crypto](https://nodejs.org/api/crypto.html), [Node.js resourceUsage](https://nodejs.org/api/process.html#processresourceusage), [Cloudflare Web Crypto](https://developers.cloudflare.com/workers/runtime-apis/web-crypto/)
- [Apple URLSession.AsyncBytes](https://developer.apple.com/documentation/foundation/urlsession/asyncbytes), [String.unicodeScalars](https://developer.apple.com/documentation/swift/string/unicodescalars), [CryptoKit SHA256](https://developer.apple.com/documentation/cryptokit/sha256)
- [RFC 9530](https://www.rfc-editor.org/rfc/rfc9530). แหล่งอ้างอิงสำหรับทำต่อ ไม่อ้างว่าไอรินเปิดทวนทุกแหล่ง.

## รอบ 14

1. File/HTTP end-to-end streaming maxRSS measured with identical validation and input produced out-of-process, full SHA-256.
2. Ephemeral Postgres workflow YAML ที่ assert 5 cases และ interleaving แท้; no production configuration or secrets.
3. Swift state machine ที่สมบูรณ์กว่า skeleton รวม tiny file BOM, split UTF-8, EOF และ surrogate corpus; รันเมื่อมี toolchain จริง.
