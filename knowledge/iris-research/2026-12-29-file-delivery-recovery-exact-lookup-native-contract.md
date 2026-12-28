# R27 — File delivery recovery, exact lookup and native observation contract

## ผลใหม่จาก Gemini และ Dot

Gemini เสนอ durable atomic file publication, restart/readback และ shared native Codable contract. นำมาทำต่อจาก [R26](2026-12-29-owner-read-handoff-native-delivery.md) โดยอ่านไฟล์เดิมจริง ไม่ seed/recompute owner ใหม่. จุดที่ปรับจากข้อเสนอ: historical entry ที่มีอยู่ก่อนส่งงานไม่ใช่หลักฐาน recipient ได้รับ handoff; receipt ต้องผูกกับ delivery identity, digest และ bytes ที่ปลายทางได้รับจริง. ไม่เปลี่ยนสถานะเดิมทับ ให้มี pending record และ confirmed observation แยกกัน.

## ผลรันจริง (Linux local lab)

- [Python adapter](fixtures/delivery_recovery_r27.py) รับไฟล์ [R26 handoff](fixtures/downstream-handoff-r26.json) 4,207 bytes SHA256 845742edfd36f48a0f02909b057f193fdfc52680f84e8927bc08607e0b4ec6f6; recipient เก็บ bytes เดิมและ receipt แยก.
- Process ผู้รับจบด้วย exit 19 หลัง persist แต่ก่อนส่ง ACK; sender พบ pending เดิมและอ่าน receipt + bytes กลับได้ตรงกัน จึงเขียน observation ใหม่โดยไม่ส่งซ้ำ; 8 concurrent repeat accepts ได้ receipt เดิม, delivery ID ผิดไม่ผ่าน.
- File publication: temp file flush/fsync → same-filesystem hard link แบบไม่ทับไฟล์เดิม → directory fsync. Exact retry ยอมรับเฉพาะ bytes ตรงกัน. ไม่ได้พิสูจน์ power loss หรือ distributed filesystem.
- [ผลรันจริง](fixtures/delivery-recovery-r27.json) SHA256 de429a141557d26572fa634377614e942f2a9657c09e70a327e612fa4c7e7b3f; recipient readback hash afdf1ae6a95677fd4f68409e494e8516f0bd1779a9d2d473b9deaebcd6fe39b5. เจ้าของ authority และ production delivery ยังไม่ปรากฏ.

## Existing gateway / historical lookup

Source จริง [iris-runtime-gateway/index.ts](https://github.com/prasong-me/iris-core-runtime/blob/main/supabase/functions/iris-runtime-gateway/index.ts), blob c04462f600c32b3b90755f71729c6ec4f797f182: verifyLedger(scope) ก่อน slice(-limit), complete ตามจำนวน entries; route จำกัด window สูงสุด 100. ยังไม่พบ exact-by-ID owner endpoint ที่ยืนยันแล้ว. Candidate ใน adapter อ่าน owner fixture R26 ที่ pin ทั้งไฟล์, scope มาจาก metadata R26 (ไม่สมมติ scope ในแต่ละ row), หา x ใน 101 rows ได้ entry 40cf40c97f3178c9bf7fc34e4f5026f275ae8a7c5c5421a62e6d24ab0fd930a1 ตรง prior binding; scope ผิดถูกปฏิเสธ. ทั้ง owner และ handoff bytes ไม่เปลี่ยน. นี่คือ reuse ของหลักฐานเดิม ไม่ยืนยันว่า R21 owner หรือ remote ได้รับ payload ใหม่. ไม่มี PGlite/production write.

## Native / data flow

[Swift typed source](fixtures/DeliveryObservationR27.swift) สอดคล้องกับ pending และ bound-readback ใน Python. Native task identity ต้องผูก delivery ID กับ session/task และผลที่ persist; system termination สามารถ reattach background session ด้วย identifier เดิม แต่ user force quit ไม่ใช่ successful transfer. Delegate completion ไม่เท่ากับ owner receipt. ไม่มี Apple compiler/run ในงานรอบนี้ และไม่สมมติ generic endpoint/token/CK receipt destination.

## เอกสารต้นทางเพิ่มเติม

- [Python os: link, fsync, replace](https://docs.python.org/3/library/os.html)
- [Apple background URLSession configuration](https://developer.apple.com/documentation/foundation/urlsessionconfiguration/background(withidentifier:))
- [Apple URLSession background event completion](https://developer.apple.com/documentation/foundation/urlsessiondelegate/urlsessiondidfinishevents(forbackgroundurlsession:))
- [R26 native typed contract](fixtures/native-delivery-contract-r26.json)

## Next work from actual outcome

ใช้ recipient receipt ที่ได้เป็น input ของ independent downstream consumer และแยกรับ bytes, compute/callback, handoff output ตามหน้าที่จริง; เก็บผลที่สร้างแล้วต่อด้วย replay-safe identity. เปรียบเทียบ owner-authorized lookup กับ SQL/records เดิมและกลไก native task reconciliation; ไม่สร้าง owner ใหม่หรือเปลี่ยน IRIS ต้นฉบับ.
