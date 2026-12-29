# R29 — Existing runtime dispatch, zero-RPC projection patch and native companion

จาก [R28](2026-12-29-downstream-processor-exact-lookup-bg-reconciler.md): Gemini เสนอ routing ของหก stream เข้าส่วนเดิม และ exact lookup ก่อน slice ใน gateway. Dot เลือกทำ patch ที่ใช้ source จริงและ client จริงในแล็บ ไม่ได้เปลี่ยนต้นฉบับ production.

## 1. Existing modules และ work packet ที่เข้ารูปจริง

อ้างอิง source สด:
- [actions_adapter.py](https://github.com/prasong-me/iris-core-runtime/blob/main/continuity_kernel/runtime/actions_adapter.py) blob a450eb6a265695e4161e1c6fef2a89e773fd54da: run_operation ใช้ run_id จาก Actions, ROUTES read-state/resume-reconstruct; read_owner ต้อง CK receipt จริง ไม่ใช่ R21 ref.
- [storage.py](https://github.com/prasong-me/iris-core-runtime/blob/main/continuity_kernel/storage.py) blob b00e3eab8128312220f08a37e1cf9eceeb08ccc1: find_work_receipt(work_id), read_checkpoint(receipt), dedicated CK store.
- [resume.py](https://github.com/prasong-me/iris-core-runtime/blob/main/iris_core_runtime/resume.py) blob bfa9d1978feb2eb96e45069a0005c75c4a83a4bb: load อ่าน INDEX ของ Portable-Memory-Ledger; ไม่รับ policy pin, reconstruct อ่าน paths และ ledger window; ไม่ใช่ IRIS research frontier reader. continue_work มี explicit dispatch.
- [workflow](https://github.com/prasong-me/iris-core-runtime/blob/main/.github/workflows/autonomous-worker.yml) blob 49988ea9f0a3caadc7cd3cb246cb14214ced0c46: options read-state, resume-reconstruct, resume, verify; owner readback distinct from independent verify.

R28 6 streams: policy pin selection ใช้ research adapter แยก not resume.load; append fixture keep reference ไม่แปลงเป็น CK receipt; old-id locator ใช้ exact projection candidate ด้านล่าง; frontier manifest เป็น input derived incremental ไม่สวมเป็น resume.reconstruct; reservation ขอ owner receipt โดยไม่ fabricate work_id; Apple task association via typed companion. ไม่มี dispatch production จาก lab packets. การจับคู่ตามหน้าที่ไม่ใช่ชื่อคล้ายกัน.

## 2. Patch ใช้ source จริงและรัน handler จริง

[Patch](fixtures/gateway-exact-projection-r29.patch) SHA256 62ec202f15b6664312b0826b0654a62f2f4c260c53f7b55d36d7d8e3a48bcd81 กับ [gateway index.ts](https://github.com/prasong-me/iris-core-runtime/blob/main/supabase/functions/iris-runtime-gateway/index.ts) blob c04462f600c32b3b90755f71729c6ec4f797f182. Dry-run patch -p1 ผ่าน. เพิ่ม optional evidence_id query ใน existing GET ledger หลัง existing Actions route auth; legacy window ไม่เปลี่ยน, ไม่เปิด exact สำหรับ shared legacy token, no new route/RPC/table, no POST change. verified snapshot projection จาก full chain ไม่ใช่ความเห็นว่า absent เพราะ window แคบ.

[Test harness](fixtures/test_gateway_r29.mjs) ใช้ Node TypeScript execution กับ whole patched handler โดยแทน external imports ด้วย explicit fixture PostgREST/JWT verification adapter; actual verifyLedger hashing and route logic ran. 10 cases ได้แก่ old id, absent, incomplete chain, legacy window, unscoped exact, unauth, foreign scope, blank/duplicate query, Actions POST forbidden. [actual run](fixtures/gateway-patch-run-r29.json) SHA256 a98b7d3e48fb777976310db0250f4dc4545de98590783d6fae249f00f493afb5; fixture 101 rows mapped synthetic Actions scope for this test only. No network, real JWT validation or production proof. 

ต่อด้วย [Python exact reader](fixtures/exact_reader_r29.py) ใช้ class SupabaseHttpEvidenceLedger จาก source จริง [supabase_http.py](https://github.com/prasong-me/iris-core-runtime/blob/main/iris_core_runtime/supabase_http.py) blob af333ad3aa0fc6bbf57d5a7b0dac7311c18d575b และ consuming exact response generated above via offline transport, no POST. [actual reader output](fixtures/exact-reader-run-r29.json) SHA256 6811d875e0bdcc1f0896560b6185eb7d7cb92af0ff3b47434e68b75108b036bd. Exact x recovered with full verified chain and no rerun compute. Scope synthetic mapping ≠ production authorization; don't map R28 fixture scope into real Actions scope.

## 3. Native companion

[Swift candidate](fixtures/IrisCompanionR29.swift), uses [R28 association type](fixtures/IrisBackgroundAssociationR28.swift), checks actual processed file SHA and no fake task, no owner authority. No Swift compiler on Linux. Compile recipe: swiftc -typecheck IrisBackgroundAssociationR28.swift IrisCompanionR29.swift (Apple unexecuted). No endpoint, API credentials or background task invented.

## Sources and next work

[Deno HTTP server](https://docs.deno.com/runtime/fundamentals/http_server/), [Apple task identifiers](https://developer.apple.com/documentation/foundation/urlsessiontask/taskidentifier). Next integrate exact read candidate into existing retry caller without changing other ownership, connect real workflow dispatch contracts only where actual receipt/work_id exists; build consumer-ready source package and native CLI fixture; preserve existing architecture and no deployment for research.
