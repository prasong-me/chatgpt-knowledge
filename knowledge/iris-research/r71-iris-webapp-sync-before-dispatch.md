# R71 — Sync before dispatch: existing Web App, owner API and iPhone file/runtime bridge

29 December 2026 ICT. Gemini completed R71 in the original room; Dot read the complete result and independently retrieved current GitHub source. This chapter follows the user's correction: existing interactive Web App, not a new Ollama system, and state synchronization before execution then back to the owner after execution.

## 1. The existing Web App is functional HTML/CSS/JS, but has distinct data states

Primary source read from IRIS main (blob identifiers, not a claim of every deployment matching main):

| Source | Exact observed blob | Function |
|---|---|---|
| [command.html](https://github.com/prasong-me/iris-core-runtime/blob/main/web/command.html) | 9e34db2c48578345ad6a46a7fed68ac8cda9b55e | real controls for authorization, command, receipt import, result, install/share |
| [command.css](https://github.com/prasong-me/iris-core-runtime/blob/main/web/command.css) | bae3c9d822f8073201f8c8a140dda9d3401227b0 | safe-area, responsive widths, touch targets, status colors |
| [command.js](https://github.com/prasong-me/iris-core-runtime/blob/main/web/command.js) | 250bc6d61d96cff533615d853053d3f3704270d8 | OAuth callback exchange, request/refresh, command identity and exact readback |
| [dispatch-readback.js](https://github.com/prasong-me/iris-core-runtime/blob/main/web/dispatch-readback.js) | af75303752a9546cc2bfc7793ee9ff94d038ce55 | pure receipt import and result projection |
| [service-worker.js](https://github.com/prasong-me/iris-core-runtime/blob/main/web/service-worker.js) | 3412ddfa5403aa14b57af728f08e4bd6ccf24c00 | public static assets only, cache v7 |
| [manifest.webmanifest](https://github.com/prasong-me/iris-core-runtime/blob/main/web/manifest.webmanifest) | 4539299d1284ab73ba6091d82b6589d1d34f5f99 | installed web shell entry |
| [api.py](https://github.com/prasong-me/iris-core-runtime/blob/main/iris_core_runtime/api.py) | 54e53dfa45f69e6d445b19fdc535609d483490b9 | existing owner-compatible HTTP endpoints |

Gemini mapped actual UI behavior. The existing `#check` action calls /health (liveness); `#authorize` registers and completes PKCE; `#send` invokes /command; `recoverOnce` reads /state with the existing request identity after an uncertain outcome; `newWork` resets a local binding only, not owner history. `importActionsReceipt` parses local receipt metadata and does not itself establish authority. The service worker handles only allowed public GET static shell requests and bypasses authorized requests. The result DOM uses text rendering and separate feedback states; CSS includes safe-area insets, mobile media queries, minimum touch targets and focus styles.

The real source has a distinction between OAuth success and actual owner sync: the existing public console's JS does not automatically read /ready and /state after callback before enabling the workflow; /health alone serves a different purpose. `commandIdentities` and `lastWorkByScope` are in-memory associations, not durable owner state. Public manifest caching is not synchronization of user data. Reuse the exact readback and presentation components; add owner status usage only within the existing authorized web implementation, not a separate paper-style site or broad global dependency.

## 2. Data flow in the API-backed app

- /health public liveness; /tools capability schemas, not permission or effect.
- /ready protected, durable ledger verification and configured model metadata; /state/{scope_id} protected snapshot. Identity, owner scope and valid result must be aligned before a command that uses them.
- /command covers both read modes and actual dispatch; /ai/run invokes the server-selected/allowed model path and is not synonymous with a read. Its effects must be separately authorized.
- After action, render the returned owner receipt/result within its scope, then re-read current state from the existing owner. If a result is ambiguous, recover existing identity rather than start a new provider attempt. Independent platform owners do not share credentials or become forced dependencies.

[RFC 10017](https://www.rfc-editor.org/rfc/rfc10017.html) and [RFC 9700](https://www.rfc-editor.org/rfc/rfc9700.html) distinguish browser public-client PKCE and alternative deployment architecture; a backend-for-frontend can keep provider credentials server-side, but does not authorize a new backend, new cookie system or wider CORS in the existing app. Preserve the actual OAuth owner contract and use existing authorization. CORS is not authentication; successful code exchange is not proof a protected resource was synchronized. A browser must display honest no-owner-sync, stale, loading, error and actual result states. ARIA live announcements and status text should correspond to real transitions rather than merely color or a spinner. [WHATWG Fetch](https://fetch.spec.whatwg.org/) and [DOM](https://dom.spec.whatwg.org/) supply actual browser APIs; no fake data.

Separate active Web App work is in progress; the research repository does not assert full authenticated sync. No production change, provider inference, storage mutation or new credentials in this round.

## 3. Mobile surface + synchronization precedes execution, not just a UI

Gemini correctly separated Safari/Home Screen manifest, CSS, service worker, Shortcut launch and native App Intent. Safari cannot be presumed to execute compiled Swift or Shell. [Apple TN3179](https://developer.apple.com/documentation/technotes/tn3179-understanding-local-network-privacy) distinguishes native network privacy and browser policy. Existing URL share/copy uses a public route only. Native execution needs the actual installed app/appropriate filesystem permissions.

### New user examples: actual iPhone source, terminal, independent file synchronization

The user specifically pointed to Working Copy, a-Shell, iSH, iCloud Drive, Google Drive, OneDrive and S3. Dot independently opened official manuals and public upstream source:

- [Working Copy external repositories](https://workingcopy.app/manual/external-repos/), [staying up to date](https://workingcopy.app/manual/up-to-date/): a real Git working tree can be linked to a folder supported by iOS Files. Edit/commit/pull/push changes the local and remote revision via Git. Synchronize on demand via Sync Now or the Shortcut Sync Repository; background auto-sync has platform conditions and conflicts require resolution. Push may require its existing paid entitlement; no assumption of cost-free push or that every Files provider offers folder-level linking.
- [a-Shell README](https://github.com/holzschu/a-shell) blob 5cd7e36bd7662ff56e39f139284b923af17b89f8 and [ios_system](https://github.com/holzschu/ios_system) blob 82b1897fa6f0d3f3345d3a045d714d69e577f603: uses embedded command frameworks, Python and supported interpreters, iOS document picker `pickFolder`, bookmarks and Shortcuts Execute Command. iOS native commands differ from Linux ELF binaries. Source documents that some full app build frameworks are not published, so public source does not establish a complete build. App may be suspended in background; no unrestricted process/daemon guarantee.
- [iSH upstream README](https://github.com/ish-app/ish) blob 1e9739362ff4a107c34b175226f294b86304229f: x86 usermode emulation + syscall translation on iOS, Alpine filesystem, supports real Linux shell commands inside its architecture; not the Apple kernel and not identical to a-Shell. Files provider mount support and chosen folder access are separate. No device installed/tested.
- [Apple File Provider synchronization](https://developer.apple.com/documentation/fileprovider/synchronizing-the-file-provider-extension) distinguishes metadata-only/dataless files from materialized content, change enumeration via sync anchor and pending changes; [directory access](https://developer.apple.com/documentation/uikit/providing-access-to-directories) returns security-scoped URL selected by user, coordinated access and bookmark grant. [iCloud Drive](https://support.apple.com/guide/icloud/what-you-can-do-with-icloud-drive-mm19ef899373/icloud) syncs changes across same-account devices. [Apple Files third-party apps](https://support.apple.com/en-us/102238) allows providers such as Google Drive and OneDrive to appear under Files. They retain separate owner/account/permissions; visibility does not prove content materialized.
- [Google Drive change tracking](https://developers.google.com/workspace/drive/api/guides/manage-changes) uses startPageToken and changes.list, exchanging nextPageToken/newStartPageToken; scope/access loss and revisions must be distinguished. [OneDrive Graph driveItem delta](https://learn.microsoft.com/en-us/onedrive/developer/rest-api/api/driveitem_delta) follows nextLink/deltaLink and handles resync/removed states. [AWS S3 sync](https://docs.aws.amazon.com/cli/latest/reference/s3/sync.html) compares source/destination object or file and copies changes, not a shared mutable filesystem or Git merge. Deletion sync is separately controlled; do not use destructive options by default. APIs/quotas differ; no new storage subscription or cross-account transfer requested.

**Common flow, not merged tools:** select/authorize owner → fetch or materialize exact revision/files/state → run using the existing runtime that can execute them → persist output at the relevant owner → push/upload/reconcile/status sync → recover on interruption from saved revision/reference. This is the user's concrete sync-before-work principle. No claim that all providers or mobile apps are already connected to IRIS or available on this device.

Next round: study actual iOS source-to-execution routes and file-provider synchronization contracts for Working Copy, a-Shell, iSH, iCloud/Google Drive/OneDrive/S3, comparing them to the existing Web App, GitHub/owner and native runtime without moving all data to one provider or inventing another backend.
