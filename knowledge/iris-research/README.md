# IRIS Research GitBook

เล่มกลางสำหรับความรู้สะสมด้าน Data Network, Data Center, Database, Runtime, Native iOS, Event/State และ IRIS. ผลของ ChatGPT และ Gemini เป็นแหล่งวิจัยของเล่มเดียวกัน ไม่ใช่สองระบบหรือสองคลังแยก.

เริ่มจาก [สารบัญ GitBook](SUMMARY.md). ทุกบทแยกผลทดลองจริง, เอกสารต้นทาง, ข้อสรุปเชิงอนุมาน, ข้อเสนอ และสิ่งที่ยังไม่ทราบ. ใช้ข้อมูลเดิมเป็นฐานเทียบกับความรู้ใหม่จากภายนอก รักษาต้นฉบับและ append-only history ผ่าน Git. แหล่งหลักฐานส่วนตัว/ข้อมูลยืนยันตัวตนไม่เผยแพร่ใน repository นี้. การบันทึกบทวิจัยไม่ใช่การ deploy ระบบ.

- [2026-12-28 — Durable execution, receipt and independent state](2026-12-28-durable-execution-receipt.md): รวบรวมผลทดลอง ChatGPT v22–23 และการค้นคว้าจาก Gemini รอบ 4–5.
* [2026-12-28 — GitHub Runtime: observed execution and result reuse](2026-12-28-github-runtime-evidence.md)
* [2026-12-29 — State revisions, workflow run receipts and resumable artifact delivery](2026-12-29-state-revisions-run-receipts-resumable-delivery.md)
* [2026-12-29 — Owner-prefix recovery, observation boundaries and independent attestation](2026-12-29-owner-prefix-recovery-observation-attestation.md)
* [2026-12-29 — Coverage frontiers, cross-runtime byte contracts and stateless MCP](2026-12-29-coverage-frontiers-byte-contracts-stateless-mcp.md)
* [2026-12-29 — Snapshot-bound inputs, discovery dependencies and selective result reuse](2026-12-29-snapshot-bound-inputs-selective-reuse.md)
* [2026-12-29 — Partition frontiers, wire-byte envelopes and stateless MRTR handles](2026-12-29-partition-frontiers-wire-bytes-stateless-handles.md)
* [2026-12-29 — Cross-language dCBOR/JCS, RFC 9421 transport signatures, CIMD/MRTR nonces and selective reuse](2026-12-29-dcbor-jcs-http-signatures-cimd-selective-reuse.md)
* [2026-12-29 — Hybrid Git+Postgres manifests, raw duplicate-key guards and auth-fresh reuse](2026-12-29-hybrid-manifests-raw-dupkeys-auth-fresh-reuse.md)
* [2026-12-29 — Per-scope ACL epochs, JS raw JSON scanner benchmark and cross-scope delta graph](2026-12-29-acl-epochs-js-raw-scanner-delta-graph.md)
* [2026-12-29 — Single-trip RLS epoch read, strict Uint8Array scanner and early-cutoff projection atoms](2026-12-29-rls-epoch-read-uint8-scanner-early-cutoff.md)
* [2026-12-29 — Streaming 5.56MB JSON scanner, SECURITY INVOKER RLS harness and 120-node DAG cycle/GC](2026-12-29-streaming-scanner-invoker-rls-cycle-gc.md)
* [2026-12-29 — Single-pass SHA-256 maxRSS, 2-session RLS CI harness and Swift scalar chunk reader](2026-12-29-single-pass-sha256-rls-ci-swift-reader.md)
* [2026-12-29 — End-to-end 20MB stream maxRSS benchmark, ephemeral Postgres CI suite and Swift state machine](2026-12-29-e2e-stream-20mb-pg-ci-swift-fsm.md)
* [2026-12-29 — 20MB chunk sweep, strict JSON FSM and Single-Page IRIS Integration Map (R7–R14)](2026-12-29-chunk-sweep-strict-fsm-integration-map.md)
* [2026-12-29 — Zero-sleep PG FIFO handshake, RFC 8259 primitive FSM and Python/Node golden corpus](2026-12-29-pg-fifo-handshake-rfc8259-fsm-golden-corpus.md)
* [2026-12-29 — Cross-runtime Ed25519 DSSE verify, RFC 9421 gzip proxy mutation and golden-corpus-r17](2026-12-29-ed25519-dsse-rfc9421-proxy-golden-r17.md)
* [2026-12-29 — RFC 9530 coded representation, Swift SPKI adapter and runnable corpus verifiers](2026-12-29-rfc9530-coded-repr-swift-spki-verifiers.md)
* [2026-12-29 — Key-role trust policy and representation-aware receipt (R19)](2026-12-29-key-trust-policy-transport-receipt-swift-cli.md)
* [2026-12-29 — Strict gzip decode, append-only policy reevaluation and existing owner ledger (R20)](2026-12-29-native-gzip-policy-reevaluation-owner-ledger.md)
* [R21 — Exact duplicate receipt, scoped gateway and native gzip adapter](2026-12-29-duplicate-adapter-gateway-auth-swift-cshim.md)
* [R22 — Historical membership, post-auth routing and reusable C gzip library](2026-12-29-exact-lookup-scope-auth-c-gzip-lib.md)
* [R23 — Incremental frontier extension, scoped JWT and in-process Swift bridge](2026-12-29-incremental-frontier-scoped-jwt-swift-inprocess.md)
* [R24 — Paged frontier resume, effect receipt reservation and integration packet](2026-12-29-paged-resume-effect-reservation-integration-packet.md)
* [R25 — Persisted receipt composition and parallel handoff packet](2026-12-29-persisted-receipt-composition-handoff.md)
* [R26 — Owner-read continuation, historical receipt and native delivery contract](2026-12-29-owner-read-handoff-native-delivery.md)
* [R27 — File-backed delivery recovery, exact lookup and native observation](2026-12-29-file-delivery-recovery-exact-lookup-native-contract.md)
* [R28 — Independent downstream processing, exact projection and native association](2026-12-29-downstream-processor-exact-lookup-bg-reconciler.md)
* [R29 — Runtime dispatch, zero-RPC gateway patch and native companion](2026-12-29-runtime-dispatch-zero-rpc-projection-native-companion.md)
* [R30 — Scoped caller patch, reproducible offline bundle and Native CLI](2026-12-29-scoped-caller-patch-offline-bundle-native-cli.md)
* [R31 — CK continuation, Actions handoff and IntentFile export](2026-12-29-ck-continuation-actions-handoff-intentfile.md)
* [R32 — Existing CK and Resume reconstruction continuation (Dot)](2026-12-29-ck-resume-reconstruct-continuation.md)
* [R33 — Selected source and deterministic browser-local continuation (Dot)](2026-12-29-selected-source-browser-local-continuation.md)
