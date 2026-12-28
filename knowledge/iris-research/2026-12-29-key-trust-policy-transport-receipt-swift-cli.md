# 2026-12-29 — Key-role trust policy and representation-aware receipt (R19)

## Working artifact, not just a report
From Gemini round 19 and the existing R16–R18 source, a caller can now obtain a structured receipt instead of only PASS/FAIL.

- [Public fixture policy](fixtures/key-trust-policy-r19.json)
- [Key policy lookup](fixtures/key_trust_policy.mjs)
- [Receipt producer](fixtures/transport_receipt.mjs)
- [Executable new cases](fixtures/test_transport_receipt.mjs)
- [Actual emitted JSON receipt](fixtures/transport-receipt-r19.json)

Run `node test_transport_receipt.mjs` within fixtures. No network, key generation, credentials or production writes. R16, R17 and R18 source are preserved.

## What changed relative to Gemini proposal
Gemini reported a successful prototype separating declared wire digest, decoded artifact and DSSE signature, with no-authority output and malformed SPKI/stale digest negatives. Its proposed lookup matched key ID and role without binding the actual public key bytes; date comparisons could accept malformed dates. A matching text ID is not proof the key is authorized. The adapted code binds the exact public SPKI to key ID, role, algorithm and scope within a **synthetic** policy; rejects malformed intervals and uses half-open validity windows. It records SHA-256 of the policy bytes actually used; distinguishes valid-without-authority from a lab policy match. Lab match is never owner authority. It never claims an HTTP message signature was verified: this module verifies digests and DSSE only; the R18 synthetic HTTP signature example is separate. It has an explicit output size ceiling for the lab gzip decoder, not a production streaming limit.

## New execution
The following actual Node run against R16/R17 passed 10 new cases (no duplicate benchmark/whole-system testing):
```json
{
  "no_policy": {
    "outcome": "VERIFIED_NO_AUTHORITY",
    "reason": "no_policy_supplied"
  },
  "lab_match": {
    "outcome": "VERIFIED_LAB_POLICY_MATCH",
    "reason": "lab_policy_match"
  },
  "wrong_role": {
    "outcome": "SIGNATURE_VALID_UNTRUSTED",
    "reason": "key_role_scope_not_found"
  },
  "revoked": {
    "outcome": "SIGNATURE_VALID_UNTRUSTED",
    "reason": "revoked"
  },
  "key_substitution": {
    "outcome": "SIGNATURE_VALID_UNTRUSTED",
    "reason": "key_material_or_algorithm_mismatch"
  },
  "invalid_interval": {
    "outcome": "SIGNATURE_VALID_UNTRUSTED",
    "reason": "invalid_policy_interval"
  },
  "bad_prefix": {
    "outcome": "REJECTED",
    "reason": "invalid_ed25519_spki_prefix"
  },
  "bad_length": {
    "outcome": "REJECTED",
    "reason": "invalid_spki_length"
  },
  "stale_digest": {
    "outcome": "REJECTED",
    "reason": "repr_digest_mismatch"
  },
  "identity": {
    "outcome": "VERIFIED_NO_AUTHORITY",
    "reason": "no_policy_supplied"
  }
}
```
Exact lab policy SHA256: `9909a566d444cfee81014ef447a58b1cf93c4498e385336911387e834d5269dc`. The sample receipt has coded bytes 81, decoded bytes 80, PAE bytes 122; source wire digest and decoded artifact digest differ, whereas decoded artifact hash of identity and gzip is equal. Signature valid is true, HTTP message signature valid is null, owner authority is null, snapshot task key is null. This observation is a research artifact, not a real owner receipt.

## Data flow
```text
R16/R17 bytes -> representation decoder -> exact raw artifact / PAE
                    -> DSSE validity + optional LAB policy lookup
                    -> structured receipt -> caller/owner boundary (not connected here)
```
The policy hash identifies a specific policy snapshot but does not make an untrusted policy authoritative or authenticated. Separate producer trust from transport proxy trust. A future owner-stamped observation needs owner identity, scope, current policy revision, time source and evidence linkage.

Swift native CLI was proposed but not executed. Its draft substitutes R16 raw bytes for actually decoded gzip, which cannot prove wire-to-artifact correspondence. Keep [R18 Swift SPKI adapter](fixtures/VerifyCorpus.swift) as candidate, and implement real validated gzip inflate before publishing native CLI as working. Proposed SQL INSERT into owner_transport_receipts is **not evidence this table exists**. Do not create it automatically or use an identity-only dedup key suppressing a new policy evaluation. Preserve existing owner storage and append observation history. No production changes; project-workflow-manual read-only runner remains distinct from iris-core-runtime.

## Reference
- [RFC 9421](https://www.rfc-editor.org/rfc/rfc9421.html), [RFC 9530](https://www.rfc-editor.org/rfc/rfc9530.html), [RFC 8410](https://www.rfc-editor.org/rfc/rfc8410.html)
- [DSSE protocol](https://github.com/secure-systems-lab/dsse/blob/master/protocol.md), [TUF specification](https://theupdateframework.github.io/specification/latest/)
- [R18 runnable source](2026-12-29-rfc9530-coded-repr-swift-spki-verifiers.md)

Next: genuine native decode plus independent policy-snapshot reevaluation and durable owner receipt handoff semantics. Preserve separate observations when policy or attempt changes; raw artifact identity alone must not collapse these.
