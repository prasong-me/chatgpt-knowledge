# R57 — Existing console dispatch identity and effect-aware feedback

ต่อจาก [R56 complete source workspace](2026-12-29-complete-source-workspace-handoff.md) โดยใช้ source candidate ครบ 97 ไฟล์จาก R55/R56 ไม่สร้าง console หรือ backend ใหม่

## Direct observations and implementation

- Existing `/run` permits only scope_id, evidence_id, payload (extra=forbid), but the original web textarea included client-side routing configuration and generated a new evidence ID on each click. R57 removes caller route fields from the example and sends the real API contract. The ID stays in the textarea; clear it explicitly for new work. The page binds an ID to the endpoint/scope/payload it actually submitted, preventing accidental reuse with changed work.
- Existing command console sent no evidence_id although CommandRequest supports it. The original JS also contained malformed double-escaped regex literals (Node syntax check failed). R57 fixes the trailing slash and PKCE Base64URL regex, uses a per-page endpoint/scope/text-to-ID association and allows explicitly starting new work with the same text. Reading evidence is independent and does not discard the prior dispatch ID. OAuth refresh retries the same body and endpoint, not a new dispatch ID.
- Both existing consumers distinguish selected-route success from unresolved previous effects, acknowledged response with unavailable output, unknown transport outcome, legacy missing effect fields and unbound/unknown output retention. A successful selected route is not proof of exactly-once execution or delivery. HTTP/non-JSON failure does not declare that work is blocked or did not occur.
- Uses the existing page/Bearer/OAuth flows and read-back display. No new endpoint, storage owner, durable browser state, runtime, token persistence or approval gate. Mobile association lives only for the current page; a reload is not durable identity recovery. Server-side readback remains owner evidence, not browser memory. Updated original mobile shell cache name to distinguish renewed assets; no actual offline/mobile deployment asserted.

## Reproducible artifacts

- [Source patch, 285 lines](fixtures/console-r57.patch), SHA-256 `54c2f09ce87638abb48a0c3494eee6548acb03c0e9d1a38af73c7fa56a8be978`
- [Before/after exact SHA-256 pins](fixtures/console-pins-r57.json), `eb77dbcc4fdfb8d60547865b1ebeda0b774f30db3fbc84f4ac424b2f38b7e0f9`
- [Local executable Node VM exercise](fixtures/exercise_console_r57.mjs), `187151bd3463b3ca729d57406f68378a1404949f378e8674acf4d786c472dc2e`
- [Actual lab output](fixtures/console-run-r57.json), `58d471150c8868da22a23f24af96ec2a6fc720e53f1d28d70d04cea7691fdffe`

Apply the patch once to R56 prepared full workspace, not the original deployment. The actual separate candidate changed 7 web files only; 90 other files remained byte-identical. Exact git apply to fresh R56 copy reproduced the candidate. Node syntax checks passed for modified scripts. Seven grouped new cases ran actual app.js/command.js in local Node VM with synthetic DOM/HTTP/OAuth: valid /run contract, unknown response then same ID, differentiated R54 statuses, original scope binding, explicit new work, command read-back then same ID, OAuth refresh same exact body, invalid/non-JSON response uncertainty. No real browser, real OAuth or provider interaction, CI, production mutation, deployment, or proof of remote receipts. Previous R55/R56 remain intact. Next: one practical complete source package/patch handoff for the existing runtime with these changes, preserving the source tree and the GitBook as common index.
