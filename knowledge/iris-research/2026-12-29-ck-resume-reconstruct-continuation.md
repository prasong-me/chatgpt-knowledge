# R32 (Dot independent continuation) — Execute the existing Resume route from the saved CK receipt

Gemini R31 finished; its quota is temporarily paused. This is independent Dot work from [R31](2026-12-29-ck-continuation-actions-handoff-intentfile.md), not a new Gemini response. No R29/R30 patch tests or R31 fixture generation repeated.

## New executable connection

```text
R31 exact persisted owner bytes and receipt (sequence 1)
      → existing CheckpointLedger.read_checkpoint / Actions read_owner
      → existing route map resume-reconstruct → resume_reconstruct
      → existing backend_bridge.build_ck_run_arguments
      → existing CK host, 7 layers, and selected original ToolSpec
      → actual iris_core_runtime.resume.reconstruct
      → canonical GitHub source blob + scoped IRIS EvidenceLedger.read_snapshot
      → existing ContinuityLayer checkpoint & handoff
      → fresh owner instance readback, sequence 2
      → bounded metadata and next selected technical source reference
```

Actual source on main: [host.py](https://github.com/prasong-me/iris-core-runtime/blob/main/continuity_kernel/host.py) blob 73a58ec780c394a7e4a72037fb023e1ae87625a5; [orchestrator.py](https://github.com/prasong-me/iris-core-runtime/blob/main/continuity_kernel/orchestrator.py) e4d695466f50564f21526e0b4ec502d69b3c26fc; [continuity.py](https://github.com/prasong-me/iris-core-runtime/blob/main/continuity_kernel/layers/continuity.py) 9c1632136a86abcb610d6b360f3f6cd5540bf369; [resume.py](https://github.com/prasong-me/iris-core-runtime/blob/main/iris_core_runtime/resume.py) bfa9d1978feb2eb96e45069a0005c75c4a83a4bb; [tools.py](https://github.com/prasong-me/iris-core-runtime/blob/main/iris_core_runtime/tools.py) a3ac47b7cae1edd0fbca6becd6ac36255ff97a5d; [backend_bridge.py](https://github.com/prasong-me/iris-core-runtime/blob/main/continuity_kernel/runtime/backend_bridge.py) cd0b297a3aca150bcd97449ee3df9f3e516c2f5f.

[consume_ck_resume_r32.py](fixtures/consume_ck_resume_r32.py) pins actual 20 source files. It imports original state, host, orchestrator, layers, resume, storage and bridge; uses exact AST source classes ToolContext/ToolSpec and original single resume_reconstruct registration (rather than loading the entire unrelated dispatch/news/behavior catalog), along with exact Actions ROUTES/digest/read_owner. This invokes the actual registered handler through IRISToolExecutor. GitHub connector fetched the exact canonical index source bytes; in the isolated process the original `_github_file` performs its normal decode/path/response handling against an offline replay of those bytes, not a live request or mocked arbitrary source.

Source blob 246d8cbc6d76b3813bd1016e2e95285995cec033, [canonical index](https://github.com/prasong-me/Portable-Memory-Ledger/blob/main/knowledge/memory-index-and-operating-context.md), 19,286 bytes, SHA-256 1e1e929baa9bdcc94826652ca362edd7545f069d1ae3dd9582a57b6964a499f7. Git blob hash recomputed. Actual returned excerpt 12,000 characters; original source text is not repeated in this GitBook. Scoped local IRIS evidence file was empty/nonexistent; read_snapshot returned entries=0, genesis head, complete=true **for the local lab only**. No writes to IRIS EvidenceLedger. The CK ledger appended the real reconstruction outcome to an exact local copy of the R31 owner file, preserving every byte of its prefix; original R31 artifact remains unchanged. Do not conflate the two ledgers.

## Actual result

[resume-continuation-r32.json](fixtures/resume-continuation-r32.json) records bounded metadata:
- Handler SUCCESS; workflow EXECUTED_UNVERIFIED because original independent verifier is NOT_CONFIGURED.
- New receipt scope lab-r31-ck-continuation, work lab-r32-aa01f6f2591e6cb9, sequence 2, entry 83f960ebb819751df2d2d052cfb087e8bb88e2f53b0bf1b3a0a1d4375db89989.
- Handoff OWNER_RECORD_MATCHED; new instance read_owner count 2, exact action SHA-256 97b4e8b28257856ef20c67336d7f85a403e9afa3b70d1583a670aeedbe8e1f78; owner SHA-256 ee3545e3191acced66a7d8b608db73b2946e810c0518229dc0eeec390de1711b.
- The full local CK record contains the retrieved index excerpt; keep original bytes in the isolated local owner, not publish user-related source body into the public research repo. Bounded metadata and source SHA are not substitutes for exact owner record.
- Actual next candidate extracted from this returned index excerpt: `resume_reconstruct` with `paths=["knowledge/iris-token-free-html-execution-clients.md"]` in the same lab scope, using the existing MCP ToolSpec, not the R31 illustrative hard-coded route. The current Actions route passes {} for resume-reconstruct and does not expose selected paths as workflow-dispatch inputs. If routing through native MCP, the existing handler does accept paths. No use of live MCP or Actions dispatch here.

The current CK handoff rereads exact result; it does not itself auto-trigger an external operation (`background_execution=false`). This run demonstrates actual continuation **via an explicit independent consumer** of R31, preserving separate state, action, evidence and delivery. It does not silently present CK readback as independent verification or claim that an AI-hosted plugin or live GitHub job has been installed.

To reproduce with a new lab directory, use source and input pins in the script, original R31 data, exact canonical index blob, and inert empty initializers for continuity_kernel, its runtime subpackage and iris_core_runtime. Run `python consume_ck_resume_r32.py SOURCE_DIR INPUT_DIR NEW_LAB_DIR`. To continue the exact recorded sequence 2 rather than recreate it, operate from the existing local owner copy and matching receipt. Next step use the actual selected technical source with the original `paths` contract; do not recreate this run or treat source excerpt as live production state.
