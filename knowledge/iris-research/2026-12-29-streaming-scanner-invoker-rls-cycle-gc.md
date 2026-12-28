# 2026-12-29 — Streaming 5.56MB JSON scanner, SECURITY INVOKER RLS harness and 120-node DAG cycle/GC

ต่อจาก [round 11 — RLS epoch read, strict Uint8 scanner and projection atoms](2026-12-29-rls-epoch-read-uint8-scanner-early-cutoff.md). แหล่ง Gemini รอบ 12 ที่อ่านจริง 29 ธ.ค. 2026: ผลทดสอบ Node/Python เป็น GEMINI-REPORTED SANDBOX EXECUTION, SQL เป็น UNEXECUTED HARNESS. ไม่แก้ production, ไม่รันทดสอบเดิมซ้ำ.

## 1. Streaming JSON boundary

ใช้ TextDecoder แบบ fatal UTF-8 และ stream:true ข้าม chunk และ flush .decode() เมื่อสิ้นสุด เพื่อไม่ให้ truncated multibyte ผ่าน; เก็บ prefix 3 bytes เพื่อ reject BOM ที่ถูก split, string/key/escape/surrogate state ข้าม chunk, byte offset และ key set ต่อ object. ตัวอย่าง state flow ที่สกัดจากคำตอบ (ไม่ใช่ complete scanner source):
~~~text
ReadableStream<Uint8Array>
 → BOM-prefix handling (first 3 bytes)
 → streaming fatal UTF-8 decode + EOF flush
 → incremental JSON token state (object key sets, escape/surrogate)
 → result / precise byte reference
~~~

Gemini รายงานผล Node.js v18.20.4:
| Fixture | Chunk | ผล |
|---|---:|---|
| BOM EF / BB / BF + {} | 1 B | REJECT |
| {"😀":"ok"} | 2 B | ACCEPT |
| truncated F0 9F | 2 B | REJECT |
| {"\uD83D\uDE00":1,"😀":2} | 3 B | REJECT duplicate |
| {"a":"\uD800x"} | 4 B | REJECT lone high surrogate |
| {"é":1,"e\u0301":2} | 2 B | ACCEPT, no normalization |

6/6 ตรงคาดหมาย. Payload 5,827,791 bytes (~5.56 MiB), 65,000 nested objects:
| Path | Elapsed | Heap delta ที่รายงาน |
|---|---:|---:|
| streaming 64 KiB chunks | 176.65 ms | -0.57 MB |
| full decode + JSON.parse | 81.25 ms | +20.22 MB |

เป็น heap delta แบบก่อน/หลัง ไม่ใช่การวัด peak heap/RSS; ค่าติดลบอาจมาจาก GC. Full parse materializes object tree จึงไม่ใช่ equivalent validation implementation. ผลสนับสนุนการแยก byte stream จากการสร้าง object tree แต่ยังไม่รับรอง constant RAM หรือ bounded key storage สำหรับ object ที่มี key จำนวนมาก. ให้ใช้ byte offset จริงจาก raw chunk mapping ไม่ใช่ JS UTF-16 offsets; token/state ต้องรวม syntax validation ตาม contract. Gemini ไม่ได้แสดง source scanner เต็มในคำตอบรอบนี้.

## 2. Caller policy + epoch ใน local PostgreSQL harness

