# R60 — Existing owner receipt recovery without submitting work again

R59 demonstrated the actual existing REST and MCP metadata path. R60 uses that path in the existing desktop/mobile consoles; no new API, account, authority, runtime, storage layer or raw-output exposure.

## Source-fit implementation

- On an uncertain submitted response or a server-error response, read the SAME endpoint/scope owner once using existing GET /state with limit=100 and cache=no-store. Select the exact original evidence ID and expected result event/correlation; an existing valid owner snapshot showing that receipt is enough to display its result metadata. Never issue another operation POST from recovery. If the read itself is unavailable, preserve the original unknown outcome. No periodic retry or polling loop.
- The existing manual desktop read state action and mobile read-evidence command also project the previous work identity in the same scope, not a new work ID. Distinguish exact receipt, started/unresolved, incomplete owner window, full owner snapshot not recorded, owner unavailable and conflicting identity. The existing success/prior-effect/output-retention classifications remain. Raw output remains owner-only; metadata is not independent verification or permission to retry.
- A direct source finding: the original mobile service worker cache fallback could intercept same-origin state GET responses, because only health/command routes were excluded. An authenticated state response in CacheStorage could be stale or persist beyond the current session. This is a code-path observation, not evidence that anyone's live data leaked. R60 narrows the existing shell cache to exact static asset URLs, no Authorization-bearing or API requests, uses the named cache only, keeps unrelated caches, and includes the shared readback projection script in the original static shell. No new persistent client state.
- Exact patch from R58 changes five existing web files and adds one pure shared client projection file (98 total); all 92 other files unchanged. The API/owner implementation remains R58, whose actual local integrated behavior was exercised in R59.

## Reproducible artifacts

- [Existing client readback patch, 280 lines](fixtures/owner-readback-r60.patch) SHA-256 `36c5d9bc2326d34d2d079c39b570282927de0ea6d531f4a40191de8a73dbe8b7`.
- [Source/output pins](fixtures/owner-readback-pins-r60.json) SHA-256 `5cec4c613366b1edf027a04949b1fa0899c02b25c9f257164bef0cf1735eda19`.
- [Executable client exercise](fixtures/exercise_owner_readback_r60.mjs) SHA-256 `e07a886835bdbe125bc493518a1618805935c6f3d41691d37214c420132b80f6`.
- [Actual 7 grouped-case output](fixtures/owner-readback-run-r60.json) SHA-256 `f63997ba8568e7f3c9b4acb7d0c9f741f46a9621432c17f5ef2bd180b435305b`.

The source patch applied exactly to a separate R58 copy and reproduced the full candidate. The actual changed scripts passed local Node parsing and 7 grouped synthetic transport/DOM/service-worker cases: lost reply then exact owner receipt with no second POST, duplicate HTTP response with prior-effect warning, incomplete/unfinished window, mobile recovery and existing read-evidence action, offline result unknown preserved, exact correlation/scope/not-recorded semantics, and static-cache-only behavior. No real browser/service-worker install, OAuth, provider, production deployment or old fixture repetition. This completes the demonstrated local receipt-display handoff; future work should use this result as input rather than generate another review of the same code. 
