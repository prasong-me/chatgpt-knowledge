# 2026-12-29 — Strict gzip decode, append-only policy reevaluation and existing owner ledger (R20)

## Actual research deliverables

- [Strict native gzip decoder C](fixtures/gzip_strict.c), built with system zlib on Linux. Single gzip member, 1 MiB research output ceiling, validates trailer/EOF, emits no partial output on invalid input.
- [Policy reevaluation module](fixtures/policy_reeval.mjs) and [executable test](fixtures/test_policy_reeval.mjs)
- [Prior binding](fixtures/prior-binding-r20.json) and [new revoked policy snapshot](fixtures/key-trust-policy-r20-revoked.json)
- [Two actual observations](fixtures/policy-reeval-r20.json)

Gemini supplied a draft Swift zlib wrapper (not compiled) and policy re-evaluation concept. We implemented the zlib native C component and a receipt-based Node module using the **existing R19** key-trust lookup. No new production table, no runtime swap, no owner state modification.

Run in fixtures:

```sh
cc -std=c11 -O2 -Wall -Wextra gzip_strict.c -lz -o gzip_strict
node test_policy_reeval.mjs 2a7f1ae1a1982fb703c6fca35a4472d8a139736259d2e457c3c7d4aa5dcc019e
```

Actual C execution on R17 wire bytes:
```text
actual_gzip 0 80
trailing 1 0
truncated 1 0
crc_mutation 1 0
decoded_limit 1 0
```
Columns: case/exit code/output bytes. For the valid case the exact 80 bytes equal R16. The invalid cases emitted zero bytes. C is tested on Linux, **not** Apple or Swift. Swift can use a C shim or zlib system module on Apple but no Apple build has been demonstrated. Concatenated gzip members are deliberately out of this single-member lab profile, not claimed to be illegal gzip.

## Policy re-evaluation (Node executed)

The prior R19 receipt lacking explicit signer fingerprint is externally pinned in a new **lab-only** binding (SHA-256 above); material comes from the known R17 public fixture whose signature was independently verified. It is not an owner trust anchor. Compared with Gemini's draft, no caller-supplied string can elevate a lab policy to owner authority; key material comes from the pinned prior binding, not from a new claimed key ID. A tampered prior receipt fails. Neither gzip decode nor signature verification was rerun during policy-only re-evaluation; previous cryptographic result is explicitly attributed to the prior observation.

Both observations have the same artifact SHA256 `0961a877d1e33b1c968d414eab06400d07b33687ce67adc8c00d60a6de21e908`.

| Fixture attempt | Policy version | Outcome |
|---|---:|---|
| lab-attempt-1 | 1 | LAB_POLICY_MATCH |
| lab-attempt-2 | 2 | SIGNATURE_VALID_POLICY_REJECTED (revoked) |

Policy hashes differ (v1 `9909a566d444cfee81014ef447a58b1cf93c4498e385336911387e834d5269dc`; v2 `9ce9ee37170e8b813dc49a7fd79417733bbc76a43178577fed4729f54e43b14b`). Same-input retry returned same observation ID; altered prior bytes rejected. Both owner_authority and http_signature_valid remain null. Full hash IDs are lab-local, not a new production canonicalization contract. Policy bytes and evaluation time are fixture values, not actual authoritative decisions.

## Existing source boundary (read-only observation)

- [20261217103700_iris_autonomous_worker.sql](https://github.com/prasong-me/iris-core-runtime/blob/main/supabase/migrations/20261217103700_iris_autonomous_worker.sql) blob `472051724ad6cc48139cc583a99de8c4919e9e31`: `public.iris_append_evidence(p_scope_id,p_event_type,p_payload)` is SECURITY DEFINER; EXECUTE explicitly revoked from public/anon/authenticated and granted to service_role. Existing SQL takes an evidence_id and returns a duplicate indication on repeated IDs; this is not proof of same payload or caller permission.
- [evidence.py](https://github.com/prasong-me/iris-core-runtime/blob/main/iris_core_runtime/evidence.py) blob `8c40fe4640dc592e136b276931f7f7f42910a343`: EvidenceLedger.append raises DuplicateEvidenceError under exclusive lock, persists append-only chain and fsync.
- [storage.py](https://github.com/prasong-me/iris-core-runtime/blob/main/iris_core_runtime/storage.py) blob `c890beb622454aa1a0bc22a142eef0dafc18639e`: PostgresEvidenceLedger.append also raises duplicate error; get_ledger routes configured mode. Local/Postgres/HTTP paths must be mapped by actual contract, not assumed identical.
- [CK durability migration](https://github.com/prasong-me/iris-core-runtime/blob/main/supabase/migrations/20261227120000_ck_checkpoint_durability.sql) blob `3d315a8f3101363c2c9f63cb61bf2b33220fb1b5`: separate CK checkpoint functions, not a receipt table.

Existing owner-authorized caller may evaluate whether an observation can be appended to the existing evidence ledger; the lab observation itself grants no such authority. Keep lab results in GitBook only. For a future caller adapter distinguish exact same ID + same event/payload from ID collision, reading the existing record under the existing scope contract. Do not call owner RPC or finish autonomous job for lab results. No production invocation occurred.

## Relevant references

[W3C PROV-DM](https://www.w3.org/TR/prov-dm/), [OPA bundles](https://www.openpolicyagent.org/docs/management-bundles), [zlib manual](https://zlib.net/manual.html), [RFC 1952](https://www.rfc-editor.org/rfc/rfc1952.html), [RFC 9162](https://www.rfc-editor.org/rfc/rfc9162.html).

Next: independent caller-facing duplicate recovery with full content match, gateway/service-role contract, and Apple native bridge from genuinely decoded output. Use actual source, no production change.
