# R50 — One source-pinned overlay for the existing IRIS branches of work

This is the exact composition of earlier candidates R38, R45, and R49, not a new controller or storage owner. The original current main source matched all nine prior source SHA-256 pins; the five addition paths did not exist. The three component patches modify disjoint paths. The result has eight modified and five added files, plus the unchanged Pages workflow anchor.

- [One combined patch](fixtures/iris-combined-overlay-r50.patch), SHA-256 `1a70fff1e7ab87e3a336a41af91c181b1cb2e2dc8bd62886bb33e47ffd06e467`.
- [Source and candidate pins](fixtures/combined-overlay-pins-r50.json), [offline composition script](fixtures/apply_combined_overlay_r50.py), [actual execution result](fixtures/combined-overlay-run-r50.json).

Actual execution used a fresh isolated copy of the nine exact original public files. The three prior patches applied with zero fuzz/offset. The single combined patch applied separately and all fourteen output files matched the previously recorded candidate bytes (including unchanged Pages workflow); the nine changed or new Python files compiled. Original source stayed unchanged. No previous individual fixture tests were replayed. No production changes, Actions dispatch, CI, deployment, model invocation or database write.

## Source-to-function map

| Existing path / candidate | Responsibility and data flow | Evidence status |
|---|---|---|
| `supabase/functions/iris-runtime-gateway/index.ts` + `iris_core_runtime/supabase_http.py` (R38) | Scoped owner → exact GET evidence projection → original caller reconciliation. Readback does not trigger compute or grant write permission. | Source-fit candidate, original owner chain preserved. |
| `continuity_kernel/runtime/actions_adapter.py` + `.github/workflows/autonomous-worker.yml` (R38) | Existing selected-path Actions job → result metadata and a separate subsequent owner observation. | Selected-path and output contracts implemented in candidate. No live Actions dispatch or independently authorized verification by this round. |
| `web/index.html` + `web/lab/continuation-r36.html` (R38) | Existing Pages nav → opt-in file-based continuation and local output. | Exact browser candidate bytes; existing Pages deployment workflow unchanged. No deployed device/browser proof. |
| `iris_core_runtime/openai_runtime.py` + `local_agent_output.py` (R45) | Direct Agent final output → existing scoped local file owner → completion ledger with reference/hash → private retrieval before any re-execution. | Earlier local real filesystem mechanism proved with synthetic payload; remote storage not bound to this direct Agent path. |
| `iris_core_runtime/autonomous.py` + `news.py` + R46/R47/R48 helpers (R49) | Existing scoped queue claim → prior attempt history → existing job operation → original result owner transaction and historical readback. | Prior authorized read-only owner observation distinct from candidate; original remote Edge route stays unchanged. Patched Python path has only synthetic control-flow and source/compile proof, not live DB transaction proof. |

All three paths coexist under their actual existing responsibilities. The remote autonomous owner retains only source-registered job types; a direct Agent output is not automatically an autonomous job. Unknown commit outcomes are separate from compute failure. An independent verifier is still a separate authority, not supplied by this overlay. A local filesystem and a remote owner are not equivalent. R43/R44 are optional separate helpers; neither is silently activated here.

## Offline usage

On an existing source checkout that matches the manifest, keep the four R50 artifacts and the three already published component patches together in fixtures. Run:
```sh
python apply_combined_overlay_r50.py /path/to/original /path/to/fixtures /path/to/new-output
```
The script refuses source drift or conflicts with addition paths and produces separate sequential and combined overlay directories, not complete deployed repositories. It compares all known bytes. The standalone patch may also be applied to a separate source copy after matching the manifest.

The remaining source question is the actual remote durable owner path for direct Agent output, not a new generic job type or a rerun of finished research. Keep owner, compute, delivery and verification separate. This page describes public implementation mechanisms only, not private operational records.
