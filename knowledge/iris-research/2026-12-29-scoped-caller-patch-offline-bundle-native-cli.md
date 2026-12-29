# R30 — Scoped caller patch, reproducible offline bundle, native CLI parity fixture

ผล Gemini เสนอเพิ่ม exact read และ append_or_reconcile. Dot ใช้ผลจริง [R29](2026-12-29-runtime-dispatch-zero-rpc-projection-native-companion.md) แต่แยก read-only reconciliation ออกจาก append โดยเด็ดขาด: Actions identity ปัจจุบันไม่ได้อนุญาต POST ledger; แทรก append ก่อน lookup จะขัดกับหน้าที่ของ existing path. Legacy append/read_snapshot ไม่เปลี่ยน.

## Caller patch ที่ประกบ gateway ได้

[Minimal caller patch](fixtures/supabase-http-exact-r30.patch) SHA256 b3ca68663f571bedf474b93404ceed6a5326d4b7a24e32ebaf9aa264faf19906 ต่อ source จริง [supabase_http.py](https://github.com/prasong-me/iris-core-runtime/blob/main/iris_core_runtime/supabase_http.py) blob af333ad3aa0fc6bbf57d5a7b0dac7311c18d575b. เพิ่ม read_exact_by_id และ reconcile_existing; ใช้ existing SupabaseHttpClient, scope-bound Actions branch, exact scope/id/event/payload, owner verification metadata แยกจาก delivery; no POST at all in these new functions. Same event and strict JSON payload returns existing entry, conflict distinct, absent not permission to recreate; credentials remain verified by existing gateway, local synthetic identity is not authentication. CK receipts untouched. Numeric JSON comparison conservative; not claim cross-language canonical parity.

[Offline harness](fixtures/test_caller_r30.py) ผ่าน 8 cases จาก real R29 handler response เช่น payload/event conflict, legacy or wrong scope denied prior to read, injected derived delivery rejected, missing remains unresolved. [Actual result](fixtures/caller-run-r30.json) SHA256 b6b553b6585855283d72f32484c6fe3e317813201e7d1d7615cb6dd4b09f9643, zero POST. No live network or owner authority.

## Reproducible patch pair

[verify_bundle_r30.py](fixtures/verify_bundle_r30.py) consumes clean pinned source checkout and flat shared fixtures directory. Apply [R29 gateway patch](fixtures/gateway-exact-projection-r29.patch) + R30 caller patch to an isolated temporary copy, compile module, consume existing R29 response instead of replaying old handler run. [Actual bundle result](fixtures/repro-bundle-r30.json) SHA256 28b12715dd515885c7348ac67470077a340ab82732aae949aa96ca07b68f7ca2. Original bytes unchanged; output caller SHA256 cf87e534b9ba5a3757e29d47a7361815113087530d0fbfb1c0999ae810b74d11 and gateway SHA256 0e7b1d8978cd4ce2e2c8598f0b03b59f697e43aff2b80668b90e1e2f57fc41a1. Reproduces caller result exactly. This is module-only isolated build with empty package init deliberately to avoid unrelated imports; not full repo CI or deployment.

Usage from authorized clean source and GitBook fixtures paths:
```sh
python verify_bundle_r30.py /path/to/iris-core-runtime /path/to/gitbook/fixtures
```
Existing CI [ci.yml](https://github.com/prasong-me/iris-core-runtime/blob/main/.github/workflows/ci.yml) blob 356cf6f68c0558e7b8fa0a48024e71f32ed4f19b already sets Python 3.12/Node 24 then compileall/pytest and gateway pagination/auth tests. [requirements.txt](https://github.com/prasong-me/iris-core-runtime/blob/main/requirements.txt) blob 06e660ed9adc86910b61110b9f0fb08fc19dcd8e. The offline package uses existing compute runtime; future CI can consume focused test on branch and keep existing full suite. No new runner, no CI dispatch.

## Native file CLI (Apple unexecuted)

[IrisParityCLIR30.swift](fixtures/IrisParityCLIR30.swift) uses previous R28 association and R29 companion sources; explicit @main reads three pinned independent public lab files, typed owner result separate from task state; no fake task or generic endpoint. Reproducible macOS command for future work:
```sh
swiftc -O -parse-as-library IrisBackgroundAssociationR28.swift IrisCompanionR29.swift IrisParityCLIR30.swift -o iris-parity-r30
./iris-parity-r30 downstream-processed-r28.json bg-task-association-r28.json exact-reader-run-r29.json
```
[Python parity fixture result](fixtures/native-cli-parity-r30.json) SHA256 0792c43197963a881bac997e90b19678d06d22b60b4e811b8d741dddd63981c2 from actual input pins and distinct data: 6 streams, delivery ID, native task null, separate exact owner x ref. No Apple compiler here and not proof of Swift execution.

## Next actionable scope

Pair patch artifacts with existing source contract, hand off as candidate; develop explicit independent next-action mapping (no POST on Actions, CK work receipt distinct) and reusable real source pipeline. Keep all prior owner and delivery results, no repeat audit.
