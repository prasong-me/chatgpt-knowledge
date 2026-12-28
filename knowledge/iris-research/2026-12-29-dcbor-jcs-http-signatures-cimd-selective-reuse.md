# 2026-12-29 — Cross-language dCBOR/JCS, RFC 9421 transport signatures, CIMD/MRTR nonces and selective reuse

**GEMINI-REPORTED RESEARCH / EXPERIMENTAL PROPOSAL (รอบ 8)** — ต่อยอดจาก [Partition frontiers, wire bytes and stateless MRTR](2026-12-29-partition-frontiers-wire-bytes-stateless-handles.md) และ [Snapshot-bound inputs and selective reuse](2026-12-29-snapshot-bound-inputs-selective-reuse.md). บันทึกจากคำตอบ Gemini ลำดับ 58 ที่เสร็จจริงในห้องเดิม; ไม่ใช่การ deploy ไม่ใช่การเปลี่ยนโครงสร้าง/สิทธิ์เดิม และไม่ถือว่าผลทดลองที่ Gemini รายงานเป็นผลทดสอบอิสระของ Dot.

## 1. Interoperability ข้ามภาษา และ selective reuse ของชุดข้อมูล

Gemini รายงานแหล่งค้นใหม่ ได้แก่ [BlockchainCommons/BCSwiftDCBOR](https://github.com/BlockchainCommons/BCSwiftDCBOR), [BlockchainCommons/bc-dcbor-ts](https://github.com/BlockchainCommons/bc-dcbor-ts), [RFC 8785](https://www.rfc-editor.org/info/rfc8785/), [RFC 8949](https://www.rfc-editor.org/info/rfc8949/), และ [cross-language JCS conformance vectors](https://github.com/chopmob-cloud/algovoi-jcs-conformance-vectors). ตัวอย่าง dCBOR Swift/TypeScript ยังเป็น candidate ที่ต้องเทียบกับ version และ test vectors จริง ไม่ใช่ข้อกำหนดเปลี่ยน format ปัจจุบัน.

ความสัมพันธ์กับผล Python/TypeScript ก่อนหน้า: duplicate JSON keys อาจสูญหายก่อนถึง canonicalizer ถ้า parser สร้าง map ทันที; property order ของ JCS ใช้ UTF-16 code units ไม่ตรงกับ Python code point ordering เสมอ. ต้องแยก byte validation ที่ boundary จากการเลือก canonicalizer. ไม่ใช้ Python sorted keys อย่างเดียวแทน JCS conformance หรือแก้ hash เก่า.

### ตัวอย่าง selective key จาก Gemini (fixture, ไม่ใช่ implementation production)

```python
import hashlib, json

def utf16_key_sort(d: dict) -> dict:
    return {k: d[k] for k in sorted(d.keys(), key=lambda s: s.encode("utf-16-be"))}

def snapshot_task_key(files: dict[str, str], watched_files: list[str], watched_dirs: list[str]) -> str:
    order = lambda s: s.encode("utf-16-be")
    blobs = {p: files[p] for p in sorted(watched_files, key=order)}
    dirs = {
        d: sorted((p for p in files if p.startswith(d)), key=order)
        for d in sorted(watched_dirs, key=order)
    }
    raw = json.dumps(utf16_key_sort({"blobs": blobs, "dirs": dirs}),
                     separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:12]
```

**Gemini-reported fixture results (ไม่รันซ้ำ):**
- Snapshot 1: docs/a.md, docs/b.md, README.md → k1=f59ace210e9d.
- Snapshot 2: README.md เปลี่ยนแต่ไม่ได้อยู่ใน watched set → k2=f59ace210e9d; ผลเดิมยังใช้ได้ตาม fixture.
- Snapshot 3: เพิ่ม docs/c.md ใน watched directory → k3=a8c90374f538; discovery membership เปลี่ยน.

ตัวอย่างนี้ทำให้เห็นความต่างของ content dependency กับ directory membership. Pin `snapshot_commit_sha` ก่อนอ่านเพื่อรักษา provenance; ไม่จำเป็นต้องใส่ SHA ทั้ง repo ลง selective reuse key เพราะ commit ที่เปลี่ยนไฟล์ไม่เกี่ยวข้องจะ invalidate เกินจำเป็น. Fixture ข้างต้นคืน digest ตัด 12 hex เพื่อแสดงผลเท่านั้น; ไม่ใช่ signature, ไม่ใช่ full artifact digest หรือ JCS implementation เต็ม. การพบสมาชิกใหม่ต้องคำนวณใหม่เฉพาะงานที่ scope ของ discovery ครอบคลุมสมาชิกนั้น.

## 2. HTTP message signatures ต่างจาก artifact identity

Gemini ศึกษา [RFC 9421](https://www.rfc-editor.org/rfc/rfc9421.html) และ [RFC 9530](https://httpwg.org/specs/rfc9530.html): Signature-Input / Signature ใช้ label แยกผู้ลงนาม; Message signature ครอบคลุมส่วนของ HTTP message ตามที่ระบุ. Content-Digest ผูก bytes ของ message content; Repr-Digest ผูก selected representation. Artifact envelope แบบ DSSE ผูกประเภทกับ original bytes และมี source snapshot reference แยกจาก transport.

ตัวอย่าง Header Profile ที่ Gemini ร่าง (ค่าทุกอย่างเป็นตัวอย่างสังเคราะห์):

```http
POST /mcp HTTP/1.1
MCP-Protocol-Version: 2026-07-28
Mcp-Method: tools/call
Mcp-Name: resume_work
Content-Type: application/json
Content-Digest: sha-256=:<base64-wire-bytes>:
Repr-Digest: sha-256=:<base64-full-artifact-bytes>:
Signature-Input: origin=("@method" "@authority" "@path" "mcp-method" "mcp-name" "content-type" "content-digest" "repr-digest");alg="ed25519";created=1766941200;keyid="worker-ed25519-01"
Signature: origin=:<base64-sig>:
```

หน้าที่ต่อกับโครงสร้างเดิม: proxy อาจเพิ่ม signature label ของตัวเองตามส่วนที่ตนรับรองได้; ไม่ควรตีความว่าลายเซ็น origin ยัง valid ต่อ message ที่เปลี่ยน covered component เช่น Content-Digest โดยอัตโนมัติ. ถ้าตัวกลางเปลี่ยน bytes ที่ส่ง ให้แยกการรับรอง transport ใหม่จากหลักฐาน original representation/DSSE ที่ owner ถือ. ชื่อ tool และ header ด้านบนเป็นตัวอย่างในการศึกษา protocol ตาม revision ที่ระบุ ไม่ได้ยืนยันว่า endpoint ปัจจุบันของ IRIS รองรับแล้ว.

## 3. CIMD, single-use MRTR nonce และ owner transaction

แหล่งที่ Gemini ใช้: [MCP Client Registration 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/client-registration), [Authorization Tutorial](https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/authorization), [PostgreSQL INSERT](https://www.postgresql.org/docs/current/sql-insert.html) และ [CREATE INDEX](https://www.postgresql.org/docs/current/sql-createindex.html).

CIMD ใช้เอกสาร metadata ที่อ้างโดย HTTPS client ID ตาม contract; client identity metadata มีอายุ cache และขอบเขตการตรวจที่ต่างจาก execution result. MRTR requestState ที่ต้องรับคืนผ่าน client มี state identity และอายุของมันเอง. กลไก atomic insert/unique constraint เป็นแบบหนึ่งสำหรับบังคับใช้ครั้งเดียวเมื่อการกระทำกำหนด one-time consumption; ไม่ใช่ข้อกำหนดให้ทุก lookup หรือ retry เป็น single-use.

ตัวอย่าง SQL ที่ Gemini ร่าง (experimental, ยังไม่ได้ใช้บน owner database):

```sql
CREATE TABLE IF NOT EXISTS mrtr_nonces (
  nonce text NOT NULL,
  scope_id text NOT NULL,
  work_id text NOT NULL,
  client_id text NOT NULL,
  expires_at timestamptz NOT NULL,
  consumed_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (scope_id, nonce)
);
CREATE INDEX IF NOT EXISTS idx_mrtr_nonces_expires_at
  ON mrtr_nonces (expires_at);

-- ตัวอย่าง atomic consume ภายใน owner transaction
INSERT INTO mrtr_nonces (nonce, scope_id, work_id, client_id, expires_at)
VALUES ($1, $2, $3, $4, $5)
ON CONFLICT (scope_id, nonce) DO NOTHING;
```

rowcount แยกการอ้างใช้ nonce ใหม่ออกจากรายการที่มีอยู่แล้ว; ตรวจ scope, caller, eligibility และ expiry ตาม contract ก่อนดำเนิน side effect. จุดประกบคือ transaction ของ owner เดิมและ receipt: หาก retry หลัง commit ที่ผล delivery ขาด ให้ lookup ผลเดิมตาม authorization ที่ถูกต้องแทนการสั่ง compute ซ้ำ. การหมดอายุของ requestState ไม่ใช่การหมดอายุของ historical receipt. ไม่ได้เพิ่มตารางนี้จริงหรือเสนอให้แทน CK ledger.

## 4. ความรู้ที่เพิ่ม/ตัวอย่างใช้ต่อ

- ใช้ immutable source ref เพื่อประกอบ input snapshot แล้วแยก content+membership dependency สำหรับ selective result reuse; ไม่ invalidate ทุก Atom เมื่อ branch มี commit ใหม่.
- แยก transport signature ออกจาก evidence/representation ที่ owner เก็บ, ใช้ byte contracts ตามหน้าที่ของ adapter.
- CIMD metadata freshness กับ nonce consumption เป็นคนละ state จาก completed work receipt; กลไกนี้ทำให้ worker สามารถกลับมาทำต่อแบบ stateless โดยไม่ต้องถือ session ไว้เอง.

รอบ 9 ที่ Gemini ตั้งต่อ: (1) hybrid Git + PostgreSQL input manifest ที่คง snapshot boundary แต่ละ owner โดยไม่ถือ distributed lock; (2) duplicate-key rejection ระดับ token/bytes ก่อน canonicalization ข้าม Edge/Python/Swift; (3) แยก execution reuse จาก authorization freshness เมื่อ ACL, redirect URIs หรือ JWKS เปลี่ยน. ควรนำผลวิจัยใหม่ไปประกบส่วนเดิมและสร้างตัวอย่างที่อ่านผลได้จริง.

บันทึกนี้เป็นผล Gemini รอบ 8 ที่ Dot นำมาเขียนลง GitBook กลางผ่าน GitHub MCP ไม่ใช่ Gemini push เอง. ไม่มีการเรียก production database, สร้าง auth flow หรือเปลี่ยนระบบเดิม.
