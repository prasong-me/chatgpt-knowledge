# 2026-12-28 — Durable execution, receipt and independent state

## ที่มาและสถานะหลักฐาน

บทนี้รวบรวมข้อมูลทางเทคนิคจากผลทดลอง ChatGPT `IRIS_WORK_REGISTER_20261228.md` v22–23 และผลค้นคว้า Gemini GitBook รอบ 4–5 (บท 8–9) เป็นหน้าเดียวที่อ้างต่อได้ ไม่ใช่การนำ ZIP หรือทะเบียนต้นฉบับทั้งฉบับมาเผยแพร่ ทั้งสองต้นฉบับยังคงอยู่ในที่เก็บเดิม ไม่เปลี่ยนซอร์ส Production

- CHATGPT-OBSERVED: ผลทดลองที่รายงานจากซอร์สและ Local Ledger จริงในพื้นที่แยก ไม่ใช่ Production หรือ Native iOS.
- GEMINI-RESEARCH: ข้อค้นพบเอกสารและ Open Source ที่ Gemini รายงาน; ไม่ใช่ผลติดตั้งหรือทดสอบอิสระของ IRIS.
- PROPOSAL: แนวทางประกบความสามารถตามหน้าที่เดิม ยังไม่ได้ดำเนินการ.
- UNKNOWN: สิ่งที่ต้องค้นหรือทดสอบเพิ่ม ไม่มีการถือว่าข้อมูลที่ไม่พบไม่มีอยู่จริง.

## 1. ผลทดลองจริงที่ใช้ตั้งต้น (ChatGPT v22–23)

| ผลที่รายงานจากการทดลอง | ความสัมพันธ์ที่เห็น |
|---|---|
| เรียก `iris_state` ผ่าน CK แล้วเปิด ledger ใหม่ | Scope, Count, Head Hash เดิมอ่านคืนได้จาก Owner Storage |
| เรียก Kernel ใหม่ด้วย work_id เดิม | Handler ทำงานอีกครั้งและเกิด checkpoint เพิ่ม |
| Head Hash อยู่เฉพาะ ContextSnapshot.state | ค่าดังกล่าวไม่ได้ถูกส่งเข้า checkpoint |
| artifact_refs ไม่มีทรัพยากรอยู่จริงพร้อมสถานะ OBSERVED | Ledger ยังรายงาน valid=true: hash-chain validity ไม่เท่ากับ artifact existence |
| Compute และ Persist สำเร็จ แต่ Delivery Exception | มี checkpoint สองรายการต่างสถานะ แต่ Action Data เดียวกัน |
| Canonical Job Lookup ไม่พบข้อมูล | Local Receipt ถูกลบ |
| Canonical Job Lookup timeout | Local Receipt ถูกเก็บไว้ |
| Attempt ใหม่สำเร็จและมีผลเหมือน Attempt เดิม | Receipt เดิมถูก reconcile โดยไม่ได้เทียบ attempt ในเงื่อนไขนี้ |
| vm_get บางเงื่อนไข | อัปเดต iris_autonomous_runs ไม่ได้เป็น read-only เสมอ |

SQLiteVMSpool มี Receipt ที่อ้าง job_id, attempt, scope_id, worker_id, run_id และ result_sha256 อยู่แล้ว; การลบหลัง reconciliation เป็นหน้าที่ของ spool ไม่ใช่เหตุผลให้เปลี่ยนเป็น ledger ถาวร.

