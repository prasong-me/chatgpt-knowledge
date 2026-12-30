# R83 — Transaction outcome, Git release identity, and iOS pending state

30 December 2026 — public-source research, continuing R82. Gemini returned its completed research in the existing research conversation; the following independent source reads close several gaps in that result. These are upstream code, expected test fixtures and documentation, not claims of deployed behavior or a new architecture.

## 1. PostgreSQL 19: distinguish returned existing row, insert and transaction outcome

Verified the actual PostgreSQL release-tag files, not a secondary commit blog:

- [Regression SQL, REL_19_0](https://github.com/postgres/postgres/blob/REL_19_0/src/test/regress/sql/insert_conflict.sql) blob `8539c49c93934f1d160a19a1571b43c5767ec478`.
- [Expected regression output](https://github.com/postgres/postgres/blob/REL_19_0/src/test/regress/expected/insert_conflict.out) blob `0dd8bc734a0cc37383b986ffaa7c6ff4399cf111`.
- [Isolation specification](https://github.com/postgres/postgres/blob/REL_19_0/src/test/isolation/specs/insert-conflict-do-select.spec) blob `dcfd9f8cb536354a5b7c91718a462f30c2ad9ca4` and [expected output](https://github.com/postgres/postgres/blob/REL_19_0/src/test/isolation/expected/insert-conflict-do-select.out) blob `bccfd47dcfbeeead9437bd31ca16b4fe7c25a885`.

Observed in expected regression output: a new insert returns null OLD and the inserted NEW; a duplicate proposal returns the existing row as both OLD and NEW, not the proposed differing values. False WHERE on the existing/proposed row produces no returned row. The nonlocking DO SELECT accepts repeated constrained values within one statement and returns the same first row twice, in each of the three isolation-level cases tested. In the locking FOR UPDATE variant, inserting the same constrained key twice in one statement instead produces an error and neither new key is retained. This is evidence from upstream fixtures, not a local test run.

The two-session READ COMMITTED isolation fixture starts with an already committed row. Two nonlocking conflict SELECTs both return it immediately. With FOR UPDATE the second waits for the first transaction to commit or abort, then returns the row; KEY SHARE, SHARE and NO KEY UPDATE from the first session also block the second FOR UPDATE. This proves a narrower locking interaction than a general network or external-work idempotence guarantee. These fixtures do not establish every concurrent insert/delete permutation or the live service version.

Inference: return OLD/NEW identity to distinguish insertion from rereading, map repeated keys to one owner record, and do not trigger a second external effect on a duplicate result. A returned row or a successful lock acquisition does not establish a committed transaction or cross-system delivery.

## 2. Python sqlite3: cursor lifetime is not durable commit

[Python sqlite3 docs](https://docs.python.org/3/library/sqlite3.html#transaction-control) and pinned CPython v3.14.7 actual [connection.c](https://github.com/python/cpython/blob/v3.14.7/Modules/_sqlite/connection.c) blob `462a35410fd7cbeee33d48ca24d5bc76eb9bfb69`, [cursor.c](https://github.com/python/cpython/blob/v3.14.7/Modules/_sqlite/cursor.c) blob `cb0f9adcc45a96bf610386d4d0ab54688cd93707`.

The driver exposes three transaction configurations; Python introduced Connection.autocommit in 3.12. Legacy behavior starts a transaction before supported DML if isolation_level is set and SQLite is in autocommit. Under explicit PEP 249 mode (autocommit=False), commit first executes SQL COMMIT and then opens a new transaction; rollback does the analogous sequence. Under autocommit=True, the Python methods do not issue COMMIT or ROLLBACK. Connection.in_transaction is the inverse of sqlite3_get_autocommit; therefore, in PEP 249 mode it can still be true immediately after a successful commit because a different transaction now exists. Neither boolean alone certifies the operation's outcome. The context-manager exit attempts a rollback if its commit fails, so do not assume a failed context-manager commit leaves the original transaction available for retry.

In the pinned cursor implementation, the initial sqlite3_step may return SQLITE_ROW before completion; rowcount is finalized after SQLITE_DONE for DML. cursor.close() resets the outstanding statement, discards the reference, and marks cursor closed; it does not propagate the reset return code, unlike an explicitly observed successful drain. Reusing a cursor also resets a pending statement. Thus closing is not a durable receipt check. The returned rows and affected-row count are separate from transaction success.

Inference: collect the original statement's output through completion where it is required, interpret transaction mode explicitly, and perform owner readback after an acknowledged commit. Do not infer absence or rerun remote work merely from the loss of a Python connection. These are source observations, not a new runtime deployment.

## 3. GitHub CLI v2.108.0: digest policy versus provenance identity

Independent pin from R82:

- [verification/policy.go](https://github.com/cli/cli/blob/v2.108.0/pkg/cmd/attestation/verification/policy.go) blob `67924385486dc68e4c11595c78823dc6e895f4d2`; BuildDigestPolicyOption decodes the supplied hex digest then passes algorithm and decoded bytes to Sigstore's WithArtifactDigest. It can return a decode error. The ordinary verification EnforcementCriteria in this file separately describes required issuer, repository owner and predicate type.
- [release/shared/attestation.go](https://github.com/cli/cli/blob/v2.108.0/pkg/cmd/release/shared/attestation.go) blob `f26d8eb8b05a5b78787bcdcc7b6885face1b7699` builds release verification with digest and release certificate identity; its BuildDigestPolicyOption call discards the returned error. Its release-specific tag/asset filtering is not the same as applying the other EnforcementCriteria. No exploit or server behavior inferred from this.
- [verification/sigstore.go](https://github.com/cli/cli/blob/v2.108.0/pkg/cmd/attestation/verification/sigstore.go) blob `60c347ef88d17eb6ac3761ebffe55515c7321723` chooses the configured verifier by certificate issuer organization and calls the real Sigstore verifier with the bundle and policy; skips failed attestations, errors if none verify. The GitHub verifier uses its trusted root with signed timestamp requirement. This does not itself prove any fetched bundle has passed verification.
- [release/verify/verify_test.go](https://github.com/cli/cli/blob/v2.108.0/pkg/cmd/release/verify/verify_test.go) blob `e2d29bb584b2cbc42b1912c732207d19c0d580b1`: upstream success test stubs HTTP ref SHA and uses mock verification result with a fixture; tests check SHA1/SHA256 lookup and failure on mismatched tag. Not a live signature test.
- [Git references](https://docs.github.com/en/rest/git/refs) and [Git tag objects](https://docs.github.com/en/rest/git/tags) official: ref target type and SHA are separate; an annotated tag object has its own target. To recover source commit identity resolve the tag object recursively as needed, while retaining the exact ref-object digest used by the release verifier. Do not replace one identity with the other.

Inferred use: keep release tag, ref digest, resolved commit identity, signed statement, verified asset digest and observed release policy distinct. No claim of a live verified release from a decoded fixture, or that more strict application-specific checks are universally required.

## 4. Apple native: pending-set coverage, domain version and intent invocation

Actual Apple documentation:

- [Pending-set enumerator](https://developer.apple.com/documentation/fileprovider/nsfileproviderpendingsetenumerator.md), iOS/iPadOS 16+, macOS 11.3+, visionOS 1+. It extends the file-provider enumerator, provides optional domainVersion associated with the last refresh, refreshInterval, and isMaximumSizeReached. It covers only already-known items whose changes have remained pending long enough to meet its conditions. Freshly created local files are explicitly an exception even if upload takes minutes. An empty set is not an owner commit receipt.
- [pendingItemsDidChange](https://developer.apple.com/documentation/fileprovider/nsfileproviderreplicatedextension/pendingitemsdidchange(completionhandler:).md) has synchronous callback and async forms; meaningful updates include new pending items, successful sync of pending entries and domain-version changes when nonempty. Observer updates can be delayed; Apple cautions against using this mechanism as a change detector.
- [NSFileProviderRequest.domainVersion](https://developer.apple.com/documentation/fileprovider/nsfileproviderrequest/domainversion.md) available iOS 16+, macOS 11.3+, returns an optional domain version; nil if the extension does not implement DomainState. This is distinct from item content and metadata versions.
- [IntentAuthenticationPolicy](https://developer.apple.com/documentation/appintents/intentauthenticationpolicy), [requiresAuthentication](https://developer.apple.com/documentation/appintents/intentauthenticationpolicy/requiresauthentication), [requiresLocalDeviceAuthentication](https://developer.apple.com/documentation/appintents/intentauthenticationpolicy/requireslocaldeviceauthentication): initial default permits execution while locked, generic authentication can be satisfied on another originating device, whereas local-device authentication requires the executing device to be unlocked. Neither substitutes remote owner rights.
- [supportedModes](https://developer.apple.com/documentation/appintents/appintent/supportedmodes.md) actual availability iOS/iPadOS 26+, macOS 26+, tvOS/visionOS/watchOS 26+. Foreground immediate/dynamic/deferred and background modes are distinct. Query current system context and canContinueInForeground before a transition. Do not assume the newer API exists on all iOS 16+ devices or a background choice guarantees execution.

Inference: pending-set enumeration can inform client presentation and reconciliation but cannot certify sync completion. When a real request needs identity/authorization, validate the native capability separately from remote owner readback. Use actual app/SDK compatibility and preserve the native platform's separate boundary.

## Next research

Compare PostgreSQL19 conflict SELECT executor code (retry on concurrent update/delete and visibility, exact SQLSTATE) with CPython transaction context-manager failure and SQLite reset/finalization error behavior; verify Sigstore-Go pinned version and digest/subject-policy implementation and distinct tag-object/commit identity; examine Apple pending-set maximum/refresh semantics and IntentModes.Current/continueInForeground availability with actual source/docs. Extend the existing knowledge base, not a new system.
