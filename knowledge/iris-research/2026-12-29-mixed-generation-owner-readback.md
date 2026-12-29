# R48 — Read historical job results across two evidence generations

The R47 candidate intentionally refuses an existing evidence ID whose payload is not an exact match. The original [Edge worker](https://github.com/prasong-me/iris-core-runtime/blob/main/supabase/functions/iris-autonomous-worker/index.ts) uses the same attempt-specific evidence ID convention, but writes a different projection: news success records only the collected-count/feed summary; ledger verification records the returned result as its summary; recovery can record a recovery result. The R47 candidate instead records a canonical result digest and owner label. Neither generation may overwrite the other, and a representation change does not invalidate a retained job result.

## Existing relationship, without moving the owner

The old Edge producer and the new candidate are distinct write paths. Reuse the current job result through R46, after identifying the exact scope, job key and attempt. Read the existing evidence row at that same ID and apply the source-shaped comparison inside PostgreSQL. For a succeeded historical job the source layout and corresponding retained result projection must match; a legacy summary is not proof that both writes were atomic. For a new receipt, retain exact full-payload and canonical digest comparison. Even a matching new-shaped receipt does not independently establish which transaction actually produced it.

[Read-only query and private connection adapter](fixtures/read_job_history_r48.py) uses only the original job and ledger tables and the existing database canonicalization. It returns bounded status, not the result, identifier, source payload, credentials or digest.

- Legacy completed match: consume existing result using the R46 private reader; no rerun or promotion.
- New receipt match: existing completed record and matching exact digest projection, not an independent attestation.
- Earlier attempt: historical observation only; it does not establish the current attempt's state. A previously recorded recovery event is not the same as a successful result.
- Event without a corresponding current completion: no automatic finish, overwrite or recomputation. Distinguish legacy recovery from a successful summary, then recover actual content and authority from the original owner before any continuation.
- A mismatched or absent event is not proof the computation never occurred.

The existing Edge writer remains unchanged and the R47 atomic-write candidate still refuses different payloads at the same ID. This separate read classifier makes the old and new structures coexist without weakening the new exact-match rule. The current user-facing Agent run is still distinct from these registered autonomous jobs.

## Actual work and scope

The source-shaped completion comparison and a bounded current/prior-attempt classification query were executed as actual read-only SQL through the authorized existing remote owner. No new jobs, raw results, operations or independent verification were invoked. The actual observations and any project-specific metadata remain private; the public chapter and module contain only the reusable logic from the public source. The Python wrapper and final status projection compiled locally; no new live query using a private Python DB connection, no actual writer transaction, and no deployment.

The legacy result's owner, the evidence's representation generation, and the method used to deliver it are separate attributes. The user can preserve and reuse completed data from the original owner without moving it into a new database or recreating it in another model. This is the compatibility boundary to carry forward when adapting the existing Python worker.
