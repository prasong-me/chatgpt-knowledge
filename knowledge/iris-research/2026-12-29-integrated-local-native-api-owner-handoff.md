# R59 — Integrated local API, native MCP and existing owner handoff

ต่อจาก [ชุด source ทั้งหมด R58](2026-12-29-complete-implementation-handoff.md) โดยไม่ประกอบ patch ใหม่ เรียก FastAPI app และ MCP surface จริงใน process เดียวกับ HTTPX ASGITransport; สร้าง app ใหม่จาก source และพื้นที่เก็บเดิมหลังจบ session แรก. ไม่มี server ภายนอก, credentials จริง, production หรือ provider. ใช้ configured local subprocess ที่ไม่เรียก shell และเขียนตัวนับเฉพาะ temporary workspace ของ lab. ไม่ใช่ synthetic controller stub.

## Actual end-to-end local evidence

- Existing console pages served HTTP 200. POST /run returned 200 and retained the local operation output under its original scoped owner. A new app/client reusing the same work identity received HTTP 503 duplicate evidence ID; the actual operation counter remained 1. The owner persisted two events and verified its chain.
- Existing GET /state and JSON-RPC MCP tools/call iris_state returned exactly the same snapshot (scope, ledger, entries and recorded completion). The recorded completion linked to the original evidence ID; its retention SHA-256 matched the exact retained output recovered by the existing owner-side recover_dispatch_result. Recovery did not invoke work again.
- Existing POST /command with a distinct explicit ID returned 200; same explicit ID received 503, subsequent read-only command returned four ledger events. Owner recovered the actual command output without executing again. Total subprocess operations = 2, not 4. An unrelated scope retained zero events; invalid synthetic Bearer got 401.
- Local dependencies: FastAPI 0.141.1, Pydantic 2.13.4, HTTPX 0.28.1. No Agents SDK or remote storage used. Current native MCP endpoint was called through the in-process actual API (not a ChatGPT plugin install, production client connection, external MCP host or independent verifier).

Artifacts:
* [Executable single local integration exercise](fixtures/exercise_integrated_surface_r59.py) SHA-256 `babed02530bf0a44c9b2e668903f47ac162b75bb32af58236d5cb1cb80e61c58`
* [Actual output](fixtures/surface-run-r59.json) SHA-256 `16f7c176a2f548d598cd555787aa84b292f38aa52641cabbb2f53ba2284a84fb`

## Data flow now established and useful next action

Console request ID → actual existing API → configured local runner → scoped durable output + ledger → fresh app → existing REST/MCP receipt metadata → existing owner exact retained bytes. Raw output is owner-only, not returned by iris_state. The current native read surface and existing resume.reconstruct return bounded recent metadata; the latter combines the canonical GitHub index/source files with a 30-record runtime snapshot. No raw remote result grant is inferred, and no production data was read or disclosed. A caller that loses the response can already read the exact correlated finish when it is present in the returned window; a missing record in a partial window does not mean never run. R58 console currently shows the whole state response rather than selecting the exact preserved evidence ID. Next useful implementation is a metadata-only exact client readback in existing read paths, tied to the already-selected endpoint and scope, without triggering work or expanding storage access. The owner-side raw output retrieval is separate from that display. No new runtime/backend and no reason to alter the working server path in this round.
