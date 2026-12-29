# R34 (Dot independent continuation) — Return the local client file to its owner, separate evidence observation

Uses the actual [R33](2026-12-29-selected-source-browser-local-continuation.md) derived file as new input; no reconstruction or previous operation replay. Gemini quota still temporarily paused; no claim of a Gemini response or independently authorized verifier.

## Existing owner route and actual new output

[consume_client_reference_r34.py](fixtures/consume_client_reference_r34.py) reads exact prior derived file (SHA-256 64c5910e8bf257cc81572fc1a3886fd0cb27611a322e2699cc8c7fb61a7625f8) and R33 bounded result (a61a63bcd5f7402cf90a75ea924a26be43e5d55fcc4d2ec79788925c4ae882f2). Resolves its sequence 3 receipt and action SHA through original CheckpointLedger and exact original Actions read_owner functions. The source check projects only path/blob/content SHA from actual recorded action; original read_owner itself deliberately excludes the selected source body. No untrusted client authority is used, no owner mutation, no additional CK checkpoint, no production route dispatch.

Actual [owner-reference-readback-r34.json](fixtures/owner-reference-readback-r34.json) SHA-256 602219d091045bc008cf5016f67445fff542631a3c890ea029066b8b20b70a3f. Returns the exact previous receipt and action digest, count 3; selected source blob 5546d252ebb7cec046e4a1e8bba26e97fa77126d, returned content SHA d3366dc633640e47c0167adc76758fe593cdd9e6374cfc98e6bd6bfe1489c0ea. Original owner file SHA 8eb41b4efb2d1365786481ad53c93816ddbe4c1a290eb0809559064f341883e0 unchanged. The raw owner has source excerpts and remains local.

## Separate observation capability

[observe_source_binding_r34.mjs](fixtures/observe_source_binding_r34.mjs) executes in a **separate Node process** with its own hash/chain/content implementation, reading pinned original CK owner, canonical index and selected source bytes, R33 derived file and result, and R34 actual owner readback. It did not call Python executor or re-run Resume. Eight new observations on the real stored data: derived input binding, 3-row chain, exact receipt+prior receipt, action digest/tool identity, canonical index Git blob+excerpt, selected source Git blob+returned content, historical status/authority unchanged, owner bytes unchanged. Node canonicalizer is valid for this particular fixture (ordinary JSON fields and ASCII object keys), not a universal cross-runtime serialization contract.

Actual [separate-source-observation-r34.json](fixtures/separate-source-observation-r34.json), SHA-256 14ca16c5aca6e701fd64a4a9565cd579fdd530caf9457e49bf829ba16acb50b9. All 8 conditions match. Node process distinct from original executor but same research owner/lab; **it is not an independently authorized verifier**. Records verified=false and independent=false with separate observation status CONTENT_AND_RECEIPT_MATCHED_LOCALLY. No historical record rewritten, no promotion to COMPLETED_VERIFIED, no claim of production, no source-body publication.

## Existing verifier interface and exact completion decision

Existing [contracts.py](https://github.com/prasong-me/iris-core-runtime/blob/main/continuity_kernel/contracts.py) blob cf94e48f360ae103e8cfde44ede00c76ced1969a defines VerificationResult (status, verified, independent, checks, readback, limitations). [host.py](https://github.com/prasong-me/iris-core-runtime/blob/main/continuity_kernel/host.py) uses IndependentVerifierUnavailable; original [assurance.py](https://github.com/prasong-me/iris-core-runtime/blob/main/continuity_kernel/layers/assurance.py) blob 49cb4954651c8055b23c0af45361c2b17e6ba77b requires separate verifier and source readback evidence. Repository search did not return a real alternative integration; do not conflate the current Actions verify job (repository pytest) with independent operation verification.

[map_verification_result_r34.py](fixtures/map_verification_result_r34.py) actually instantiates original VerificationResult and invokes original EvidenceGovernance.completion_status body from pinned source, using previously recorded action, without invoking executor. [verification-contract-r34.json](fixtures/verification-contract-r34.json), SHA-256 0b937dfd9828641ca7f1ec9dc0647d5183feae525baa0e4317b26d46e4ab7906, actual result EXECUTED_UNVERIFIED, no issues, historical status unchanged. Matching source content and a separate computation are useful evidence, not permission to promote the status.

```text
R33 local deterministic client → derived reference file
 → existing CK owner read (exact saved action and receipt, no reexecution)
 → bounded observation → separate implementation/source comparison
 → original VerificationResult shape (separate candidate evidence)
 → actual independent authority still needs a real connector/service
```

The next useful gap is transport interoperability of existing owner-facing callable contracts (e.g. current Actions route cannot carry selected paths) or real independently authorized verification. Avoid repeatedly reading the already matched local receipt unless a new consumer requires it. No new controller, storage, approval gate, or deployment created.
