# 2026-12-29 — State revisions, workflow run receipts and resumable artifact delivery

## ฐานความรู้ร่วมและความเข้าใจที่เปลี่ยน
อ่านเล่มกลางจาก GitHub ที่ commit [f1d1077](https://github.com/prasong-me/chatgpt-knowledge/commit/f1d1077c69c0b8db268001859c4cc74ba7c43c4e): [ผล ChatGPT v22–23 + Gemini รอบ 4–5](2026-12-28-durable-execution-receipt.md) และ [GitHub Runtime: observed execution and result reuse](2026-12-28-github-runtime-evidence.md). บทหลังบันทึกการรัน GitHub Actions จริงและการอ่าน receipt บน fresh runner (run 52341540628, receipt sequence/hash/action digest ตรงกันตามบันทึก) จึงเปลี่ยนคำถามจาก “ต้องมี process ค้างเพื่อเก็บ state หรือไม่” เป็น “จะส่งงานและผลแต่ละช่วงโดยรักษา identity, revision, delivery และ evidence ของ owner แยกจากกันอย่างไร” ไม่ต้องย้อนพิสูจน์ run เดิมหรือเสนอ Runtime ใหม่. ณ snapshot ที่อ่านยังไม่มีบท Gemini หลังรอบ 5; ใช้ผลจริงรอบต่อไปเมื่อปรากฏ ไม่สร้างหรือคาดเดาผล Gemini.

## 1. State / database / network: revision เป็นคนละข้อมูลกับ attempt และ digest
**VERIFIED — เอกสารและซอร์สภายนอก (ไม่ได้ติดตั้ง)**
- [etcd v3.6 API guarantees](https://etcd.io/docs/v3.6/learning/api_guarantees/): KV มี revision ที่บอกลำดับการเปลี่ยนข้อมูล; watch สามารถต่อจาก revision เดิมได้ภายในช่วงประวัติที่ยังเก็บอยู่ ไม่เท่ากับหลักฐานถาวรหลัง compaction. [etcd transactional write](https://etcd.io/docs/v3.5/tutorials/how-to-transactional-write/) อธิบาย compare กับเงื่อนไขปัจจุบันและการทำหลาย operation แบบ atomic; [ซอร์ส protobuf](https://github.com/etcd-io/etcd/blob/main/api/etcdserverpb/rpc.proto) มี Compare target MOD และ TxnRequest.
- [NATS JetStream KV](https://docs.nats.io/learn/key-value/) เป็นมุมมอง key/value บน stream ไม่ใช่ฐานข้อมูลแยก; [ADR-8](https://github.com/nats-io/nats-architecture-and-design/blob/main/adr/ADR-8.md) ใช้ Nats-Expected-Last-Subject-Sequence เพื่อรับ write เมื่อ revision ของ key ตรง; [ซอร์ส Go KV](https://github.com/nats-io/nats.go/blob/main/kv.go) ฟังก์ชัน Update รับ revision และแปลง revision mismatch เป็น error. [JetStream](https://docs.nats.io/concepts/jetstream) มี persistent stream และ consumer acknowledgment แต่ at-least-once delivery ไม่ใช่ exactly-once side effect.

**สังเคราะห์:** ผลเดิม ChatGPT แสดงว่าผลที่ hash ตรงกันแต่เป็นคนละ attempt อาจถูก reconcile ผิด; Gemini พบ epoch fencing และ predecessorhash. กลไก etcd/NATS เพิ่มความเข้าใจอีกชั้น: แม้ attempt และ digest ยังเหมือนเดิม แต่ owner state อาจเปลี่ยนแล้ว. ดังนั้น CAS ที่ตรวจ revision ของข้อมูลที่อ่านมาจะป้องกันการตัดสินใจเก่าทับสถานะใหม่ได้ ส่วน attempt ใช้แยก execution lease และ digest ใช้แยกเนื้อหา. ทั้งสามมีความหมายต่างกัน.
ตำแหน่งประกบ: existing Supabase Gateway/Checkpoint + owner job/receipt transaction; ใช้ compare-and-set ของฐานข้อมูลเดิมเป็นแนวทางเมื่อจำเป็น ไม่ต้องติดตั้ง etcd cluster หรือ NATS broker และไม่เปลี่ยน storage owner. Watch/notification เป็นสัญญาณให้กลับมาอ่าน owner state; ประวัติ transport ที่มี retention ไม่ใช่ ledger ถาวร. การเชื่อม revision ที่เหมาะสมกับ schema ปัจจุบันยังเป็น PROPOSAL ไม่ประกาศ field ใหม่.

## 2. Compute / event: GitHub Actions มี dispatch receipt ที่ตอบ Run ID ได้
**VERIFIED — เอกสารทางการ**
- [GitHub REST workflows, create a workflow dispatch event](https://docs.github.com/en/rest/actions/workflows#create-a-workflow-dispatch-event): เอกสาร API ปัจจุบันแสดง HTTP 200 พร้อม workflow_run_id, run_url และ html_url; [เอกสารรุ่น 2022-11-28 ภาษาจีน](https://docs.github.com/zh/rest/actions/workflows?apiVersion=2022-11-28) ระบุกรณี return_run_details=true. ต้องเลือกรุ่น API และ permissions ให้ตรงก่อนใช้จริง ไม่ใช่สรุปว่าทุก request รุ่นเดิมคืน body.
- [Workflow syntax: concurrency](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#concurrency) ปกติ concurrency group มี pending ได้หนึ่งและ pending ใหม่แทนรายการก่อนหน้า; queue: max เพิ่มได้ถึง 100 pending ใน group แต่ไม่ใช่ durable application queue ไม่รวมกับ cancel-in-progress: true และยังมี [Actions limits](https://docs.github.com/en/actions/reference/limits). ไม่ควรใช้ concurrency group เดียวแทนคิวงานของ IRIS หรือรับรองว่าทุกงานเสร็จ.

**สังเคราะห์:** บทเดิมยืนยัน push-triggered run-operation และ owner-readback ที่เคยเกิดจริง (ไม่ใช่ manual dispatch จาก console). กลไก return run ID ช่วยผูกการตอบรับของ compute กับ logical work/receipt ทันทีที่ API ตอบ เมื่อ dispatch response หาย ยังไม่รู้ว่ามี run เกิดหรือไม่; ไม่ควรสั่งซ้ำโดยถือว่าไม่มีงาน. ใช้ owner state lookup และ idempotency ที่มีหลักฐานรองรับก่อน retry. Run ID เป็น execution correlation ไม่ใช่ logical work identity หรือหลักฐานว่า compute/persist/delivery เสร็จ.
ตำแหน่งประกบ: existing Pages console -> existing Adapter/Route -> GitHub Actions run-operation -> Supabase owner receipt -> owner-readback. เปลี่ยนความเข้าใจว่าความสามารถผูก invocation กับผลมีทางตรงใน API ไม่จำเป็นต้องค้น run ตามเวลาหรือสร้าง server ถาวร. ยังไม่ได้ยิง dispatch เพิ่ม, ไม่เปลี่ยน workflow, ไม่สร้าง runner. ไม่มีหลักฐานว่า manual console route รองรับ response/version ดังกล่าวแล้ว.

## 3. Storage / artifact / native iOS: แยกการส่ง byte ออกจากการทำงานใหม่
**VERIFIED — เอกสารทางการและซอร์สภายนอก**
- [tus resumable upload protocol](https://tus.io/protocols/resumable-upload.html): อ่าน offset ที่ server ยืนยันผ่าน HEAD แล้วส่งส่วนที่เหลือผ่าน PATCH; offset ผิดได้ 409 โดยไม่แก้ upload resource. [tusd reference implementation](https://github.com/tus/tusd/blob/main/pkg/handler/unrouted_handler.go) มี ErrMismatchOffset/status conflict; [filestore](https://github.com/tus/tusd/blob/main/pkg/filestore/filestore.go) มี WriteChunk รับ offset.
- [Supabase Resumable uploads](https://supabase.com/docs/guides/storage/uploads/resumable-uploads): Storage เดิมมี TUS upload URL/chunk transfer สำหรับไฟล์ใหญ่และเน็ตขาดได้; [Supabase Storage source](https://github.com/supabase/storage/blob/master/src/config.ts) พบ tusLockType config ที่รองรับ postgres/s3 (default ในซอร์สคือ postgres; ไม่ใช่ค่าที่พิสูจน์ใน project ที่ deploy). มีทางเลือกบน provider เดิมโดยไม่ต้องสร้าง backend ใหม่ แต่การใช้งาน bucket/permission/quota เดิมยังต้องมีหลักฐาน ไม่ได้ upload จริง.
- [Apple Pausing and resuming uploads](https://developer.apple.com/documentation/foundation/pausing-and-resuming-uploads): iOS 17+ มี URLSession resumable uploads **เมื่อ server รองรับ IETF HTTP resumable-upload draft**; [uploadTask(withResumeData:)](https://developer.apple.com/documentation/foundation/urlsession/uploadtask%28withresumedata%3A%29) ต้องใช้ไฟล์เดิมที่ไม่ถูกแก้เมื่อ resume จากไฟล์. ไม่ควรสรุปว่า TUS 1.0 endpoint เข้ากันกับ native API นี้โดยตรง. TUS client บน surface เดิมกับ URLSession/native protocol เป็นสองทางเลือกที่ต้องเทียบ protocol ไม่ใช่เลือกตามชื่อ resume.
- [RFC 9530 Digest Fields](https://www.rfc-editor.org/rfc/rfc9530.html) แยก Content-Digest ของ message content กับ Repr-Digest ของ selected representation (เช่น range download). Digest ไม่ใช่ authentication/authorization. [OCI distribution spec](https://github.com/opencontainers/distribution-spec/blob/main/spec.md) มี manifest/blob addressing ตาม digest, HEAD presence และ Range/resumable pull; client ตรวจ bytes ตาม expected digest. HEAD อย่างเดียวไม่ยืนยันเนื้อหาเต็มหรือความน่าเชื่อถือของผู้สร้าง artifact.

**สังเคราะห์:** v22–23 พบ hash-chain valid แม้ artifact_refs ไม่พบจริง และ delivery failure ไม่ควร re-execute compute. พบว่าการ retry delivery สามารถ resume **ระดับ byte** จาก offset/version ที่ยืนยันจริง ไม่ใช่ retry ทั้ง job: ถ้า artifact ถูกส่งไปบางส่วน สามารถต่อเฉพาะส่วนเหลือแล้วตรวจ digest ของ full representation กับ receipt ที่ owner ถือ. ถ้า representation เปลี่ยนให้หยุดประกอบไฟล์เก่ากับไฟล์ใหม่; ไม่เอา hash ของ chunk มาสรุปว่า artifact ครบ. สิ่งนี้เสริมแนวทาง A) delivery receipt แยกจาก ActionResult และ B) independent content readback แยกจาก signature/hash-chain. ตำแหน่งประกบ: existing Delivery + artifact_refs + owner-held receipt และ Storage provider เดิม; ไม่ยก iPhone มาเป็น compute/state owner, ไม่เพิ่ม OCI registry หรือ host ใหม่. Supabase Storage เป็น candidate transport ที่มีอยู่ใน platform ไม่ได้ตั้ง bucket/app หรือยืนยัน native iOS compatibility.

## 4. การทดสอบกลไกแยก (CHATGPT-OBSERVED, ไม่ใช่ Production)
ทดสอบ Python standard library + SQLite in-memory กับ fixture ชุดใหม่ ไม่มีข้อมูลจริง/การเรียก service. กำหนด owner row attempt=7 revision=10 และ digest ของ bytes เดิม; ผู้ปฏิบัติงานสองรายอ่าน snapshot เดียวกัน. Update ด้วย WHERE work/attempt/revision/digest และเพิ่ม revision ในแถวเดียวกัน. ต่อด้วยตรวจ sha256 ของข้อมูลที่รับบางส่วน, ข้อมูลเมื่อประกอบครบ และข้อมูลที่ส่วนหลังเปลี่ยน. ผล stdout จริง exit 0:
```text
PASS state changed with same attempt and digest: stale revision update rejected; reread revision 11
PASS valid partial bytes are not whole-object proof; joined original bytes verify against owner digest
PASS resumed bytes from a changed representation rejected against owner digest
PASS delivery advances independently; attempt and result digest unchanged
```
การทดลองชี้ว่าการใช้ digest/attempt เท่ากันไม่เพียงพอต่อการอนุญาต update และความครบของ transfer มีหลักฐานเฉพาะของมันเอง. ไม่ใช่การทดสอบ concurrency ของ Supabase/Postgres, NATS, etcd, tus network server, GitHub dispatch API หรือ device. รันซ้ำได้ด้วยตัวอย่าง:
```python
import sqlite3, hashlib
db = sqlite3.connect(":memory:")
db.execute("create table owner(work text primary key, attempt integer, revision integer, digest text, delivery text)")
full = b"iris-result:alpha|beta|gamma"
first, rest = full[:12], full[12:]
digest = lambda x: hashlib.sha256(x).hexdigest()
db.execute("insert into owner values(?,?,?,?,?)", ("fixture",7,10,digest(full),"pending"))
old = db.execute("select attempt,revision,digest from owner").fetchone()
sql = "update owner set revision=revision+1, delivery=? where work=? and attempt=? and revision=? and digest=?"
assert db.execute(sql, ("retry","fixture",*old)).rowcount == 1
assert db.execute(sql, ("delivered","fixture",*old)).rowcount == 0
new = db.execute("select attempt,revision,digest from owner").fetchone()
assert new == (old[0],11,old[2])
assert digest(first) != digest(full) and digest(first+rest) == new[2]
assert digest(first+b"X"+rest[1:]) != new[2]
assert db.execute(sql, ("delivered","fixture",*new)).rowcount == 1
assert db.execute("select attempt,revision,digest,delivery from owner").fetchone() == (7,12,digest(full),"delivered")
```

## 5. ความรู้ที่นำกลับไปใช้ร่วมกัน
| ช่วง | สิ่งที่อ่านจาก owner / กลไกภายนอก | ความหมาย |
|---|---|---|
| รับและเลือกงาน | work identity, state revision, capability/contract | วิเคราะห์ข้อมูลร่วมกันจาก version ที่อ่านจริง |
| Dispatch | GitHub run ID (เมื่อ API รุ่นที่รองรับตอบสำเร็จ) | เชื่อม invocation, ไม่ใช่ proof of completion |
| Compute | attempt / lease / result digest | runner ทำหน้าที่ชั่วคราวแล้วคืนผล |
| Persist | owner state + receipt, CAS ตาม revision และ identity | state เปลี่ยนตามผลจริงโดยไม่เขียนทับด้วย snapshot เก่า |
| Delivery | transfer offset/representation identity + full digest | ส่งต่อผลเดิม, ไม่ compute ซ้ำเมื่อ transfer ขาด |
| Evidence | independently retrieved bytes/reference + verified digest | ความถูกต้องของ chain, existence, content และ authority เป็นคนละข้ออ้าง |

แนวทางเป็น PROPOSAL ภายใน IRIS เดิม ไม่กำหนดองค์ประกอบหรือ Gate ใหม่. สิ่งที่ไม่ทราบ: การใช้งานแบบ manual/native จริง การรองรับ protocol ของ route และ storage ที่ deploy, version/concurrency ของ owner transaction, และ independent verifier จริง. ไม่มีการตั้งระบบใหม่ ซื้อบริการ เปลี่ยน production หรือเผยแพร่ค่าลับ. ค้นคว้ารอบต่อไปจากเล่มเดียวพร้อมผล Gemini รอบใหม่ โดยเปิดกว้างทั้งด้านอื่น ๆ ไม่หยุดอยู่กับการเปรียบเทียบชุดนี้.
