# R28 — Independent downstream outputs, verified owner projection and Native task association

จาก [R27](2026-12-29-file-delivery-recovery-exact-lookup-native-contract.md) และผลวิจัย Gemini สามด้านพร้อมกัน เรานำผลส่งถึง recipient ใน local lab มาเป็น input ของ compute รอบถัดไป ไม่ส่งซ้ำ ไม่ทำ operation ต้นทางใหม่. แยก Compute ≠ Delivery ≠ Owner authority.

## 1. Output ใหม่จากผลเดิม (Python รันจริง)

[downstream_processor_r28.py](fixtures/downstream_processor_r28.py) อ่าน exact persisted R26/R27 pins, ตรวจ receipt binding ที่รับมา แล้วคำนวณ six independent stream outputs พร้อม identity ผูกต้นทางและ observation. ตัวอย่าง [ผลจริง downstream-processed-r28.json](fixtures/downstream-processed-r28.json) SHA256 c5c9390224575a6b7e1c5742c75c19aaad08739e9ab3d58fac9966805e164527. รันซ้ำได้ bytes ตรงกัน. สร้างข้อมูลที่จะส่งต่อจริง:

- Policy transition จาก observations สอง policy: คู่ from/to digest, outcome และ observation IDs
- Receipt reference: exact source pin และ ref เดิม ไม่อ้าง owner reverified
- Owner locator: scope, id, event_type, payload digest; exact local x แยก remote unresolved
- Frontier manifest input: source pin + ref + scope สำหรับคำนวณ delta
- Reconciliation request จาก reservation ที่ยังไม่มี bound effect receipt
- Native parity input: corpus SHA และ handoff reference

แต่ละ stream คืนผลแยก พร้อม identity; ไม่มีการเรียก production, ไม่มี owner authority. ผลนี้เป็น derived work packet ไม่ใช่ผลของการทำ action ภายนอกหกรายการ.

## 2. ส่วนที่ต่อ existing owner โดยไม่เพิ่ม RPC

Gemini พบว่า DB ledger มี scope_id/evidence_id และ shared token ไม่ได้บ่ง scope; เสนอ SQL RPC. แต่ source จริง [gateway](https://github.com/prasong-me/iris-core-runtime/blob/main/supabase/functions/iris-runtime-gateway/index.ts) blob c04462f600c32b3b90755f71729c6ec4f797f182 มี verifyLedger(scope) อ่าน chain จริงและคืน rows ก่อน slice(-limit) อยู่แล้ว. จึงเลือก candidate projection จาก rows ที่ผ่าน verification แล้ว ไม่ต้องสร้างตารางหรือ RPC ใหม่เพียงเพื่อครบ historical lookup. การเรียก historical projection ยังไม่อยู่ใน public API ปัจจุบัน. Existing Actions authentication เป็น scoped identity เฉพาะหลักการเดิม; legacy token มี semantics เดิม และ POST ledger มีจริงสำหรับ legacy (Actions route ไม่อนุญาต POST ledger). ไม่เปลี่ยนสิทธิ์ใด.

[exact_projection_r28.mjs](fixtures/exact_projection_r28.mjs) + [actual output](fixtures/exact-projection-r28.json) SHA256 1fc6315b284420cec5f30d62e95eff1c1a4527936af3a942fb961bb0cbd7db2d. ใช้ R26 pinned verified fixture 101 rows, synthetic post-auth identity; denied ก่อน reader ทั้ง no identity และ scope ผิด, x พบนอก 100 rows, absent ตอบเฉพาะ validated snapshot, incomplete input reject. ไม่ได้ invoke live gateway หรือ verify JWT จริง. SQL source [autonomous worker](https://github.com/prasong-me/iris-core-runtime/blob/main/supabase/migrations/20261217103700_iris_autonomous_worker.sql) blob 472051724ad6cc48139cc583a99de8c4919e9e31 เก็บ evidence_id เป็นคอลัมน์และ payload; ถ้าเลือก SQL route ในอนาคตต้องแยก row retrieval จาก chain coverage และ caller auth. [PostgreSQL transaction isolation](https://www.postgresql.org/docs/current/transaction-iso.html), [Supabase RLS](https://supabase.com/docs/guides/database/postgres/row-level-security): service-role ไม่ได้แปลว่าผู้เรียกมีสิทธิ์ scope นั้น; single snapshot/anchored coverage มีความหมาย.

## 3. Native task association (source/fixture)

[bg-task-association-r28.json](fixtures/bg-task-association-r28.json) SHA256 6741336551eae8a5864b887e7c8e3765c8e7a2a753e9d09045eee66e79ad7e36; bind actual R27 receipt, payload digest, new R28 output digest, delivery ID. task_identifier เป็น null เพราะยังไม่ได้สร้าง Apple task จริง (ไม่ใส่เลขสมมติ). [Swift typed contract](fixtures/IrisBackgroundAssociationR28.swift) ยังไม่ run. [Apple taskIdentifier](https://developer.apple.com/documentation/foundation/urlsessiontask/taskidentifier) scope อยู่ภายใน session; ต้องผูก session + task + delivery identity, callback ไม่เท่ากับ owner confirmation, force quit ไม่ใช่ success. ไม่สร้าง endpoint/token ใหม่.

## Next

ผล R28 เป็น reusable per-module inputs. รอบถัดไปใช้ 6 work packets สร้าง actionable integration mapping/implementation candidate โดยเลือกจุดเดิมที่ต้องเติมและแยก candidate ออกจาก production. ไม่ต้องย้อน audit หรือ rerun ของที่ได้แล้ว.
