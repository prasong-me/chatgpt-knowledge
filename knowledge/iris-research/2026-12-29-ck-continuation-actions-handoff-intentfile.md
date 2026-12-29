# R31 — CK continuation from the existing owner, Actions handoff, and IntentFile export

ต่อจาก [R30](2026-12-29-scoped-caller-patch-offline-bundle-native-cli.md) โดยไม่ทดสอบ gateway/caller patch ซ้ำ. ทั้งสามสายใช้ผลเดิมเป็น reference ไม่เปลี่ยนความหมายของ IRIS EvidenceLedger, CK checkpoint, transport artifact หรือ Native task.

## 1. Existing CK storage → exact readback → next operation

Gemini R31 รายงานการรัน CheckpointLedger แบบ local, รับ receipt แบบ flat จาก save_checkpoint, เปิด ledger instance ใหม่อ่านกลับ, และ reject hash/scope ผิด; reported packet 1,304 bytes SHA-256 16004b7b948a4c6741dcf960f4ae2e843db6a83c3f9877a0eff31ace35a43f01. ไม่ได้ดาวน์โหลดไฟล์ sandbox ของ Gemini; ด้านล่างเป็นชิ้นงานที่ Dot รันจริงแยกจากนั้น.

Source on main:
- [continuity_kernel/state.py](https://github.com/prasong-me/iris-core-runtime/blob/main/continuity_kernel/state.py) blob 23e3ae581588355cc60e373c92e76cf7f7702936 — CheckpointLedger.save_checkpoint/read_checkpoint.
- [actions_adapter.py](https://github.com/prasong-me/iris-core-runtime/blob/main/continuity_kernel/runtime/actions_adapter.py) blob a450eb6a265695e4161e1c6fef2a89e773fd54da — digest/read_owner (actual exact source functions executed via AST extraction, not full module host or credential/network imports).
- [security.py](https://github.com/prasong-me/iris-core-runtime/blob/main/iris_core_runtime/security.py) blob 1d9eb6e186df452819c38622e35c7c706d93a673 — path jail, exclusive lock. [errors.py](https://github.com/prasong-me/iris-core-runtime/blob/main/iris_core_runtime/errors.py) blob a9f341c4e8a4dc1407a81a59947a5a5be89c9a00.

[ck_continuation_r31.py](fixtures/ck_continuation_r31.py) pins all four source files and the three R30 files by full SHA. Uses original local CheckpointLedger save/read with a synthetic iris_state-shaped observation of the real R30 research inputs. Never calls the real tool, never maps lab scope to production. Exact persisted receipt and digest are inputs to original read_owner, which returns the recorded observation (no tool execution). A new ledger instance consumes persisted JSON+receipt and confirms identical output; no second append. Synthetic incomplete observation illustrates one possible next operation (resume-reconstruct using {}, not a new route or universal decision rule). The real production workflow still requires its own observation and authorized route selection.

Actual artifacts:
- [lab-ck-owner-r31.jsonl](fixtures/lab-ck-owner-r31.jsonl), SHA-256 3f5efd7bb82e4842ca1c80d1e1be7880276eb214f39b48349fcfbb4c12f89338. Separate from IRIS evidence rows. Same bytes before and after readbacks.
- [continuation-packet-r31.json](fixtures/continuation-packet-r31.json), 2,305 bytes, SHA-256 aa01f6f2591e6cb9ae7ac34cc60eb7ee58b7efa148cc791a9998cbb7693416a1. Real **lab** receipt seq1, entry 245c076cd8b79a4b80aafe4a79e2421588a78990924932f7b53cca3397aa398c; read_owner exact action digest, owner observation and independent-verifier status UNEXECUTED. R30 bundle, caller and Native CLI refs remain separate.
- [continuation-handoff-r31.json](fixtures/continuation-handoff-r31.json), SHA-256 0203374f3e843959e549b793a8b656a559ad7135adc9101709418fad6a3c6812: packet SHA / receipt / action SHA / next route; no upload or dispatch.

To reproduce generate a new output directory, obtain the exact source files pinned in the script and three input files R30, supply empty package initializers in the isolated source tree, and execute:
```sh
python ck_continuation_r31.py SOURCE_ROOT INPUT_DIR EMPTY_OUTPUT_DIR
```
Creation time changes entry and packet hash in a new run. To resume the recorded R31 observation, use the saved owner file + exact receipt rather than generating them again.

## 2. Existing workflow delivery

[autonomous-worker.yml](https://github.com/prasong-me/iris-core-runtime/blob/main/.github/workflows/autonomous-worker.yml) blob 49988ea9f0a3caadc7cd3cb246cb14214ced0c46.

```text
existing run-operation
   outputs receipt and action_sha256
          ↓
existing owner-readback (fresh hosted runner; exact receipt and expected action SHA)
          ↓
candidate continuation-handoff JSON (metadata, not owner record)
          ↓
independent consumer selects next existing route from actual observation
```

Gemini suggested downstream consume-handoff, needs=[run-operation,owner-readback], contents:read, and short-lived workflow artifact. The existing owner-readback job does not currently expose workflow outputs or upload this packet: would require a bounded metadata export step there before any downstream job can obtain it. Artifact retention is not owner durability; a download digest is not proof that an action succeeded, and a subsequent different-run workflow must have its own invocation/authority and exact receipt when using resume. Existing workflow dispatch inputs are operation and receipt (expected digest comes from run-operation's job output in the owner-readback job). No invented inputs, no extra permissions or new runners used. GitHub official [artifact sharing](https://docs.github.com/en/actions/tutorials/store-and-share-data) and [passing information between jobs](https://docs.github.com/actions/writing-workflows/choosing-what-your-workflow-does/passing-information-between-jobs). R31 handoff is an executable local file candidate only; uploading or dispatching not performed.

## 3. Native file handoff

Gemini proposed IntentFile(data:filename:type:) for exact continuation data into Shortcuts. [Apple IntentFile initializer](https://developer.apple.com/documentation/appintents/intentfile/init%28data%3Afilename%3Atype%3A%29) and [returning results from App Intent](https://developer.apple.com/documentation/appintents/returning-results-and-dialogues-from-an-app-intent) confirm relevant interfaces. [IrisContinuationExportR31.swift](fixtures/IrisContinuationExportR31.swift) is an uncompiled AppIntents app-target candidate. It accepts an exact file and expected digest from handoff and returns the same bytes via IntentFile; no endpoint or native task impersonation. Actual Python file parity transfer preserves all 2,305 bytes, source and recipient sha aa01f6f2591e6cb9ae7ac34cc60eb7ee58b7efa148cc791a9998cbb7693416a1 ([native-file-parity-r31.json](fixtures/native-file-parity-r31.json)). This is file parity, not Swift compile, iOS Shortcuts execution, transport, or receipt authority.

## Next connection

Use saved R31 packet+exact CK owner file and new independent route implementation, not another run of R29–31. Determine which actual resume-reconstruct dependencies require owner read and which data are carried as independent references. Keep workflow metadata delivery and Native file delivery independent of CK owner. A real owner receipt cannot be supplied by the lab; no production changes were made. 
