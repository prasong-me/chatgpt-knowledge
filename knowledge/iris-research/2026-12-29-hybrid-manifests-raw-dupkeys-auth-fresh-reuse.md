# 2026-12-29 — Hybrid Git+Postgres manifests, raw duplicate-key guards and auth-fresh reuse

**GEMINI-REPORTED RESEARCH / EXPERIMENTAL PROPOSAL (รอบ 9)** — ผลใหม่ในห้อง Gemini เดิม ลำดับ 59 ต่อจาก [Cross-language dCBOR/JCS, HTTP signatures, CIMD/MRTR and selective reuse](2026-12-29-dcbor-jcs-http-signatures-cimd-selective-reuse.md) และ [Snapshot-bound inputs](2026-12-29-snapshot-bound-inputs-selective-reuse.md). ผลทดลองที่ระบุเป็นรายงานจาก Gemini ไม่ได้อ้างว่ารัน production หรือทดสอบซ้ำโดย Dot; ไม่เปลี่ยน Storage Lifecycle หรือติดตั้งระบบใหม่.

## 1. Hybrid Git + Postgres input manifest: independent owner snapshots

Gemini ค้น PostgreSQL MVCC snapshot functions `pg_current_snapshot()`, `pg_snapshot_xmin()`, `pg_snapshot_xmax()`, `pg_snapshot_xip()`, `pg_export_snapshot()` ([PostgreSQL function documentation](https://www.postgresql.org/docs/current/functions-info.html), [synchronizing snapshots](https://www.postgresql.org/docs/current/functions-admin.html#FUNCTIONS-SNAPSHOT-SYNCHRONIZATION), [pgpedia explanation](https://pgpedia.info/p/pg_current_snapshot.html)). ค่า snapshot ในรูป xmin:xmax:xip_list เล่าขอบเขต visibility ภายใน Postgres. ไม่ใช่ timestamp ที่สร้าง global consistent cut ระหว่าง Git และ database และไม่ใช่ historical row backup. การเปรียบกับ xmin อย่างเดียวไม่ได้พิสูจน์ผล commit ของ transaction ที่ abort; ต้องอ้าง actual rows/owner revision ที่อ่านใน transaction นั้น.

ตัวอย่างข้อมูลที่ Gemini ร่างสำหรับงานที่ใช้ทั้ง source files และ database rows:

```json
{
  "contract": "iris.hybrid_input_manifest.v0.1",
  "cut_mode": "independent_owner_snapshots",
  "inputs": {
    "git": {
      "owner": "github_repository",
      "repo": "example-org/example-repo",
      "snapshot_commit_sha": "0123456789abcdef0123456789abcdef01234567",
      "blobs": {"docs/a.md": "sha256:..."},
      "dirs": {"docs/": ["docs/a.md", "docs/b.md"]}
    },
    "postgres": {
      "owner": "ck_owner_db",
      "scope_id": "scope-demo-01",
      "pg_snapshot": "795:799:795,797",
      "ck_sequence": 42,
      "ck_entry_hash": "sha256:...",
      "rows_read": [{"table": "items", "pk": "item-7", "row_rev": 3, "xid8": "791"}]
    }
  }
}
```

แต่ละ source adapter อ่านจากตำแหน่งที่ owner ยืนยันแยกกัน: Git pin immutable commit ก่อนอ่านทั้งชุด; Postgres อ่าน snapshot กับ row revision/digest ใน transaction ที่สอดคล้องกัน; manifest อ้างสองขอบเขตตามที่อ่านจริง. ไม่อ้าง 2PC หรือ atomic cut ข้ามระบบ. หากต้อง reconstruct exact input ในอนาคต ต้องมี owner-controlled immutable reference หรือ bytes ที่ยังใช้ได้ ไม่ใช่สรุปว่า snapshot text เปิดข้อมูลในอดีตกลับมาได้เอง. ข้อเสนอคือการต่อยอด provenance และ selective reuse ใน contract เดิม ไม่สร้าง storage owner ใหม่.

## 2. Duplicate JSON member detection ก่อน canonicalization

แหล่ง: [RFC 8259 §4](https://www.rfc-editor.org/rfc/rfc8259.html#section-4), [RFC 7493 §2.3](https://www.rfc-editor.org/rfc/rfc7493.html#section-2.3), [RFC 8785](https://www.rfc-editor.org/rfc/rfc8785.html), [ESLint JSON no-duplicate-keys](https://github.com/eslint/json/blob/main/docs/rules/no-duplicate-keys.md), [Swift OPA releases](https://github.com/open-policy-agent/swift-opa/releases).

I-JSON/JCS ต้องการ object member names ที่ไม่ซ้ำหลังถอด JSON escape. ตรวจแยก object boundary รวม object ใน array เพื่อไม่ถือว่า key ชื่อเดียวกันข้าม object เป็น duplicate. Swift String มี Unicode canonical equivalence ซึ่งอาจต่างจาก code-unit/code-point equality ของ runtime อื่น; จึงต้องรักษาสัญญา Unicode ของ format ที่เลือก ไม่ normalize ข้อมูลต้นฉบับอย่างเงียบ ๆ ก่อนตรวจ evidence.

### ตัวอย่าง Python ที่ Gemini รายงานว่าทดลองผ่าน 5/5

```python
import json

def reject_duplicate_keys(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"Duplicate JSON key after unescape: {k!r}")
        obj[k] = v
    return obj

# json.loads(raw_json, object_pairs_hook=reject_duplicate_keys)
```

| Input fixture | Gemini-reported result |
|---|---|
| {"a":1,"a":2} | REJECT |
| {"a":1,"\\u0061":2} | REJECT หลัง unescape |
| {"items":[{"id":1,"\\u0069d":2}]} | REJECT ใน nested array |
| {"source":{"id":"A"},"target":{"id":"B"}} | ACCEPT ต่าง object |
| {"Role":1,"role":2} | ACCEPT ต่างตัวพิมพ์ |

ผลทดลองนี้รายงานโดย Gemini ใน isolated Python fixture ไม่ได้ทดสอบ Edge, Swift, production หรือ JCS conformance ทั้งหมด. แนวทาง JS/TS คือ raw/token parser ที่รักษา stack ต่อ object, decode key escapes ก่อนเทียบและตรวจ syntax ตาม JSON grammar; `JSON.parse()` reviver อย่างเดียวไม่เห็น duplicate ที่ถูกทิ้งก่อน. Swift raw scanner เป็น candidate ที่ศึกษาเพิ่มเติม. ก่อนคำนวณ representation digest เลือก format/encoding ที่สอดคล้องกันและส่ง original bytes ตาม contract เดิม.

## 3. Execution reuse ≠ authorization freshness

Gemini พบแนวคิด Zanzibar zookie/consistency token ([Google Zanzibar paper](https://research.google/pubs/zanzibar-googles-consistent-global-authorization-system/)), freshness ของ JWKS/issuer metadata ([RFC 7517](https://www.rfc-editor.org/rfc/rfc7517.html), [RFC 9111 HTTP caching](https://www.rfc-editor.org/rfc/rfc9111.html), [OpenID signature keys draft](https://openid.net/specs/openid-signature-keys-1_0-00.html)). ใช้หลัก ACL consistency เพื่อให้ authorization decision เก่ากว่ารุ่นที่ต้องใช้ไม่ถูกนำกลับมาอนุญาตการอ่านใหม่. TTL zero เป็นค่าที่มีความหมาย ไม่ควรแทนด้วย default TTL เพราะเป็น falsy; unknown kid refresh/negative caching เป็นกลไกคนละหน้าที่กับ execution reuse.

Data flow ที่เสนอ: Client request → Existing Adapter/Authorization check กับ resource และ caller ปัจจุบัน → owner receipt lookup สำหรับ execution reuse key → ส่งผลเดิมที่ผู้เรียกยังมีสิทธิ์อ่าน (ไม่ re-compute) หรือดำเนินเฉพาะ dependency ที่เปลี่ยนตามหน้าที่เดิม. การ revoke permission เปลี่ยนสิทธิ์ส่งมอบ ไม่จำเป็นต้องลบผลเดิมหรือรัน compute ซ้ำ. ความรวดเร็วในการ revoke ขึ้นกับ actual authorization contract/consistency; ไม่อ้างว่า TTL หรือ zookie ทำให้ทุกระบบ revoke ทันทีโดยอัตโนมัติ.

## 4. ความสามารถใหม่และรอบถัดไป

- Hybrid manifest รักษาพิกัดจาก Git และ Postgres คนละ owner และ actual inputs ในงานข้ามระบบได้.
- Duplicate-member guard ที่ boundary ช่วยให้ decoded payload ที่ส่งข้ามภาษาไม่สูญความหมายก่อน JCS; example 5/5 เป็นผลรายงานของ Gemini.
- Two-key separation แยก reuse identity จากการอนุญาตเข้าถึงผล ณ เวลาส่งมอบ. คงผลสำเร็จใน owner store ไม่เพิ่ม compute เพียงเพราะ ACL/JWKS เปลี่ยน.

คำถามรอบ 10 ของ Gemini: (1) monotonic ACL revision ต่อ scope ใน owner transaction โดยไม่สร้าง Spanner/TrueTime, เทียบกับ actual policies เดิมก่อนคิด schema; (2) JS/TS zero-dependency token scanner กับ test vectors Unicode/nested และ benchmark แบบแยก; (3) dependency edges สำหรับ delta re-read เมื่อเปลี่ยนเฉพาะ Git หรือ Postgres row revision เพื่อทำงานเฉพาะส่วนที่ใช้ข้อมูลนั้น.

บทนี้คือผลจาก Gemini รอบ 9 ที่ Dot เขียนลงเล่มกลางและคงแหล่งที่เกี่ยวข้องไว้ ไม่ใช่ Gemini push เอง ไม่ใช่ deployment.
