# R46 — Reuse the existing remote autonomous job result owner

## Existing source path (not a proposed new storage backend)

The public source contains two distinct durable structures that must not be interchanged:
- The [runtime Gateway](https://github.com/prasong-me/iris-core-runtime/blob/main/supabase/functions/iris-runtime-gateway/index.ts) and [HTTP storage client](https://github.com/prasong-me/iris-core-runtime/blob/main/iris_core_runtime/supabase_http.py) expose scoped ledger and summary operations. The [CK store](https://github.com/prasong-me/iris-core-runtime/blob/main/continuity_kernel/storage.py) uses the same transport but a separate checkpoint owner and receipt.
- The existing [autonomous worker](https://github.com/prasong-me/iris-core-runtime/blob/main/supabase/functions/iris-autonomous-worker/index.ts) claims jobs by the existing RPC, computes supported registered operations, then calls the existing finish RPC with the result before sending its HTTP response.
- The source [finish RPC correction](https://github.com/prasong-me/iris-core-runtime/blob/main/supabase/migrations/20261217104200_iris_worker_finish_rpc_compatibility.sql) stores result JSON in the original job row under its current worker lease. This is a result-bearing job owner, not a general immutable evidence store. The source [lease recovery](https://github.com/prasong-me/iris-core-runtime/blob/main/supabase/migrations/20261217104100_iris_worker_lease_recovery.sql) returns unfinished leases to an eligible recovery state.

Data flow for the existing supported operations:

```
Existing scoped job identity → claim (owner lease) → registered operation
    → finish (result saved in the same owner row) → response/delivery
                                               ↘ private result reuse
```

This is different from the direct Agent Runner route discussed in R45. The current autonomous worker source dispatches only its defined news and ledger operations; it does not imply the direct Agent run is one of those jobs. The legacy [Python worker](https://github.com/prasong-me/iris-core-runtime/blob/main/iris_core_runtime/autonomous.py) returns a result to its caller but its direct finish update does not persist the result JSON. These two implementations are parallel, not interchangeable. The existing remote result path can serve its real supported jobs without changing the local R45 file owner or the CK checkpoint owner.

## Read-only continuation

[Private consumer helper](fixtures/read_remote_job_result_r46.py) prepares a parameterized lookup in the existing owner using an already-authorized database connection, exact scope and existing unique job key. It returns a stored result only for a recorded completed job with a nonempty JSON object. It starts no worker, performs no claim, update, retry or new verification. The source can be used with the current worker's private owner connection; it isn't a public endpoint, and the result object is not intended for public output. The separate presentation projection exposes status/availability only. It doesn't claim the mutable result row is an immutable cryptographic receipt.

A live **read-only owner metadata and bounded result-presence observation** was performed privately through the authorized existing database connector; the observation is retained privately, not reproduced in this public GitBook. No job data, exact subject references, scope identifiers, private catalog inventory, result digests, credentials or original payload were made public. The reusable Python helper compiled locally. No actual new job, model run, database write, schema changes, or independent verification were performed.

## Keep the storage boundary

The [Supabase official bucket documentation](https://supabase.com/docs/guides/storage/buckets/fundamentals) distinguishes metadata/API, actual private bucket configuration and access policy. It does not turn a database job result into an object bucket. The existence and availability of an object-storage path for a particular project never follows from generic platform capability alone.

For IRIS, reuse the already connected job owner where the result belongs to a genuine job of that owner. Keep direct Agent output retention, CK receipt ownership and job result ownership separate. Any future bridge from Agent output to that worker must consume or create a real job through an authorized existing lifecycle, not write to an unrelated old row or re-label a checkpoint. No new owner, synthetic job identity, public transfer or deployment is proposed here. This chapter extends the common research book while preserving private evidence outside its public distribution.

The third-party build attestation example from R45 remains only an example of provenance. This round does not reuse it as independent verification of any stored job result, and does not claim a newly authenticated verifier.