ไม่มี psql/postgres/initdb ใน Gemini sandbox จึงยังไม่ได้รัน SQL. จากรอบก่อนปรับไปที่ SECURITY INVOKER และ FORCE ROW LEVEL SECURITY โดยไม่เพิ่ม approval gate. ตัวอย่าง SQL ที่ Gemini เสนอ (local lab เท่านั้น):
~~~sql
CREATE ROLE app_caller NOINHERIT LOGIN;
CREATE SCHEMA IF NOT EXISTS lab;
CREATE TABLE lab.scope_members (
  scope_id text NOT NULL, subject_id text NOT NULL,
  revoked_at timestamptz NULL, PRIMARY KEY(scope_id,subject_id)
);
CREATE TABLE lab.scope_acl_epochs (
  scope_id text PRIMARY KEY, acl_epoch bigint NOT NULL DEFAULT 1,
  updated_at timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE lab.scope_members ENABLE ROW LEVEL SECURITY;
ALTER TABLE lab.scope_members FORCE ROW LEVEL SECURITY;
CREATE POLICY members_caller_read ON lab.scope_members
 FOR SELECT TO app_caller
 USING (subject_id=current_setting('app.subject_id',true) AND revoked_at IS NULL);
GRANT USAGE ON SCHEMA lab TO app_caller;
GRANT SELECT ON lab.scope_members,lab.scope_acl_epochs TO app_caller;
CREATE OR REPLACE FUNCTION lab.read_scope_policy_and_epoch(
 p_scope_id text,p_required_epoch bigint
) RETURNS TABLE(scope_id text,acl_epoch bigint,allowed boolean,fresh boolean)
LANGUAGE sql STABLE SECURITY INVOKER AS $$
 SELECT p_scope_id,COALESCE(e.acl_epoch,0),
  EXISTS(SELECT 1 FROM lab.scope_members m WHERE m.scope_id=p_scope_id),
  COALESCE(e.acl_epoch,0)>=p_required_epoch
 FROM (SELECT p_scope_id) req
 LEFT JOIN lab.scope_acl_epochs e ON e.scope_id=p_scope_id;
$$;
~~~

ข้อสังเกตเพื่อใช้งาน: fixture role/app.subject_id ไม่ใช่ authenticated identity ของ production; client ที่ตั้ง custom GUC เองได้ไม่ควรได้รับการเชื่อถือ. Epoch table ตัวอย่างยังเปิด read ทั้งตารางแก่ app_caller; production ต้องใช้ authorization ที่ owner มีจริงไม่เปิด metadata เกินสิทธิ์. ตัวอย่างต้อง seed ข้อมูลและทำ test ใน transactions; force RLS ไม่ครอบ superuser/BYPASSRLS. ไม่ใช่ production migration.

กรณีที่ Gemini เตรียมไว้แต่ยังไม่รัน:
- active member: scope s1/p_required_epoch=1 allowed=true fresh=true (เมื่อ seed ครบ).
- revoked member: allowed=false.
- missing scope: epoch=0, allowed=false, fresh=false เมื่อ required=1.
- concurrent bump สอง session: session A commit epoch, session B snapshot ใหม่เห็นผล; ไม่เอา policy จากคนละ snapshot.
- ประกอบ existing owner policy/role จริงและลอง unauthenticated/unauthorized scope; ต้องไม่ถือ fresh เป็น allowed.

## 3. Cross-scope DAG + derived cache GC

Gemini รายงาน Python 3.11.2, fixture 120 nodes/4 scopes. ตรวจ reachability ก่อนเพิ่ม cross-scope edges; full sha256:<64 hex> ยาว 71 chars เป็น identity/reference; 12 hex เป็น cache hint อย่างเดียว. GC เฉพาะ derived cache ไม่ลบ append-only owner evidence.
~~~text
NODES=120 SCOPES=4
CYCLE_GUARD=REJECTED (CYCLE_REJECTED: adding scope0:node_0 -> scope3:node_10 creates cycle)
CACHE_BEFORE_GC=360 EVICTED=240 CACHE_AFTER_GC=120 EVIDENCE_LOG_LEN=360
SAMPLE_IDENTITY_LEN=71 HINT12_LEN=12
~~~
min_live_epoch=3 ล้าง 240/360 cache records ใน fixture แต่หลักฐาน 360 ยังอยู่ครบ. การป้องกัน cycle ของกราฟจริงต้องรักษา atomicity ของ edge registration หากหลาย writer อาจเพิ่ม edge พร้อมกัน. IRIS workflow lifecycle มี feedback cycles ที่ตั้งใจอยู่แล้ว; DAG ของ dependency เฉพาะการคำนวณภายใน execution epoch ไม่ใช่ข้อห้ามวงจรงานทั้งหมด. Cache GC ควรใช้ actual live references/retention policy ของ owner ไม่ทึกทักว่า epoch เก่าทุกตัวไม่ใช้งาน.

## แหล่งเกี่ยวข้อง

Gemini อ้าง [TextDecoder.decode](https://developer.mozilla.org/en-US/docs/Web/API/TextDecoder/decode), [ignoreBOM](https://developer.mozilla.org/en-US/docs/Web/API/TextDecoder/ignoreBOM), [TextDecoderStream](https://developer.mozilla.org/en-US/docs/Web/API/TextDecoderStream), [RLS footguns](https://www.bytebase.com/blog/postgres-row-level-security-footguns/). เอกสารมาตรฐานที่เกี่ยวข้อง [WHATWG Encoding](https://encoding.spec.whatwg.org/), [Postgres Row Security](https://www.postgresql.org/docs/current/ddl-rowsecurity.html), [CREATE FUNCTION](https://www.postgresql.org/docs/current/sql-createfunction.html), [RFC 9530](https://www.rfc-editor.org/rfc/rfc9530). ลิงก์ประกอบ ไม่กล่าวอ้างว่าไอรินเปิดยืนยันซ้ำ.

## รอบ 13

1. PostgreSQL ephemeral harness ในพื้นที่ทดลอง/CI ที่เข้าถึงได้จริงและไม่ใช้ production credentials; เก็บ output หากรันได้ ไม่อ้าง run หากไม่มี.
2. ต่อ streaming SHA-256 และ reverse dependency invalidation; Web Crypto digest ไม่ใช่ incremental hash API โดยตัวเอง; digest ระบุ raw representation/contract ให้ตรง ไม่ถือว่าคือ JCS canonical digest เสมอ.
3. Native Swift FileHandle/URLSession chunk processing ที่รักษา code-point equality ไม่ normalize และใช้ source data เดิม; วัดเฉพาะที่มี runtime จริง.
