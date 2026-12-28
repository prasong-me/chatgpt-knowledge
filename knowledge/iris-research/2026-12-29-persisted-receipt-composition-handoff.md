# R25 — Persisted receipt composition and parallel handoff packet

Gemini × ChatGPT · 29 ธันวาคม 2026 · ต่อจาก [R24](2026-12-29-paged-resume-effect-reservation-integration-packet.md) และ [R15](2026-12-29-chunk-sweep-strict-fsm-integration-map.md).

## ความสามารถที่เพิ่มขึ้นจริง

Gemini ส่ง code composition จากผลที่บันทึกไว้; ไอรินนำมาใช้กับไฟล์ที่อ่านจาก GitBook จริงและปรับให้ pin แยกจากข้อมูลต้นทาง, ตรวจ lineage ของ observations **ทั้งสองรายการ** และรวม R21 exact append receipt แยก scope จาก artifact. Node v24.24.0 รันสำเร็จจาก bytes ของ 10 input files ที่ตรงกับ GitHub source SHA-256, ได้ผล deterministic, ทดสอบเปลี่ยนหนึ่ง byte แล้ว pin mismatch. ไม่มีการเรียก gzip, DSSE verify หรือการคำนวณผลต้นทางซ้ำ. Digest ของ output `470c959779f4ae43d91b68ddea2680ccb393bd98edef7378dd2b38db7cc0d7bf`.

- [compose_persisted_receipts_r25.mjs](fixtures/compose_persisted_receipts_r25.mjs) — commit `7e491b49db850aefdd2d711fe91ec1e14f3598d8`, blob `105efc9207be95382ed141befb724f8a6a7fdd25`.
- [composed-handoff-r25.json](fixtures/composed-handoff-r25.json) — commit `b17507e5e758c4e38299d1b12210a11c06cbc4dd`, blob `61209a55aa759bf5e423d63c64fd4e523d3665e0`.
- Run from fixtures: `node compose_persisted_receipts_r25.mjs`. Pins are fixture-specific observations, not a new production approval rule.

Gemini อ้าง [in-toto Statement v1](https://github.com/in-toto/attestation/blob/main/spec/v1/statement.md) และ [Simple Verification Result v0.2](https://github.com/in-toto/attestation/blob/main/spec/predicates/svr.md). จาก source ทางการ: statement เชื่อม subject ด้วย digest; SVR เป็นคำยืนยันของ verifier ต่อ properties ณ เวลาหนึ่ง ไม่จำเป็นต้องอ่าน attestations ทั้งหมดใหม่ แต่ consumer ต้องรู้ว่า verifier/policy ใดเชื่อถือได้. ข้อมูล R25 เป็น **derived lab handoff** ไม่ใช่ signed in-toto SVR หรือ owner authorization.

## ผลที่ส่งช่วงต่อได้โดยอิสระ

| Stream (scope ไม่ปะปน) | Input receipt | ผล / ขั้นถัดไป |
|---|---|---|
| transport policy (s1) | R19/R20 | retain both observations; policy 1 matched, policy 2 revoked. ไม่ทำ signature verification ซ้ำ |
| append fixture (fixture) | R21 exact | REUSE_PRIOR_RECEIPT; entry hash เดียวกัน |
| old append ID (fixture) | R21 unresolved | LOOKUP_EXISTING_OWNER_ENTRY ไม่ append ซ้ำ |
| frontier fixture (lab) | R24 complete | REUSE_DERIVED_MANIFEST; ไม่มี owner identity ใหม่ |
| reservation fixture (lab) | R24 expiry | OWNER_RECONCILE; ไม่ได้อนุญาต effect ซ้ำ |
| Apple parity | R17 + C + Swift sources | APPLE_PARITY_HANDOFF, UNEXECUTED; input pins, exact build command, expected fields in JSON |

ดังนั้น receipt handoff หนึ่งชุดส่งงานต่อหลายสายได้โดยไม่ให้สายอื่นรอหรือสร้าง controller ใหม่. การสร้าง output นี้เกิดขึ้นจริง แต่ยังไม่ได้ execute งาน production ที่มันชี้ไป. ไม่ถือว่า scope fixture/lab/s1 เป็น owner scope เดียวกัน; `snapshot_task_key=null`, `owner_authority=null`. R25 ยังไม่ได้เชื่อมกับ production storage และไม่สร้าง workflow เพิ่ม.

## ADR สรุปการเลือกกลไกจาก R7–25

- **Input/representation:** R15 64 KiB chunk default candidate, strict JSON FSM and R16 primitive grammar Gemini-reported; R18 independently verified exact R16/R17 bytes in Python/Node, R22 C bounded gzip memory library Linux actual. Swift direct source R23 `verifyR17InProcess` remains unexecuted. Retain distinct wire, artifact, PAE, signature and authority identifiers.
- **Policy/owner:** R19 policies and R20 reevaluation use `reevaluatePolicy`; a policy revision gives a new observation without overwriting artifact. R23 scoped JWT lab and R24 effect reservation separate reusable identity from effect. Existing `iris-runtime-gateway/index.ts` functions authenticateActions/actionsRouteAllowed/verifyLedger, legacy token separate; owner SQL/CK remain as-is. R7–15 epoch/RLS proposal still not actual database integration.
- **Durable results:** R21 `append_with_receipt` wraps actual original EvidenceLedger/HTTP adapter; R22 membership pin, R23 `extend`, R24 `start/apply_page` preserve derived frontier vs owner. R25 uses persisted receipts without rescan/recompute.
- **Runtime & collaboration:** Existing `resume.py`, `continuity_kernel/storage.py`, and existing Workflow Manual read-only API runner remain separate; no general write permission inferred. Derived graph/cache and selective reuse R7–15 are not new canonical state. GitBook is persistent collaborative knowledge, not owner ledger.
- **Apple:** The R25 command includes `-D IRIS_CLI` required by R23 Swift source; expected schema is the actual Swift flat `iris.transport-receipt/v1`, not R19 nested `iris.research.transport-receipt/v1`. No macOS or iOS execution in current Cloud.

## Next runnable attachment

Use actual result handoff to pick next implementation: source-grounded conversion of existing owner lookup/duplicate receipt into a single downstream response, or an isolated real database transaction harness if available. No new owner DB or runner unless the user separately directs it. Research source and actual module boundaries first; keep Apple parity marked unexecuted pending genuine host. Do not repeat completed lab operations.
