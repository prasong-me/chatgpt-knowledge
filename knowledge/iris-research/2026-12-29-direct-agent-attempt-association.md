# R53 — Existing direct Agent: durable attempt identity and lifecycle evidence linkage

This is an independent Agent-path overlay built on R50 and R52's shared local-file primitive. It does not make the autonomous worker or dispatch request ID into an Agent run, activate the R51 private-object proposal, or introduce another storage owner.

## Source-level connection fixed

[Original Agent adapter](https://github.com/prasong-me/iris-core-runtime/blob/main/iris_core_runtime/openai_runtime.py) creates a trace early but allocates the completion run ID after Runner returns. Its [original lifecycle recorder](https://github.com/prasong-me/iris-core-runtime/blob/main/continuity_kernel/agent_events.py) uses the original request as its shell session and generates event IDs, but sends no top-level evidence_id in its agent_runtime_event payload. The [existing local evidence ledger](https://github.com/prasong-me/iris-core-runtime/blob/main/iris_core_runtime/evidence.py), [direct PostgreSQL storage implementation](https://github.com/prasong-me/iris-core-runtime/blob/main/iris_core_runtime/storage.py), and [HTTP evidence client](https://github.com/prasong-me/iris-core-runtime/blob/main/iris_core_runtime/supabase_http.py) each require that field before appending. Original exception handling records a warning; it is a deterministic source incompatibility, not a measurement of historical loss. R51's output object key is derived from the exact final run ID, so prior code does not establish a persistent request-to-run link before an output is written.

## Source-fit candidate

[Four-file overlay](fixtures/agent-attempt-r53.patch):
- `openai_runtime.py`: allocates the actual final run ID once, alongside the actual trace ID. Just before calling Runner, appends `openai_agent_run_registered` to the existing scoped ledger, with separate record ID and exact original request, run, trace and model identity. Registration is intent, never proof that the provider was called; an error writing it is not mislabeled as an operation failure. Original completion ID, result/file logic, configured tools, shell/dispatch effect IDs, and endpoint are otherwise retained.
- `continuity_kernel/agent_events.py`: uses the run identity for the observer's default shell event ID while preserving the original session identity; distinct ordinal-derived evidence identity (hash of scope, session, recorder and ordinal), supplies the missing evidence_id and known run association. Serializes each recorder's event assignment under its own lock; each separately created observer without an explicit Agent run gets an observer identity, not an invented Agent run. Original shell output and warnings remain distinct. No change to the original shell script.
- `agent_attempt.py`: resolves the genuine request-to-attempt link through the verified existing owner. Different explicit attempts of the same request are distinct; multiple matches require exact run identity. Registration without completion is unresolved, not authorization for new computation. Legacy completion remains historical, not claimed as previously registered. Truncated remote history cannot establish unique request association or missing evidence; an observed completion without its start in that window remains partial association.
- `local_agent_output.py`: read complete verified original local owner under the existing lock rather than the ordinary 100-record presentation window. The private recovery helper uses the already-recorded association then calls the earlier exact file recovery. No exposed raw read route or new capability granted to the runtime token.

## Actual local execution

Patch applied separately with zero fuzz/offset, candidate bytes matched, Python compile passed. Source base SHA-256: original agent_events.py `097708dee668523b17cbc3252880c620404d7b6d2162b189d2041835d5463986`, R50 openai_runtime.py `f232b9fff0883116c60b42b893dd939b8c9389a715d5b2f40a04c3c33b4327a6`, R52 local_agent_output.py `67add7e8eef51a01e90680825f2521204f64298497a91062ce3c620387a640e8`. Apply after R50 and R52, not directly to unmodified main.

[Exercise](fixtures/exercise_agent_attempt_r53.py) and [observed result](fixtures/agent-attempt-run-r53.json) used the actual fitted Agent adapter, actual original local ledger and shell emitter, with synthetic Agent SDK Runner and tool catalog. It did not call the provider. Seven distinct cases passed:
1. Real process exits after output retained and before completion append; a new process knowing only original request finds its actual registered run, remains unresolved and does not rerun.
2. Real process exits after completion append but before response; a new process retrieves exact retained text by original request.
3. Same verified local owner retrieves the registered result after 101 later entries, without calling the model.
4. Injected explicit registration write failure prevents entry into synthetic Runner.
5. Two separate explicitly invoked attempts of one request have distinct run IDs; concurrent hook callbacks yield twelve unique ledger and shell event identities, keep original session, and never choose one attempt implicitly. Completion payload counts the five prior observations, response counts the sixth completion observation. No private provider credentials or data.
6. Actual source HTTP ledger class accepts the repaired event envelope through a synthetic transport spy (not a real remote append).
7. Legacy completion versus incomplete remote window: no invented association or claim about absent history.

Patch SHA `d1ba95636018f598493e8421f9a2ff6fdaf4820ad8f9ebefacd0df878d920d9e`; exercise SHA `0915b7250d34b74f6433d65aec5437f603a1af53e50860908c5e8530f84f0a48`; observed JSON SHA `1982cee6f596ef2e9d88b4105204e723e74eb7a665f9b1ce8d58a22d319e01e1`.

**Limit:** actual local filesystem recoverability is distinct from remote object storage. R51 remains optional reference code pending real private owner binding and authorization, with no claim of pre-download byte bound. The pre-completion orphan is associated but not automatically promoted or recomputed; actual resume of computation itself is not established. Existing original shell/dispatch effect IDs remain based on request/call ordinal to preserve their policy, not silently grant new effects per Agent attempt. No live provider, production, deployment, full CI or repeated prior fixtures.
