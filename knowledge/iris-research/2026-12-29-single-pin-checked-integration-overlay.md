# R38 — Single pin-checked integration patch for existing IRIS structures (Dot)

2026-12-29, 09:51 ICT. From R29/R30/R35/R37 only. No new runtime, owner, approval gate, provider or workflow. Gemini Round 34 was prepared in the existing room and the send interaction attempted, but the browser readback timed out. This chapter records the actual local composition independently; it is not claimed as a completed Gemini result.

## One reproducible integration unit

The five previously published patches have distinct responsibilities:
1. R29: existing gateway exact evidence projection, GET only; owner chain verification unchanged.
2. R30: existing caller exact read/reconciliation, no new write permission.
3. R35: existing Actions selected path transport and matching historical selection prior to reuse.
4. R37: existing Actions metadata handoff and separate fresh readback outputs; **must apply after R35**.
5. R37: byte-identical R36 HTML under existing Pages web/ plus the console nav link.

All six original source anchors were read from the connected main repo and matched prior pins. Five patches applied in a new isolated overlay using GNU patch with zero fuzz/offset. The seven resulting files have all known candidate hashes: six changed or added, one unchanged Pages workflow. Original sources unchanged. This is physical source composition rather than repetition of the prior scoped tests.

- [Single integrated patch](fixtures/iris-integrated-overlay-r38.patch), SHA-256 `214da7fd4c60957b6b39c8bc4714573bf86968f7d10ba57c44e4be01b1ceae0a`, 336 lines. Applied separately to the exact original snapshot and recursively compared with the sequential five-patch overlay: no file differences. Compiled the two modified Python files.
- [Pin-checked composition script](fixtures/apply_integration_r38.py), SHA `d3f699cb7e595a3ad263fa4ec7f990c6a3497d3894eece3b48b5dea7e6a02833`.
- [Actual composition output](fixtures/integration-composition-r38.json), SHA `2d65752c8380cdc6198b511b4277f74f78b38fb40dbdcd4e32d1b328a3de32fc`. Exact original and final file SHA values, ordered patch pins and applied path listing. Existing Pages workflow is unchanged; result reports no full CI, deploy or operation dispatch.

For a source-pinned existing checkout and a separate empty output location, save the above script alongside the five already published patch files in fixtures; run:
```sh
python apply_integration_r38.py /path/to/original-iris-core-runtime /path/to/fixtures /path/to/new-local-overlay
```
The script checks original source/patch digests, fails if the new lab path already exists, copies only the six source anchors into a new local directory, applies the patches and verifies exact outputs. It does not clone, push, change the original checkout, fetch credentials, or contact external services. The result is a portable overlay, not a complete repository. Alternatively use the single integrated patch against the exact original checkout **in a separate working copy** after matching the six source hashes from the manifest.

No original receipt or owner was re-executed. R36 exact 5017-byte HTML is preserved; R37 metadata still transports an EXECUTED_UNVERIFIED observation, not an authorized independent verifier. No previous scoped test was repeated. No GitHub Actions/OIDC, gateway production, Pages/browser/iPhone or complete CI execution in this round. The next useful work is authorized independent verifier binding and actual deployed web route/device proof when available; do not create new verification identities or run production within this research task.
