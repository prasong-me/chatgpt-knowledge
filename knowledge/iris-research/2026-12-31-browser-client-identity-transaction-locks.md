# 2026-12-31 — Recovering Web client request identity across page loss: IndexedDB, Web Locks, storage partitions

## Research position

Continuation of [R71](r71-iris-webapp-sync-before-dispatch.md), [R72](r72-iphone-file-sync-on-device-exec-iris.md), [R84](r84-pg19-executor-sigstore-go-fp-pending-cli-catalog.md), and the [single personal client study](2026-12-30-single-personal-client-owner-runtime.md). README/SUMMARY and the navigation map were read on 31 December. R84 contains the latest numbered Gemini+Dot result visible in SUMMARY at the start of this round; the personal client chapter explicitly says Gemini R85 was pending when written. No new Gemini output was obtained in this round, and none is attributed to Gemini. This chapter adds the browser-side persistence/concurrency mechanism, not another runtime, workflow, or owner database.

## 1. Direct source observation: a gap between owner recovery and mobile client continuity

Current IRIS main files fetched through GitHub, not a deployed device test:

- [web/command.js](https://github.com/prasong-me/iris-core-runtime/blob/4d5706a9bb78bb2da28cf1e248b658ea2153b812/web/command.js), observed blob `250bc6d61d96cff533615d853053d3f3704270d8`: lines 75–92 define in-memory commandIdentities/lastWorkByScope, keyed by endpoint/scope and command text; lines 120–151 generate evidence_id, send POST /command and recover once with /state/{scope}?limit=100 after uncertain work outcome. Page discard loses these maps. The OAuth PKCE verifier/state/client ID use sessionStorage only for callback, while access/refresh tokens live in page memory. Lines 38–48 clear callback material. Refresh resends the same request rather than inventing a new ID.
- [web/dispatch-readback.js](https://github.com/prasong-me/iris-core-runtime/blob/main/web/dispatch-readback.js), blob `af75303752a9546cc2bfc7793ee9ff94d038ce55`: existing pure project(snapshot,scopeId,evidenceId) distinguishes OWNER_SNAPSHOT_UNAVAILABLE, EVIDENCE_ID_CONFLICT, STARTED_RESULT_UNRESOLVED, OWNER_WINDOW_INCOMPLETE, NOT_RECORDED_IN_OWNER, and RECORDED_DISPATCH_RESULT. It matches DISPATCH_STARTED and DISPATCH_FINISHED with the evidence/correlation identity; raw_output_retrieved stays false. Absence from a bounded window is not absence from the owner. Even complete historical absence is an observation at that instant, not proof that a previously transmitted request cannot still arrive.
- [iris_core_runtime/api.py](https://github.com/prasong-me/iris-core-runtime/blob/main/iris_core_runtime/api.py), blob `54e53dfa45f69e6d445b19fdc535609d483490b9`: CommandRequest accepts evidence_id and scope, /command sends them to RuntimeController, and /state is bearer-protected. /ready verifies the configured default ledger; it does not itself prove the selected scope is synchronized.
- [web/service-worker.js](https://github.com/prasong-me/iris-core-runtime/blob/main/web/service-worker.js), blob `3412ddfa5403aa14b57af728f08e4bd6ccf24c00`: caches only enumerated public static GET shell assets; authorization headers and every other URL bypass CacheStorage. Preserve this boundary.

R71 already identified in-memory identity and sync-before-dispatch; the new question is how to retain **the reference to an existing request** across mobile page loss and coordinate multiple views, without moving owner state or credentials into the browser.

## 2. New upstream mechanisms, read 31 December 2026

| Mechanism | Primary evidence and observed semantics | Limit |
|---|---|---|
| IndexedDB transaction | [W3C IndexedDB 3.0 WD 29 Oct 2026](https://www.w3.org/TR/2026/WD-IndexedDB-3-20261029/#transaction-lifecycle), [IDBTransaction](https://www.w3.org/TR/2026/WD-IndexedDB-3-20261029/#transaction). Individual request success precedes possible transaction failure; transaction complete is the commit notification. A strict durability hint asks the UA to favor persistent-medium completion over speed. | A hint is not a universal power-loss guarantee, and local completion is not remote owner commit. |
| Browser coordination | [W3C Web Locks WD 12 Nov 2026](https://www.w3.org/TR/2026/WD-web-locks-20261112/) §§2.1–2.6, 6.1: shared/exclusive named locks coordinate agents sharing the same storage bucket, even unrelated contexts; profiles/private sessions are separate. [WebKit Safari 15.4 release](https://webkit.org/blog/12445/new-webkit-features-in-safari-15-4/) documents Web Locks and BroadcastChannel support from iOS/iPadOS 15.4. | Cooperative local lock only; no remote fencing, authorization, cross-device mutex, or proof of network effect. A lock can disappear with its context. |
| Storage retention | [WHATWG Storage Living Standard](https://storage.spec.whatwg.org/) updated 21 Dec 2026, sections 5–8; persist() requests persistent storage and persisted() reads its mode. [WebKit storage policy, 10 Aug 2023](https://webkit.org/blog/14403/updates-to-storage-policy/) documents support in Safari/iOS 17+, per-origin quotas, whole-origin eviction under pressure, and heuristic persistence including Home Screen use. | Persistence is not a backup, not a guarantee that users retain their data, nor proof that Safari, Home Screen app and an embedded third-party client share a partition. Quota estimates are estimates, not reservations. |
| Network retry | [RFC 9110 §9.2.2](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2) distinguishes idempotent HTTP semantics from an uncertain communication outcome. | POST recovery must use the actual application contract; loss of a local lock or a client timeout does not make the previous request harmless. |

The two W3C texts are working drafts, not final Recommendations. WebKit's released support is separate evidence; no installed iPhone browser version or actual device persistence is assumed.

## 3. Inference — mapping the mechanisms to IRIS without new authority

R84 distinguished SQLite statement output from database completion; the same distinction now applies at the UI boundary: successful IDB add request < local transaction completion < remote acceptance/owner observation (different facts, not ordered requirements for every IRIS operation). R71/R72 sync-first and native file continuation remain valid. The newly identified capability is a small recoverable *client reference*, not a replica of the evidence ledger.

For the existing personal console, a possible application is to retain only the minimum non-secret association of logical request identity, endpoint identity, authorized owner/scope context and existing evidence_id in a browser-local transaction, when permitted. Use an opaque logical request key rather than deduplicating all equal command texts: the same text can be intentionally submitted as different work, as the existing New Work control indicates. Do not store bearer tokens, OAuth callback material, raw results, private command text, or blindly copy sensitive metadata into public artifacts. A local identifier is not proof of account ownership. Where endpoint or scope is sensitive, retain the reference only under an appropriate local data handling policy; this is a design option, not a new universal IRIS data contract.

A local exclusive Web Lock for one specific logical request can coordinate reference creation across cooperating tabs in one storage bucket. An IDB unique key and readwrite transaction can also arbitrate the same record without a separate locking API if that is the only shared resource; a duplicate must be distinguished from an unrelated new work item. Do not globally serialize independent IRIS nodes or hold an IDB transaction open while waiting for HTTP. Commit local reference independently of network activity. If the document disappears after submitting, open the existing owner recovery route for that reference after authentication; do not use a released Web Lock as permission to submit again. BroadcastChannel may update the presentation of other live views but is not a durable transport or receipt.

Recovery outcomes under this candidate mapping:

| Event | What is known | Existing IRIS path |
|---|---|---|
| Local record transaction aborted before any submit | This proposed reference was not committed; no network effect is asserted. | Local reference creation can be retried if no submission was made. |
| Local reference committed; page exits before/around POST | Local intent survives if retained; dispatch outcome may be unknown. | Reauthenticate as necessary and use the original evidence_id with protected owner readback. |
| Owner reports matching finished record | Historical owner metadata recovered; raw output and independent verification separate. | Existing dispatch-readback projection; use owner output path if authorized, not a new dispatch. |
| Owner window incomplete or start without finish | Result unresolved. | Keep reference; don't silently create another ID to bypass uncertainty. |
| Browser store absent after eviction or private-session exit | Local reference unavailable, not proof remote work absent. | Recover through existing owner records/receipt if available; no automatic replay. |

Storage Lifecycle remains owner state/evidence; Workflow Lifecycle still determines real execution using existing route/owner contracts; the client adapter only carries a recoverable locator. Native Files/Shortcuts receipt import remains another entry path, not a fallback that bypasses authorization. GitHub Actions CK receipt and direct command evidence_id remain distinct types; do not translate one into the other.

## 4. Compare fit and remaining evidence

- Existing memory-only map: no persistent browser data; appropriate for short-lived sessions, but lost on reload or OS discard.
- IndexedDB reference + transaction completion: can reduce accidental creation of new IDs after interruption without another service or provider. Local storage partition, retention, privacy, and compatibility need actual device validation.
- Web Locks: useful only for overlapping client contexts; if atomic creation via IndexedDB is enough, omit an extra lock. Remote exactly-once still depends on owner-side effect semantics.
- Owner readback remains the canonical recovery option, regardless of client implementation. Existing bounded window and exact-owner lookup availability must be respected. Avoid new endpoints or storage owners solely to support local continuity.

No tests were run, no new source or production changes, no device installation, deployment, provider call or cost. This is source-backed research. Unresolved: actual Safari/Home Screen partition behavior for the deployed origin, whether strict durability is supported for the installed version, whether a reference can be recovered after deliberate eviction, and whether a particular unresolved dispatch can safely be retried by its real target. The useful next evidence is actual same-origin page restart/multi-view behavior plus existing owner association, not another generic prototype or repeated R58 packaging.

Research practice (parallel lookup, shared results within one research round) is distinct from runtime scheduling, authority and architectural contracts.
