# R63 — Owner snapshot windows, audience-bound receipt handoff, client capability discovery

29 December 2026 • Gemini's new research response was received in the existing research conversation. This chapter synthesizes the new, public technical mechanisms against the real IRIS release; it does not treat the proposed examples as deployed modules.

## 1. Owner-state window, not a second ledger

PostgreSQL `STABLE` SQL/PLpgSQL functions use the snapshot of the enclosing query. This lets verification of the chain and the selection of the recent rows observe the same committed state even while later records are appended. Plain SELECT generally takes an ACCESS SHARE table lock, which is compatible with INSERT's ROW EXCLUSIVE lock; that does not make schema changes or other locks harmless. A keyset cursor for older pages can carry an immutable sequence/ID and hash instead of an offset, but separate calls need explicit snapshot/head semantics. Do not keep a transaction open while waiting for a person or another platform.

**Actual IRIS implementation.** [PR #36](https://github.com/prasong-me/iris-core-runtime/pull/36) fixes the existing Gateway read path (no replacement runtime). Existing Database Owner verification and bounded recent window now share a statement snapshot through `iris_read_verified_ledger_window`; the Gateway verifies the returned scope/order/head and sends the existing response structure. Migration [20261229091828](https://github.com/prasong-me/iris-core-runtime/blob/main/supabase/migrations/20261229091828_iris_owner_verified_ledger_window.sql) was applied on the real project. Direct readback: 10,236 existing entries verified, a 100-entry requested window returned, head exact, incomplete window correctly identified; no data writes, anon/authenticated execution denied, service_role allowed. [Main 6492516](https://github.com/prasong-me/iris-core-runtime/commit/64925163c1aae3c49192773a8b61f4d1c6fb7326), Gateway v6 ACTIVE and matching source, Vercel production READY. Runtime regression and Intelligence/Runtime CI passed. No new provider compute call or new raw result is claimed. The optional historical keyset extension is a research finding, not a deployed feature.

Sources: [PostgreSQL function volatility](https://www.postgresql.org/docs/current/xfunc-volatility.html), [explicit locking](https://www.postgresql.org/docs/current/explicit-locking.html), [transaction isolation](https://www.postgresql.org/docs/current/transaction-iso.html).

## 2. Separate mechanisms exchange evidence, not accounts

A workflow receipt contains the exact work identity, scope, sequence and entry digest. A downstream consumer must authenticate to its own target and resolve the indicated receipt through its own permitted read route. An OIDC assertion issued for one audience is not a generic credential for another service. Preserve GitHub Actions as the execution/attestation identity, the Storage Owner as state authority, the Worker as compute, and a Client/MCP adapter as presentation/transport. GitHub documents that `job_workflow_ref` identifies the reusable workflow when present; enforcement depends on the target trust policy and supported claims. An issuer hint in a receipt is not an independently validated assertion. MCP's security guidance explicitly cautions against accepting and forwarding tokens intended for other recipients.

This reinforces the existing Actions receipt artifact and private result-owner route. A receiving AI uses the result as input, not the original platform's session or credentials. No new token broker or universal identity was introduced; no OIDC authorization was widened.

Sources: [GitHub OIDC reusable workflows](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-with-reusable-workflows), [OIDC reference](https://docs.github.com/en/actions/reference/openid-connect-reference), [MCP Security Best Practices](https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices).

## 3. Native feature discovery and fallback

The W3C WebAuthn Level 3 recommendation describes `getClientCapabilities()` and `isConditionalMediationAvailable()`, which can identify supported conditional authentication on a relying-party client without treating capability detection as authentication. Apple Associated Domains binds an app's entitlement to the originating website's served association file for specific services including shared web credentials. A platform adapter can discover native capabilities and choose its genuinely available UI; if a capability is not available, preserve the platform's supported standard authentication and text presentation. Credential association is not permission to export a password, seed, token, session or assertion, nor is it evidence of a working native app. This does not change existing authentication, enroll passkeys, or claim an installation. The research proposal is documentation-backed but not deployed.

Sources: [W3C WebAuthn Level 3](https://www.w3.org/TR/webauthn-3/), [Apple Supporting Associated Domains](https://developer.apple.com/documentation/xcode/supporting-associated-domains).

## Continuation

The existing database-owner window is now operational. Keep implementation separate from research examples. Next work should start at a concrete observed gap: the current client capability and owner-read boundary, rather than repeating completed verification or combining platforms. The authoritative navigation is [IRIS-SYSTEM-NAVIGATION.md](IRIS-SYSTEM-NAVIGATION.md).