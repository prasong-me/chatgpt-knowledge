# R55 — One integrated existing IRIS implementation candidate

This delivers one source-to-final patch against the original current public main, rather than requiring the recipient to assemble separate or overlapping edits.

- [Unified 1,488-line patch](fixtures/iris-integrated-r55.patch), SHA-256 `1ce601405c261e35d2c0f17e57d2bdfe588e8c2f1663694801bd4ded77ef4095`.
- [Exact original and stage/output pins](fixtures/integration-pins-r55.json), [offline reproducibility script](fixtures/apply_integrated_r55.py), [observed composition output](fixtures/integrated-run-r55.json).
- **12 modified, 7 added, 1 unchanged control anchor.** No source deletions.

Verified all 13 original public files against the previously recorded exact SHA-256 pins. All seven addition paths were absent from current main. Applied R50, R52, R53 and R54 in that order to a separate copy with zero fuzz/offset. Overlapping paths (controller, local output module) were applied in their actual dependency order, not concatenated blindly. Each stage was compared byte-for-byte with the already-produced prior candidate outputs, including files that were not modified in that stage. Generated the unified source-to-final diff and applied it separately on a fresh exact original copy. All 20 resulting files matched the independently recorded candidate bytes. The 15 changed/added Python files compiled. The original copies and existing Pages deployment workflow are unchanged. This is a physical packaging result, not another run of earlier fixture tests.

## Handoff map

| Existing connection | Exact source capability included | Evidence level |
|---|---|---|
| Existing gateway + HTTP ledger client | R29/R30 scoped Actions exact projection, GET-only historical readback; no new ledger write grant | Source-fit candidate; historical route remains specific to Actions identity |
| Existing CK Actions adapter + workflow | Selected-path transport and output metadata, separate owner observation via R35/R37 | Earlier bounded lab proof; no dispatch/live OIDC or independent authority bound |
| Existing Pages console + opt-in HTML | R36/R37 deterministic file continuation | Earlier browser handler mechanism fixture, not deployed device/browser proof; existing Pages workflow unmodified |
| Existing autonomous Python worker + original PostgreSQL owner RPCs | Scope claim, mixed-generation history, atomic completion result transaction, unknown outcome readback | R46/R48 earlier authorized owner readback; R49 integrated candidate control-flow with synthetic DB driver, not live transaction or deployment; original Edge remains separate |
| Existing Controller + routes + private file owner | R52 exact adapter output retention on local owner, historical request-based private retrieval; R54 accepted response/output failure recovers instead of resubmitting same tick; unknown effect explicit | Earlier real local file/process-exit lab plus synthetic HTTPS; existing retry behavior for unknown acknowledgment remains, target-specific idempotency not proven |
| Existing Agent adapter + lifecycle + same scoped file owner | R45/R53 exact output, early attempt association, event evidence IDs, distinct attempt history and private recovery | Earlier real local owner/shell and synthetic SDK-runner proof, not actual provider or remote object storage |
| Existing low-level security helper | R52 shared create-only exact bytes and directory/file fsync; separate Agent and dispatch identities and artifact folders | Prior local tests; not a new storage owner |

R51 remains a separate research reference, not falsely activated as a remote private object owner. R43/R44 optional presentation/provider-reference helpers stay separate. General remote direct Agent/dispatch raw output bindings, actual target effect semantics, independent verification and end-to-end deployment proof are not supplied by this patch. R54 specifically resolves observed positive acknowledgment with unavailable response output; do not infer all unknown operations are safe to retry.

## Use in an existing source workspace

For preparation in a separate source-pinned copy, use the unified patch once after matching the source hashes in the manifest and confirming the addition paths do not already exist:
```sh
patch -p1 --fuzz=0 --dry-run < /path/to/iris-integrated-r55.patch
patch -p1 --fuzz=0 < /path/to/iris-integrated-r55.patch
```
This instruction is for an isolated working copy of the existing source, not a command to deploy. The complete original repository retains all other files. The offline reproducibility script can also compare the individual ordered patches against the unified patch; keep the R50, R52, R53 and R54 published patch files with the four R55 artifacts:
```sh
python apply_integrated_r55.py /path/to/original /path/to/fixtures /path/to/new-output
```

Source manifest SHA `149030d15bb989a175e15e64d76d1441758770cf3ddab8ee659ce03752ea898c`; script SHA `be608304f715303774f0fbdc8a1da1d1f4af1abd18e8a0a74013434dc5514cad`; execution JSON SHA `1535a59495857b7bf667380babd14aa97a9ccf263d2acdb1e3db50c66665ebc9`. No production files changed, CI run, provider calls, workflow dispatch, deployment, or private data transfer. Candidate code is now assembled for one existing runtime handoff without a new system.
