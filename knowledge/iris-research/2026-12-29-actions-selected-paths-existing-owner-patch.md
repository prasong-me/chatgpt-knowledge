# R35 (Dot independent continuation) — Carry the selected canonical source through the existing GitHub Actions route

A concrete missing connection observed R32–R34: the existing `resume_reconstruct` MCP ToolSpec accepts `paths`, but the existing GitHub Actions workflow dispatch accepts only `operation` and `receipt`; Actions adapter always passed {} for reconstruction. R33 proved that the actual existing handler consumes the selected path and records an outcome in local CK. This patch connects the existing input to the existing route; no new runner, tool, database, controller or production deployment.

## Minimal candidate patch

Actual current main source:
- [autonomous-worker.yml](https://github.com/prasong-me/iris-core-runtime/blob/main/.github/workflows/autonomous-worker.yml) blob 49988ea9f0a3caadc7cd3cb246cb14214ced0c46, SHA-256 d78534a214cc8b9f59ccd088c2f4f2ab94d68ecb2ffa82bcd36046a3e6c4d86b.
- [actions_adapter.py](https://github.com/prasong-me/iris-core-runtime/blob/main/continuity_kernel/runtime/actions_adapter.py) blob a450eb6a265695e4161e1c6fef2a89e773fd54da, SHA-256 dfa091483388e5e0793c81863f538e3d14a783eb2d4e46dbb75a9a3b91f8b320.

[actions-selected-paths-r35.patch](fixtures/actions-selected-paths-r35.patch) SHA-256 24b483c5d4abfe119084034aeb8b12fc9afeea00bfa2358c8fcf8d1ee7dbcb94. Applies cleanly using patch --dry-run -p1 on exact source; actual patched Python compiled. Patched adapter SHA 6b65a6f28a38c52bf1bdaefaac79365e05c1e799495ed27a73ae6eb13affdbe5, workflow SHA deac38e55ccf3fe57ed7114747998302b26aa740447ef5af763cd8181436c845.

A new optional workflow-dispatch **string** parameter `paths` (JSON array; default []) is transported as an environment variable to the existing action, not interpolated into shell. It is accepted for `resume-reconstruct`, not a new operation; `read-state` retains limit 20 and defaults continue to match existing behavior; `resume` uses the previous receipt and no selected paths. Existing separate verify job still runs repository tests only and does not consume this parameter. Shape and max 8 reflect existing reconstruct and _github_file canonical knowledge Markdown rules. Workflow permissions, runners, concurrency, job outputs, OIDC and existing owner readback unchanged. GitHub dispatch inputs are not a secret channel; supply authorized canonical paths only.

If a prior work receipt already exists, compare ordered selected paths from its stored action sources (not the caller claim) before reusing. On mismatch, fail explicitly rather than reexecute as if the prior work matched. No selected paths or content added to the existing public read_owner summary. The existing owner-readback job uses the exact receipt and expected action digest, which already bind the selected-source result from run-operation.

## Actual exercise of this new path

[exercise_actions_selected_paths_r35.py](fixtures/exercise_actions_selected_paths_r35.py) imports the true fixed scope-independent bridge argument builder and CK local ledger; executes the exact patched operation_arguments, digest and read_owner functions using isolated AST extraction so it does not initialize live OIDC, network or the full host. Reuses actual R32 selected input and R33 saved owner sequence 3; no call to resume or new checkpoint. Semantic YAML comparison confirms only new parameter/env transport changed.

[actions-selected-paths-run-r35.json](fixtures/actions-selected-paths-run-r35.json) SHA-256 2a328cd2a393713f9f74c318e52a97e0ef6bc79f4784f9482ac379c5e3235503. All 15 new transport/receipt cases pass: real selected input into existing bridge, unchanged defaults, invalid/cross-route/oversized path inputs, exact R33 receipt reused with matching selection, same receipt with distinct selected paths rejected, R32 old empty selection still readable, output excludes path, YAML equivalent except added transport, actual owner bytes unchanged. No full Actions run, no live credential, no production authorization. Original sources unchanged.

```text
actual R32 selected path
 → existing workflow-dispatch paths string [candidate patch]
 → existing Actions route parser → build_ck_run_arguments
 → resume_reconstruct (already exercised R33)
 → original CK owner and receipt
 → matching path reuse, distinct selection rejected
 → existing independent readback (receipt + action digest)
```

This candidate completes the previously missing local source-level transport segment. It is not a deployed fix, a new tool or a substitute for the separate original verifier. Next step is independent review of the bounded patch set (R29–R30 and R35), using saved evidence instead of recreating R31–R34. No changes to the user's runtime repository or GitHub workflow were made.