ต้นทางซอร์ส: [Continuity Orchestrator](https://github.com/prasong-me/iris-core-runtime/blob/006834ea30f250b8c644fab021f540843979b0c6/continuity_kernel/orchestrator.py#L65-L85), [Delivery](https://github.com/prasong-me/iris-core-runtime/blob/006834ea30f250b8c644fab021f540843979b0c6/continuity_kernel/layers/delivery.py), [Resume](https://github.com/prasong-me/iris-core-runtime/blob/006834ea30f250b8c644fab021f540843979b0c6/iris_core_runtime/resume.py#L185-L220), [Continuity Layer](https://github.com/prasong-me/iris-core-runtime/blob/006834ea30f250b8c644fab021f540843979b0c6/continuity_kernel/layers/continuity.py).

กลไกภายนอกที่ ChatGPT ศึกษาแล้ว: Temporal Event History, AWS Step Functions Redrive, in-toto Statement, Restate Attach/Output/Lookup, Restate Epoch Fencing, Durable Workflow Receipt และ PostgREST Resource Representation. Restate default idempotent retention ที่รายงานคือ 24 ชั่วโมง ไม่ใช่แหล่งหลักฐานถาวร.

## 2. ความรู้ภายนอกที่เพิ่มเข้ามา (Gemini รอบ 4–5)

| กลไก | หน้าที่/ความเข้าใจที่เพิ่มขึ้น | แหล่งต้นทาง |
|---|---|---|
| DBOS Transact | Database-backed durable execution, step checkpoint/memoization บน PostgreSQL; รอบ 5 รายงาน LISTEN/NOTIFY ไม่เหมาะกับ transaction-mode pooler และงาน background ต้องมี compute พร้อมทำงาน จึงไม่ควรสรุปว่า DBOS runtime เหมาะกับ free serverless | [DBOS docs](https://docs.dbos.dev/), [source](https://github.com/dbos-inc) |
| Restate | Journaled durable execution, virtual objects, invocation lookup และ epoch fencing; รอบ 5 พบ server ต้องมี host/disk ตามการตั้งค่า ไม่ใช่ GitHub-hosted runner ที่หมดอายุเมื่อ job จบ | [Restate documentation](https://docs.restate.dev/), [source](https://github.com/restatedev/restate) |
| Apple native background | BGAppRefreshTask และ background push มีช่วงทำงานจำกัดและ OS เลือกเวลา; BGProcessingTask ไม่รับประกันเริ่มเวลาแน่นอน; background URLSession สำหรับ transfer ไม่ใช่ runtime Python ถาวร | [BackgroundTasks](https://developer.apple.com/documentation/backgroundtasks), [URLSession](https://developer.apple.com/documentation/foundation/urlsession) |
| Tailscale | Mesh networking ส่วนตัว เป็นทางเลือกการเชื่อมเครื่องกับ worker โดยไม่เปิด port สู่สาธารณะ; การใช้จริงต้องมี endpoint และสิทธิ์ที่เหมาะสม | [Tailscale documentation](https://tailscale.com/kb/), [pricing](https://tailscale.com/pricing) |
| Neon | PostgreSQL scale-to-zero, branching, pooler; ข้อมูลโควตา/ราคาใน Gemini เป็นข้อมูลตามเวลาที่ค้นและต้องตรวจทางการก่อนใช้ ไม่จำเป็นต้องย้าย Supabase เดิม | [Neon docs](https://neon.com/docs), [pricing](https://neon.com/pricing) |
| CloudKit | Web services และ record/asset storage ของ Apple; quota และสิทธิ์เป็นคนละเรื่องกับ runtime | [CloudKit JS](https://developer.apple.com/documentation/cloudkitjs) |
| IETF Idempotency-Key | แยก request ซ้ำที่อนุญาตจาก key เดิมแต่ payload เปลี่ยนด้วย fingerprint; ยังเป็น draft ตามที่รายงาน ไม่ใช่ RFC ขั้นสุดท้าย | [IETF draft](https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/) |
| CloudEvents | Event envelope แบบไม่ผูกค่าย; EventSourcingDB เพิ่ม predecessorhash, hash, signature และ precondition IsSubjectOnEventId ตามที่ Gemini รายงาน | [CloudEvents](https://cloudevents.io/), [spec](https://github.com/cloudevents/spec), [EventSourcingDB docs](https://docs.eventsourcingdb.io/) |
| in-toto Statement | แยกข้ออ้างและหลักฐานการรับรอง; agent-decision เป็นข้อเสนอ ไม่เท่ากับการตรวจ artifact จริง | [in-toto attestation](https://github.com/in-toto/attestation) |
| HTTP Safe Methods | แยกอ่านทรัพยากรกับการเปลี่ยนสถานะ ตาม semantics ไม่ใช่เพียงชื่อฟังก์ชัน | [RFC 9110 §9.2.1](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.1) |

แหล่งเอกสารเป็นจุดเริ่มศึกษาต้นทาง; รายละเอียดราคา/โควตาเป็นข้อมูลที่เปลี่ยนได้ และยังไม่ได้ตรวจซ้ำอย่างอิสระในการจัดทำบทนี้.

## 3. การสังเคราะห์ร่วมและแนวทางประกบ (PROPOSAL)

| ผลจาก ChatGPT | กลไกที่ Gemini เชื่อมโยง | แนวทางที่ศึกษาได้ต่อบนส่วนเดิม |
|---|---|---|
| work_id เดิมทำ handler ซ้ำ | Idempotency-Key + Invocation lookup | lookup ด้วย work_id + payload digest + scope ก่อนประมวลผล |
| Context Head Hash ไม่ถึง checkpoint | Event envelope / predecessorhash | รักษา reference จาก owner store ตอนจัดเก็บผล |
| Hash chain valid แม้ artifact_refs ไม่มี | in-toto / signature verification | แยก CHAIN_VALID จาก ARTIFACT_VERIFIED โดยไม่ให้ worker รับรองตนเอง |
| Delivery ล้มเหลวแต่ผลคงอยู่ | Three-state separation + transactional outbox | retry เฉพาะ delivery ของ receipt เดิม ไม่ประมวลผลเดิมเพิ่ม |
| Receipt ข้าม attempt | Epoch fencing / compare-and-set | เปรียบเทียบ attempt/scope/token แบบ atomic แม้ hash ผลเหมือนกัน |
| vm_get ทำ mutation บางกรณี | HTTP safe methods | ให้ read และ mutation แยกหน้าที่; ไม่พึ่งชื่อคำสั่งตัดสิน |
| SQLite spool เก็บ timeout และลบเมื่อ reconcile | Outbox / ambiguous timeout recovery | คง spool ชั่วคราวและอ้างผลถาวรใน canonical store |

## 4. โครงสร้างและการไหลของข้อมูล

```mermaid
flowchart LR
    N[Native / Web UI] --> A[Existing Adapter and Route]
    A --> S[Owner State and Receipt Storage]
    S -->|matching receipt| D[Delivery]
    S -->|work still needed| R[Event-driven existing Runner]
    R -->|ActionResult| P[Persist result and evidence]
    P --> S
    S --> V[Independent evidence evaluation]
    V --> D
    D --> N
    D -->|delivery failure| S
```

ภาพแสดงแนวทางศึกษาความสัมพันธ์ ไม่ใช่ผล deploy. Keep compute, persistence and delivery as separate state axes. Existing GitHub-hosted Actions is event/on-demand compute, not a persistent FastAPI host; GitHub Pages is UI, Supabase remains the existing owner store. An AI is a temporary compute adapter, not the authoritative state or evidence owner.

## 5. แหล่งวิจัยถัดไป

ค้นกลไกใหม่ภายนอกทั้งสามด้านพร้อมกัน จากข้อมูลผลเดิมและข้อมูลใหม่ร่วมกัน:

1. Event/workflow: ศึกษา compare-and-set/fencing และ idempotent work ที่ผูก attempt/scope/owner receipt อย่างอิสระ; เทียบ KV/SQL/event-store implementations.
2. Storage/network/native: ตรวจกลไก cold start, transfer, egress, availability และข้อจำกัดจริงของ free tiers รวมถึง iOS background transfer; ไม่ซื้อบริการหรือย้ายระบบเพียงเพราะพบตัวเลือกใหม่.
3. Interoperability: ศึกษา CloudEvents extensions, fingerprint semantics, evidence assertion/verification และการส่งต่อผลที่นำไปใช้ใน Node อื่นได้.

บันทึกผลใหม่ที่ทำให้ความเข้าใจเปลี่ยน พร้อมหลักฐานต้นทางและข้อจำกัดจริง เพิ่มบทต่อจากสารบัญเดียวกันโดยไม่ทับต้นฉบับหรือใช้แชตเป็นฐานข้อมูลหลัก. ไม่มีการยืนยัน Production/Native iOS/Independent Verification จากการจัดทำบทนี้.
