# R21 — Exact duplicate receipt, scoped gateway and native gzip adapter

Continues [R20](2026-12-29-native-gzip-policy-reevaluation-owner-ledger.md) and [R15 integration map](2026-12-29-chunk-sweep-strict-fsm-integration-map.md). Gemini completed all three lanes; ChatGPT converted its caller adapter into runnable source against the real local ledger and the real HTTP ledger class with a synthetic transport. Production remains unchanged.

## 1. Receipt instead of repeating work

`ledger.append(event_type,payload)` has distinct outcomes. Existing local and Postgres classes raise `DuplicateEvidenceError`; the HTTP class also translates a raw SQL duplicate flag to that exception. A raw RPC caller receives a duplicate boolean and ID. None of these is itself evidence of matching content. Caller reconciliation reads the same scope with the existing verified `read_snapshot(limit)`, returning the existing entry hash only on matching event type and exact canonical payload bytes. A mismatch is a conflict; an old ID outside the capped window remains unresolved. On normal append, check the returned event, payload and entry hash rather than accepting an empty response. The trusted factory supplies the actual scope binding (local workspace scope versus intrinsic PG/HTTP scope); this is not a caller authentication mechanism. Python JSON byte comparison is intentionally conservative for cross-runtime numeric representation differences.

Artifacts:
- [ledger_append_adapter.py](fixtures/ledger_append_adapter.py)
- [test_ledger_append_adapter.py](fixtures/test_ledger_append_adapter.py)
- [actual 11-case receipt record](fixtures/ledger-append-r21.json)

Executed on Linux Python using exact source from main `iris_core_runtime/evidence.py`, `errors.py`, `security.py`, `supabase_http.py`. Run with `PYTHONPATH=/path/to/iris-core-runtime python test_ledger_append_adapter.py` from the fixtures directory. Local file owner truly appended with flock and fsync, then recovered identical entry hash, classified changed payload/event, denied wrong bound scope before calling, and identified the old duplicate after 100 filler entries without creating another. Actual HTTP ledger class used a synthetic request transport backed by the existing local ledger; raw RPC flag simulated. 11 cases pass; live SQL/HTTP and concurrent owner not exercised. No new owner storage, runner, or workflow.

## 2. Gateway role/route mapping from actual main source

The source at [gateway](https://github.com/prasong-me/iris-core-runtime/blob/main/supabase/functions/iris-runtime-gateway/index.ts) blob c04462f600c32b3b90755f71729c6ec4f797f182 implements distinct authentication branches. Two simultaneous credentials are rejected. Actions OIDC verifies issuer/audience/claims and enforces the configured Actions scope. It permits GET ledger and GET/POST CK checkpoints under that scope, not POST ledger. CK checkpoint write additionally checks run ID, target/tool identity and exact prior matching checkpoint. Gemini's shorthand “GET ledger only” was incomplete: the separate CK routes exist and are essential to the existing repeatable execution design.

Legacy shared runtime token validation invokes [existing auth SQL](https://github.com/prasong-me/iris-core-runtime/blob/main/supabase/migrations/20261217110000_iris_runtime_gateway_auth.sql) blob 7914f72a1f98cae49f89a13bc6733e9826298c82. The route syntax check is not identity-to-scope binding. Existing [append SQL](https://github.com/prasong-me/iris-core-runtime/blob/main/supabase/migrations/20261217103700_iris_autonomous_worker.sql) blob 472051724ad6cc48139cc583a99de8c4919e9e31 uses scoped advisory lock and duplicate flag; execution restricted to service_role. No claim that the deployed version or a particular caller is authorized. DB role != gateway caller != artifact signer. [Supabase API keys](https://supabase.com/docs/guides/getting-started/api-keys), [RLS](https://supabase.com/docs/guides/database/postgres/row-level-security), [PostgreSQL CREATE FUNCTION](https://www.postgresql.org/docs/current/sql-createfunction.html) distinguish elevated server privilege and SECURITY DEFINER execution.

## 3. Native path

[VerifyR17WithCShim.swift](fixtures/VerifyR17WithCShim.swift) invokes R20 [gzip_strict.c](fixtures/gzip_strict.c) as a macOS CLI, validates actual 81 coded bytes, derives decoded content/PAE from stdout (not R16 payload substitution), verifies fixture Ed25519 and emits a lab receipt. Apple SDK compile/run is **UNEXECUTED**. On iOS, reuse C inflate core as callable library rather than spawning a process; source design for next round. No new runner. Build recipe in Swift source.

Data relationship: coded transport -> existing verifier -> receipt -> policy observation if applicable -> caller adapter -> existing scope-bound owner -> owner response reused by next task. CK remains separate from evidence ledger. Neither lab receipt nor duplicate lookup creates owner authority. New research: exact historical lookup under existing owner verification, scoped credential binding without replacing the legacy runtime path, direct C library bridge for iOS/native. 
