# R58 — Complete integrated implementation handoff

ไม่ต้องลง R55 และ R57 แยกกัน: R58 เป็น patch เดียวจากต้นฉบับ public `iris-core-runtime` commit `69939a220c9f960d4cfad5a6a733187aa2aed813` ไปยังชุดงานครบที่รวม [R55](2026-12-29-integrated-existing-iris-implementation.md), [R56](2026-12-29-complete-source-workspace-handoff.md) และ [R57](2026-12-29-existing-console-dispatch-identity.md) แล้ว

## One actual source handoff

- [Single complete patch (1,814 lines)](fixtures/iris-integrated-r58.patch) — SHA-256 `8b7b5ea7b385249f87a1c2c9e3435739a2ede21c918678cab3c875f7470a7f60`.
- [Integration pins](fixtures/integration-pins-r58.json) — `531a2d7c509ed76f078aa39a15992830c7de824efa862a81536f90a6747c2bb3`.
- [Prepare complete source workspace](fixtures/prepare_full_source_r58.py) — `f3fa562aadeef4c56d02230a2f4046c91ca5ab113f538321a90369d6974d21f4`.
- [Actual full source run and full file hashes/modes](fixtures/full-source-run-r58.json) — `b08a6f9f722d470369060cc57cfe762c807691581b885f4cb23e722973944b67`.

Use the local clone containing the exact pinned public commit (not a modified working directory). The script exports tracked regular files from the commit into a new folder and applies precisely one patch. Example after saving the three artifact files together:

```bash
python prepare_full_source_r58.py ./existing-clone integration-pins-r58.json iris-integrated-r58.patch ./prepared-iris > prepared-source-map.json
```

This command creates a full source tree, not an overlay. The actual run produced 97 files, 18 modified, 7 added, 72 untouched from original 90; file modes preserved, exact full tree agrees with the separately prepared R57 candidate, no Git metadata or untracked files copied. The source commit remained unchanged. No old test cases repeated; R57 seven new grouped consumer cases in chapter above are local synthetic HTTP/OAuth, not deployed end-to-end evidence. The R55 mechanism results and their boundaries remain explicit in their original chapters. No live provider calls, deployment, production write, dependencies installed, CI dispatch, or duplicate storage. The shared GitBook remains the single record; this is implementation source, not a substitute for the existing runtime or a production release. A new research round should use this full source candidate, not regenerate the same patch.
