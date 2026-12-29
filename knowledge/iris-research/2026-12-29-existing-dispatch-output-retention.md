# R52 — Preserve the existing dispatch route output and recover by its genuine request ID

R50 is the starting candidate. This round follows the actual independent general dispatch path, not the direct Agent output path and not the autonomous worker.

## Actual source and data flow

[RuntimeController](https://github.com/prasong-me/iris-core-runtime/blob/main/iris_core_runtime/controller.py), [route adapters](https://github.com/prasong-me/iris-core-runtime/blob/main/iris_core_runtime/routes.py), [API](https://github.com/prasong-me/iris-core-runtime/blob/main/iris_core_runtime/api.py), and [registered dispatch tool](https://github.com/prasong-me/iris-core-runtime/blob/main/iris_core_runtime/tools.py) establish this sequence:
- Existing request evidence ID → original scoped owner appends DISPATCH_STARTED → configured primary/secondary runner → original DISPATCH_FINISHED under request ID + `:result`, with correlation ID and attempts.
- Command runner captures stdout, HTTPS POST adapter reads and decodes a bounded response, Python callable returns its actual value. The original controller discards the successful `RouteResult.output` when constructing its final metadata; neither ledger nor returned metadata carries that output. Existing result metadata is already durable when original append commits, and a replay of the original request ID is rejected before dispatch. That is not the same as retaining raw route output.
- The HTTP adapter reads at most 1,000,000 bytes and decodes text. This is an adapter result, not proof of a complete endpoint response. Python arbitrary objects have no universal lossless JSON representation. Do not claim reconstruction from status alone.
- [Existing local ledger](https://github.com/prasong-me/iris-core-runtime/blob/main/iris_core_runtime/evidence.py) verifies all records under its own lock, though ordinary snapshots return at most 100. The candidate R30 historical exact projection is **Actions-identity-only**, not a general runtime privilege. This round uses full existing local owner verification and bounded ordinary snapshot for other owners; absent from a truncated window is not absence.

## Implemented candidate

[Patch over R50](fixtures/dispatch-result-r52.patch) changes the existing controller and shared low-level filesystem helper, carries the exact existing R45 byte retention operation into that helper, and adds a dispatch result association helper. It does not replace runners, create a new owner, change original route selection/replay behavior, or register another API/MCP tool. R45 continues to use its original distinct Agent result identity and path; only the identical create-only file primitive is shared.

The genuine request ID is already known before operation, so its SHA-256 safely derives the private workspace path. Actual successful adapter output is retained before DISPATCH_FINISHED for **the original local-file owner only**: exact UTF-8 for text and strict JSON value encoding for supported JSON types. Unsupported representation or file retention uncertainty is distinct from operation success; remote output-owner unbound is distinct from retained. The original completion event carries only artifact reference, encoding, size and hash, along with its existing metadata. Its returned API-compatible metadata contains no raw output. The private source-side `RuntimeController.recover_result` reads the scoped verified owner, correlates the original identity and historical completion, and returns exact bytes/value privately, not a new effect. If a file exists without completion, the result remains unresolved. Prior legacy outcome metadata remains recoverable when observed, without pretending it retained the discarded output.

## Actual local execution

The four-file patch applied to a fresh copy with no fuzz/offset and compared byte-exact to candidate. Python compilation passed. Source anchors SHA-256: controller `e78921ef9a4edebcdbf5dd0f208a253f11dd053a841fde8d42cbbcb4c0b0c479`, security `a7d2fe61dca392e7c649f1e077e2a1e51f2187b10128b973e6a17806903c1a29`, R50 local_agent_output `0e0f9cdb465ba2da1e4816ca27de5c9aa29a2737b8c638caaade69345ce869eb`. The new dispatch_result path is an addition; remaining original modules were carried unchanged.

[Exercise](fixtures/exercise_dispatch_result_r52.py) and [observed output](fixtures/dispatch-result-run-r52.json) cover six new cases using the actual fitted controller, actual original local ledger, genuine local process exit, and benign synthetic work (not production):
1. Process dies after file retention but before finish append: new process returns started/unresolved; the output is an orphan, not promoted; compute counter stays one.
2. Process dies after finish append before response: new process recovers exact JSON value, without compute.
3. Original duplicate dispatch rejection remains.
4. Exact local recovery after 101 later ledger records, beyond ordinary snapshot window.
5. Synthetic remote snapshot client: historic completion yields metadata only; missing history not treated as absent. This case is a stub, not remote service proof.
6. Actual original command adapter executes a benign local command and its exact stdout is recovered privately.

Patch SHA `844e771f0ab3f9984e9add06dffe2b85e930986c44bef339d49bd188eca9af91`, exercise SHA `c0f255a507d1eae244751e9e19a370740b2805f1f22eba05cdbedf912a8ac943`, result SHA `2bc0bcc66bd777c023e4d142c9b0682e6eb23c788965380ae16d08c7c782375e`. Not a general remote owner implementation, full CI, external HTTPS operation, production call, or prior fixture rerun.

## Separate remaining connection

The existing runner's retries/fallbacks are another effect boundary. All non-ok route outcomes currently consume retries; HTTPS POST timeout/error does not show whether the server applied an operation. [RFC 9110 §9.2.2](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2) distinguishes idempotent request semantics or reliable knowledge of non-application from a mere lost response. The source does not establish target-specific semantics in the general route configuration. This candidate addresses delivery/retention, not retry authorization; unchanged two-tier behavior must not be confused with exactly-once effects.

The direct Agent path is different: [original lifecycle hook](https://github.com/prasong-me/iris-core-runtime/blob/main/continuity_kernel/agent_events.py) relates request session and trace but its append payload uses event_id rather than the ledger's required evidence_id; the original completion run ID is generated later. That is a source-level gap, not a measured historical event loss. R51's private object reference helper uses the latter exact run ID and has no cross-process pre-append lookup from the request alone; its Blob size check occurs after download. R52's genuine request identity lets it cover a new boundary without creating an owner, but it does not transfer that identity contract to the independent Agent path.
