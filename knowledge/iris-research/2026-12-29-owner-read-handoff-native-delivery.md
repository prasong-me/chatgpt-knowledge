# R26 — Owner-read continuation, historical receipt and native delivery contract

29 ธันวาคม 2026 · Gemini × ChatGPT · ต่อจาก [R25](2026-12-29-persisted-receipt-composition-handoff.md) และ [R21](2026-12-29-duplicate-adapter-gateway-auth-swift-cshim.md).

## สิ่งที่ลงมือทำจากผลเดิม

Gemini R26 รายงาน dispatch 6 handoffs กับ owner fixture จำลอง; ใช้ bounded read_snapshot. ไอรินต่อยอดโดยใช้ source class จริง `EvidenceLedger` และ `SupabaseHttpEvidenceLedger` จาก repo เดิม (local source blobs 8c40fe4640dc592e136b276931f7f7f42910a343 และ af333ad3aa0fc6bbf57d5a7b0dac7311c18d575b ตามลำดับ). ไม่อ้างว่า fixture คือ owner production. รับ R25 ที่ pin SHA-256 470c959779f4ae43d91b68ddea2680ccb393bd98edef7378dd2b38db7cc0d7bf และ R21 receipt pin 9d19478b1e1f1239c199a066174c09d6196f03ba8a06b7853dac48f032aa795a. สร้าง output ที่ใช้ต่อได้จริงแยกจาก input.

| Artifact | Commit | Blob |
|---|---|---|
| [consume_handoff_r26.py](fixtures/consume_handoff_r26.py) | `2bd6c791d91f0acccfa9b67315d7bdef07aca1ed` | `494d8b91e81ba16fdd349007276a05ad836629db` |
| [lab-owner-r26.jsonl](fixtures/lab-owner-r26.jsonl) | `5fbefa99ff383b79e6309d22f4092f20605354be` | `7d72baedee4dafbbd22062f5df572fba272c145f` |
| [downstream-handoff-r26.json](fixtures/downstream-handoff-r26.json) | `399195e4b3cf3ffea2366720dbe24ea69877ead9` | `eb3bfb2cd71d352f8618c0554cdd8b23017c8b53` |
| [native-delivery-contract-r26.json](fixtures/native-delivery-contract-r26.json) | `f02f21b9a98cf4bc57e0eea9a96d0f99c23242c3` | `a8029743eb6cd93bb2107bde872414d9711b5ce2` |

### การทดลองที่เพิ่มขึ้น (Python actual)

- Seed local owner fixture ใหม่ 101 records ผ่าน class จริง; fixture bytes 26,551 B, SHA256 `3a3cd302c38ff3a21dfc354cc55fa008296287512922da990664627395d02c25`, head `3358eac0e7e1856896b091ca6db1c2bda2f4a934d60c7be9f57c4a3b841a860d`. Seed เป็น preparation แยกจาก consumption, timestamp fixed for reproducibility.
- Bounded `SupabaseHttpEvidenceLedger.read_snapshot(100)` class จริงใช้ transport จำลอง **GET เท่านั้น** และคืน DUPLICATE_UNRESOLVED สำหรับ old x นอก window. ไม่พบ ≠ ไม่มี effect. HTTP owner exact lookup ยังไม่อยู่ใน client/gateway contract ที่พิสูจน์แล้ว.
- Local `EvidenceLedger._read_verify()` ภายใน lock (internal local-only helper, ไม่ใช่ public gate route) คืน fully verified history. Exact scope/event/payload match ได้ x ใน fixture นี้ hash `40cf40c97f3178c9bf7fc34e4f5026f275ae8a7c5c5421a62e6d24ab0fd930a1`; **ต่างจาก R21 entry hash**. นี่คือการแสดง capability ด้วย owner lab ที่แยก identity ไม่ได้กู้ R21 owner เดิมที่ไม่ถูกเก็บไว้.
- Scope mismatch, event conflict, payload conflict, invalid verification distinct. Eight new assertions passed; no append during consumption, SHA256 ของ owner file เท่ากันก่อน/หลัง. Saved owner fixture and downstream output readback exact. Output SHA256 `845742edfd36f48a0f02909b057f193fdfc52680f84e8927bc08607e0b4ec6f6`.
- R25 six streams: preserve policy observations, reuse R21 persisted receipt (not new owner proof), old x local proof / HTTP miss, reuse derived manifest pin, expired reservation OWNER_RECONCILE_PENDING (no bound effect receipt in input), Apple parity unexecuted. ไม่ให้ทุกสายหยุดเพราะสายเดียวขาดข้อมูล.

Reproduce using the exact original runtime source on PYTHONPATH, with the R21/R25 GitBook inputs in fixtures: `python consume_handoff_r26.py /path/to/fixtures` (writes a fresh isolated fixture/result; don't overwrite published originals). For next consumer, read the published `lab-owner-r26.jsonl` in a separate fixture workspace rather than reseeding; preserve its SHA.

## PostgreSQL mechanism (source-backed, not executed)

Gemini and Dot found no local PostgreSQL binaries; Dot also checked `@electric-sql/pglite` unavailable. [PGlite Socket docs](https://pglite.dev/docs/pglite-socket) explain multiple socket clients multiplex over one underlying connection; useful for single-session SQL semantics when installed, but not independent PostgreSQL backend-session contention. Real existing owner SQL `iris_append_evidence` and advisory transaction lock need an actual two-session PostgreSQL lab for concurrency proof. No new DB/schema/deployment here. Do not conflate a synthetic transport with database execution.

## Native background delivery

[Apple background URLSession](https://developer.apple.com/documentation/foundation/downloading-files-in-the-background) supports file-based background transfer and re-association with a stable session identifier after system relaunch. [AppIntent](https://developer.apple.com/documentation/appintents/appintent) / [creating an intent](https://developer.apple.com/documentation/appintents/creating-your-first-app-intent) permits one-shot invocation. An enqueue acknowledgement ≠ delivery receipt, and user force quit is not equivalent to system suspension. Delegate response, persisted original payload and owner readback remain separate. The recommended typed delivery contract is saved as JSON. No Apple host compile or network invocation.

Gemini's example accepted arbitrary gateway URL + blank token and posted generic receipt. Actual gateway source R21/R24 shows scoped GET ledger and existing CK-specific GET/POST, not a confirmed arbitrary native receipt POST. Therefore retain existing route ownership and scope-bound identity, do not add unsupported endpoint or place a token into the artifact. Native ingress contract remains unestablished, not blocked by nonexistent new approval. Host can enqueue only for an existing authorized destination/operation. Keep device pending transfer state distinct from IRIS owner evidence.

## Next use

Read the R26 saved fixture and downstream output, consume existing owner receipt and create a separate delivery observation with no repeat compute. For remote old-ID lookup use actual existing read route; if it lacks exact historic row, study minimal exact owner lookup interface grounded in source and preserve independent CK and workflow scopes. Native source and actual lab PG continuation proceed in parallel.
