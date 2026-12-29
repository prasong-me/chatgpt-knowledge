# R33 (Dot independent continuation) — Selected source → existing Resume → deterministic local client file

Gemini R31 finished, quota temporarily paused. This continuation uses the actual R32 output, not another Gemini response and not a repeat of R31 or R32.

## 1. Actual selected source executed

[Prior R32](2026-12-29-ck-resume-reconstruct-continuation.md) returned an actual selected source reference and the existing MCP paths-aware tool contract. [consume_selected_source_r33.py](fixtures/consume_selected_source_r33.py) uses exact R32 JSON SHA-256 c4e120a32d4cad63981e48226ac9b1f25e3f43c988a71c76840fed8e4d7edf42 and private isolated lab owner copy with SHA-256 ee3545e3191acced66a7d8b608db73b2946e810c0518229dc0eeec390de1711b, not regenerated entries. It preserves the two-row prefix exactly. Actual original CK host and original Resume source are the same pinned files as R32; the actual existing ToolSpec registration, read_owner and bridge argument builder are used. No new controller or MCP server.

R32 selected the real path [knowledge/iris-token-free-html-execution-clients.md](https://github.com/prasong-me/Portable-Memory-Ledger/blob/main/knowledge/iris-token-free-html-execution-clients.md), fetched through GitHub connector: blob 5546d252ebb7cec046e4a1e8bba26e97fa77126d, SHA-256 d3366dc633640e47c0167adc76758fe593cdd9e6374cfc98e6bd6bfe1489c0ea, 13,306 bytes. The actual original `resume_reconstruct` runs with R32's exact selected paths argument and reads both pinned source inputs through a replay of real connector response bytes. Returned selected document 13,296 chars (entire text). No live MCP or production dispatch, no new information fabricated.

[Selected-source result JSON](fixtures/selected-source-continuation-r33.json), SHA-256 a61a63bcd5f7402cf90a75ea924a26be43e5d55fcc4d2ec79788925c4ae882f2:
- Action SUCCESS, CK workflow EXECUTED_UNVERIFIED; independent verifier remains NOT_CONFIGURED.
- New local owner receipt sequence 3, work lab-r33-c4e120a32d4cad63, entry d40876aec8bef3b9b9877d38366fcf3036584d76240d7ae1e1681804786c0f32; original read_owner confirms OWNER_RECORD_MATCHED and action digest 1f2f6b63e3853b278158a0823ff58fa5fb498d2a530b06a4ccf68231152b2d39.
- New full local CK owner SHA-256 8eb41b4efb2d1365786481ad53c93816ddbe4c1a290eb0809559064f341883e0; R32 original unchanged. Raw owner contains retrieved source excerpt and is retained locally, not published. IRIS EvidenceLedger remains separate and empty only in the lab; no write.
- Two exact source reads replayed within process, zero network calls. Source document's proposal for Cloudflare Worker/static hosting was not itself executed.

## 2. Turn the actual source's design into a usable local computation

The selected note distinguishes deterministic local JavaScript from trusted owner-backed operations, and treats static assets, external compute, and MCP Apps UI as distinct surfaces. Applied to R33: transforming a bounded metadata file into a typed handoff does not need a cloud Worker, model, GitHub PAT, or owner mutation. Receipt resolution, protected route execution, durable state, and authorization still belong to the real owner. No change to the user's existing hosted runtime, Pages, or storage.

New **executable** client capability:
- [continuation-client-r33.mjs](fixtures/continuation-client-r33.mjs) — pure deterministic Web Crypto and JSON transformation. Accept exact bounded R33 bytes and expected digest from handoff; output references selected source, prior and current owner receipts, action digest and actual recorded workflow/independent verification statuses, explicitly no authority/operation execution.
- [continuation-client-r33.html](fixtures/continuation-client-r33.html) — standalone Thai/mobile-oriented HTML candidate embedding the same pure JS, local file input/expected SHA, local downloadable result. No external resource requests or endpoint. The browser's Web Crypto requires a secure context; no claim for specific mobile file viewer/browser. This static file is not deployed to GitHub Pages and was not exercised in Safari or the real browser here.
- [run_continuation_client_r33.mjs](fixtures/run_continuation_client_r33.mjs) — Node executable calls the same module from actual R33 input. Actual console output derived bytes 1,271; [derived file](fixtures/iris-derived-continuation-r33.json) SHA-256 64c5910e8bf257cc81572fc1a3886fd0cb27611a322e2699cc8c7fb61a7625f8. Real Node execution invoked no model/API/network and does not produce a new CK receipt. It prepares references for a future independent owner-backed consumer; a matching SHA is byte integrity, not proof of authority or independent verification.

```sh
node run_continuation_client_r33.mjs selected-source-continuation-r33.json \
  a61a63bcd5f7402cf90a75ea924a26be43e5d55fcc4d2ec79788925c4ae882f2 \
  iris-derived-continuation-r33.json
```

This is a single local capability that can accompany the existing GitHub Pages console or native IntentFile flow; do not add a new infrastructure project just for it. Current status: three consecutive local CK receipts with two actual Resume handler invocations and source-selected next operation; local derivation consumes the recorded latest result; no production dispatch, no iPhone execution, no independent verifier. Next meaningful work is interoperability with existing owner-facing callable contracts or a real independent verification path (not another artificial local repeat). 
