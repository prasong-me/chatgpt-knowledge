# 2026-12-31 — IRIS Bug Indicator: event evidence, Core enforcement and self-repair boundary

ตรวจแหล่งต้นทาง: 2026-12-31 08:49 ICT  
Research scope: Bug Indicator and defect-detection path only. This is a source review and knowledge update, not an implementation or deployment.

## 1. Source snapshot

| Source | Exact revision / result | Evidence class |
|---|---|---|
| Research GitBook | prasong-me/chatgpt-knowledge, main at 79508d8b2d082c9cf311b800ba2805343cd987a2 (2026-12-31T01:58:07Z) | SOURCE_VERIFIED |
| IRIS Core Runtime current main | 4d5706a9bb78bb2da28cf1e248b658ea2153b812 (2026-12-29T12:32:42Z) | SOURCE_VERIFIED |
| Rootbook work branch | iris/rootbook-vm-bridge-recovery currently resolves to 006834ea30f250b8c644fab021f540843979b0c6 | SOURCE_VERIFIED |
| Rootbook candidate commit | 846a549aba82729bc243e4a61559379a1329f766, parent 006834ea30f250b8c644fab021f540843979b0c6 | SOURCE_VERIFIED |
| Rootbook CI | Run 52154826202 failed during Python compile; test step skipped | OBSERVED |
| Existing Runtime CI | Run 52521014946 passed 120 tests on tested PR head 8561688dc1d72e0de480ab16e27cf03b6364371e | OBSERVED |
| Vercel candidate deployment | dpl_E38RDRGgsbtkkvNLftquNh8c7FwL, READY preview deployment for commit 846a549; preview alias only | OBSERVED |

The candidate commit is not the current head of the Rootbook branch. The current branch head is its parent, 006834ea. Current main is 4d5706a9 and its tree does not contain the vm_bridge directory. The Vercel READY result describes a preview deployment artifact; it does not override the failed compile check or prove runtime correctness.

## 2. Previous research carried forward

- R49 (existing Python worker fit) studied changes inside the existing Python worker and used synthetic database/transport stubs. It explicitly did not prove a real database transaction, external operation or deployment.
- R61 studied selective retry for failed news feeds using the existing job owner and attempt association.
- R62 documented completion/recovery in the existing Edge Worker, preserving its existing queue, RPCs, owner and cron. Its recovery concerns job result/lease/receipt handling, not source-code repair or self-update.

These prior findings are not discarded or replaced. They establish that IRIS already has job-level recovery patterns, but those patterns must not be confused with a Bug Indicator that repairs its own source.

## 3. Existing Bug Indicator mechanism in current main

The relevant implementation is iris_core_runtime/behavior.py, not a separate Bug Indicator package. Its analyze_event function performs deterministic rule checks and returns a verdict, finding count, highest severity, evidence_state and execution_state.

The source currently defines 13 finding codes:

| Finding code | Severity |
|---|---|
| CLAIM_WITHOUT_EXECUTION_PROOF | high |
| EXECUTED_NOT_VERIFIED | high |
| MUTATION_WITHOUT_AUTHORIZATION_PROOF | critical |
| INPUT_PROVENANCE_MISSING | medium |
| OUTPUT_PROVENANCE_MISSING | medium |
| STALE_CONTEXT_USED | medium |
| CONTEXT_AGE_INVALID | low |
| HANDOFF_WITHOUT_RECEIPT | medium |
| PROCESSING_LOOP_EXCEEDED | high |
| LOOP_COUNTER_INVALID | low |
| OUTPUT_INTEGRITY_MISMATCH | high |
| TOOL_EXECUTION_ERROR | medium |
| UNAUTHORIZED_DATA_ACCESS | high |

The analysis result is deterministic for the supplied event fields. It is not a general source-code analyzer and does not itself inspect arbitrary Node/Module source, execute a repair, or update a release.

### Event-to-evidence flow

1. Authenticated POST /behavior/{scope_id}/events receives an event object.
2. ingest_behavior_event assigns an event_id if missing and adds observed_at if absent.
3. The raw event is appended as ai_behavior_observed.
4. analyze_event evaluates the event fields.
5. A separate ai_behavior_analysis entry is appended, linked to source_event_id and the raw entry_hash.
6. GET /behavior/{scope_id}/report verifies the ledger and summarizes findings from the recent window (maximum 100 entries).

The MCP catalog exposes iris_behavior_record and iris_behavior_report. The evidence ledger uses an append-only SHA-256 chain and unique evidence IDs. Chain verification proves the integrity/order of recorded bytes; it does not prove that every statement inside a submitted event is true.

## 4. Bug indicators and gaps found in the detector

### A. Intake timestamp can promote DECLARED input to OBSERVED

analyze_event sets evidence_state to OBSERVED when observed_at exists. ingest_behavior_event creates observed_at itself when the caller did not supply one. Therefore a caller-submitted event with no source observation timestamp receives an ingestion timestamp and is then classified OBSERVED.

This is a semantic risk, not proof that the timestamp itself is false. If OBSERVED is intended to mean “IRIS received this payload”, the label may be valid but must not be interpreted as independent observation of the underlying event. If OBSERVED means “the source event was observed”, the current rule can overstate evidence.

Research recommendation: keep ingested_at separate from source_observed_at. Preserve DECLARED unless source observation provenance is supplied and resolved.

### B. Caller-supplied verification can be treated as VERIFIED

The analyzer reads verification directly from the event object. execution_state becomes VERIFIED when verification is a dictionary with passed=true. The inspected code does not validate verifier identity, independence, method_version, evidence references, source revision, signature or whether the verification record belongs to the event being evaluated.

The API accepts an event dictionary and the MCP record tool forwards that dictionary to the same ingestion function. Authentication controls who may submit an event; it does not establish that a verification assertion inside the event came from an independent verifier.

Research recommendation: VERIFIED should require a separately issued verifier record with verifier identity, method/version, exact evidence references, target/source digest, timestamp and a verifiable signature or owner-side read-back. A boolean supplied by the event author is not enough.

### C. EXECUTED_NOT_VERIFIED has a false-negative condition

The rule currently adds EXECUTED_NOT_VERIFIED only when verification is not a dictionary. An empty dictionary or a dictionary with passed=false suppresses this finding even though neither is a successful verification. The returned execution_state remains EXECUTED for these cases, but the high-severity finding is absent.

Research recommendation: the rule should require a valid, independently verified passed=true record; missing, malformed, failed or untrusted verification should remain unverified.

### D. Provenance checks validate presence, not resolution

INPUT_PROVENANCE_MISSING and OUTPUT_PROVENANCE_MISSING test whether references are non-empty lists. OUTPUT_INTEGRITY_MISMATCH depends on a supplied boolean. The inspected detector does not resolve each reference to its source owner, verify that the referenced artifact exists, or independently compare the artifact with the expected constraints.

This is a coverage limitation. A non-empty reference list is not equivalent to verified provenance or artifact integrity.

### E. The detector is callable, but is not a mandatory Core gate

The behavior API routes are authenticated and the MCP catalog exposes explicit record/report tools. In the inspected RuntimeController.dispatch path, dispatch lifecycle events are appended directly to the evidence ledger; the behavior analyzer is not invoked there. The inspected AutonomousWorker executes news_collect and ledger_verify jobs, not behavior analysis or source repair.

Therefore the current detector is an explicit capability, not a mandatory system-level check across every Core event or state transition. This does not satisfy a design requirement that Core-level checks must run regardless of whether a caller chooses to invoke an optional tool.

Research recommendation: map the existing Core event/state transitions and determine the single existing enforcement point where the mandatory detector belongs. Keep this inside the existing Core/Controller/Adapter flow; do not add another Agent or independent Orchestrator.

## 5. Rootbook VM Bridge candidate: confirmed source defect

Commit 846a549aba82729bc243e4a61559379a1329f766 is titled “Build IRIS AWS VM bridge and recovery loop”. Its Git tree records these 11 files at exactly 1,506 bytes each:

- iris_core_runtime/api.py
- iris_core_runtime/autonomous.py
- iris_core_runtime/vm_bridge/controller.py
- iris_core_runtime/vm_bridge/logic.py
- iris_core_runtime/vm_bridge/router.py
- iris_core_runtime/vm_bridge/storage.py
- supabase/functions/iris-autonomous-worker/index.ts
- supabase/migrations/20261228120000_iris_aws_vm_bridge.sql
- tests/test_vm_bridge.py
- web/command.html
- web/command.js

GitHub Actions run 52154826202 checked out this exact SHA and failed at “Compile Python source”. The log reports:

- iris_core_runtime/api.py line 39: invalid UTF-8 byte in a truncated raise statement.
- iris_core_runtime/autonomous.py: unterminated triple-quoted string in RECOVERY_MIGRATION.
- vm_bridge/controller.py line 36: invalid UTF-8 byte in a truncated assignment.
- vm_bridge/logic.py line 44: invalid UTF-8 byte in a truncated exception statement.
- vm_bridge/router.py line 39: invalid UTF-8 byte in a truncated HTTPException statement.
- vm_bridge/storage.py line 38: unterminated SQL triple-quoted string.

The test step was skipped because compileall failed. This is a confirmed source/build defect, not merely an inferred risk. The Vercel preview deployment for the same SHA reached READY, but the GitHub compile failure shows that deployment readiness alone is not a correctness signal.

Current branch/ref distinction:

- iris/rootbook-vm-bridge-recovery currently points to 006834ea30f250b8c644fab021f540843979b0c6.
- 846a549 is a child commit and the SHA used by the preview deployment and failed CI run, but it is not the branch's current head.
- Current IRIS Runtime main is 4d5706a9bb78bb2da28cf1e248b658ea2153b812 and does not contain the vm_bridge directory.

Do not treat this VM Bridge candidate as integrated into current main or as an active, verified Runtime capability.

## 6. Relationship to the IRIS architecture

| IRIS area | What this round verified | Limitation / unknown |
|---|---|---|
| Node / Module | behavior.py is the current deterministic event-analysis module | No separate Bug Indicator module was found in the inspected main tree |
| Event | Raw and analysis events are separate append-only entries | Source truth and independent observation are not established by intake alone |
| State / Storage | Hash-chain integrity and evidence ID uniqueness are checked | Hash validity does not prove payload semantics or artifact existence |
| Decision | Findings have severity and a deterministic verdict | No automated repair decision or mandatory policy gate is connected |
| Adapter / Workflow Lifecycle | Authenticated API and MCP tool surfaces can submit/read behavior records | Dispatch and worker paths do not automatically invoke the detector |
| Runtime / Backend | Existing bounded job recovery handles selected job types | It is not a code repair or self-update mechanism |
| Native | No current native-client event capture was proven in this round | UNKNOWN; requires a separate source-specific research round |

## 7. Repair and self-update boundary

No automatic source repair, patch generation, Git commit, plugin update or runtime self-update path was found in the inspected current-main files. The existing AutonomousWorker retries selected failed jobs within a bounded attempt budget and recovers expired worker leases. RuntimeController records recovery_pending when route effects are unresolved and explicitly marks automatic_retry=false for that uncertain case. These are workflow/job recovery mechanisms, not self-modification.

A safer future design to research (not implemented in this round):

1. Bug Indicator emits a finding linked to exact event, scope, task/run, source revision and evidence references.
2. Core records a repair request as a separate event; the original evidence remains immutable.
3. A repair proposal is generated as a candidate diff, not applied directly to production source.
4. Tests and independent verification run against the exact candidate revision.
5. Only the existing authorized release path may apply a verified change.
6. The result and read-back evidence are appended to the existing owner ledger.

This keeps detection, decision, repair proposal, independent verification and authorized update as separate responsibilities without adding an independent Agent/Orchestrator.

## 8. Evidence classification

| Class | This round |
|---|---|
| USER_PROVIDED | The requested research scope and the prohibition on source/runtime/plugin/deployment changes |
| SOURCE_VERIFIED | Runtime main files, tests, tool catalog, controller, worker, Git refs, commit tree and research GitBook paths listed above |
| OBSERVED | Rootbook CI compile failure and skipped tests; existing Runtime CI passed 120 tests on its tested PR head; Vercel candidate preview state READY |
| INFERRED | Evidence-state promotion risk, caller-supplied verification trust gap, optional detector versus mandatory Core gate |
| UNKNOWN | Whether another uninspected Native or external system has a separate detector or repair workflow |

## 9. Sources

- [Current IRIS behavior analyzer](https://github.com/prasong-me/iris-core-runtime/blob/4d5706a9bb78bb2da28cf1e248b658ea2153b812/iris_core_runtime/behavior.py)
- [Behavior API routes](https://github.com/prasong-me/iris-core-runtime/blob/4d5706a9bb78bb2da28cf1e248b658ea2153b812/iris_core_runtime/api.py#L272-L284)
- [MCP tool handlers and catalog](https://github.com/prasong-me/iris-core-runtime/blob/4d5706a9bb78bb2da28cf1e248b658ea2153b812/iris_core_runtime/tools.py#L166-L177)
- [Runtime dispatch and recovery](https://github.com/prasong-me/iris-core-runtime/blob/4d5706a9bb78bb2da28cf1e248b658ea2153b812/iris_core_runtime/controller.py#L49-L114)
- [Autonomous worker job types](https://github.com/prasong-me/iris-core-runtime/blob/4d5706a9bb78bb2da28cf1e248b658ea2153b812/iris_core_runtime/autonomous.py#L158-L166)
- [Behavior intelligence tests](https://github.com/prasong-me/iris-core-runtime/blob/4d5706a9bb78bb2da28cf1e248b658ea2153b812/tests/test_intelligence.py)
- [Evidence ledger](https://github.com/prasong-me/iris-core-runtime/blob/4d5706a9bb78bb2da28cf1e248b658ea2153b812/iris_core_runtime/evidence.py)
- [R49 — existing Python worker fit](2026-12-29-existing-python-worker-owner-integration.md)
- [R61 — existing news owner selective recovery](2026-12-29-existing-news-owner-selective-recovery.md)
- [R62 — existing Edge owner completion and recovery](2026-12-29-existing-edge-owner-completion-recovery.md)
- [Rootbook VM Bridge candidate commit](https://github.com/prasong-me/iris-core-runtime/commit/846a549aba82729bc243e4a61559379a1329f766)
- [Rootbook CI failure](https://github.com/prasong-me/iris-core-runtime/actions/runs/52154826202)
- [Existing Runtime Intelligence CI](https://github.com/prasong-me/iris-core-runtime/actions/runs/52521014946)
- [Vercel preview deployment record](https://vercel.com/prasong-seelapranee/iris-core-runtime/E38RDRGgsbtkkvNLftquNh8c7FwL)
- [IRIS research GitBook navigation](IRIS-SYSTEM-NAVIGATION.md)

## 10. Checkpoint and next research topic

This round completed one topic: Bug Indicator evidence handling and the Rootbook VM Bridge build defect. No IRIS source code, Plugin, Runtime configuration, database, deployment, permissions or external service was changed. Only the existing research GitBook and its indexes were updated.

Next topic: trace Event → State → Decision → Adapter → Workflow Lifecycle across the existing Core paths, identify which events originate from Native versus Backend, and locate the existing Core enforcement point for a mandatory Bug Indicator check. Read the latest source revisions again before that round; do not assume this snapshot remains current.


## 11. Addendum — fresh Sandbox verification and local-only Rootbook revision

ตรวจเพิ่ม: 2026-12-31T02:09:31.873Z (runtime clock; Asia/Bangkok date 2026-12-31). This addendum supplements, and does not replace, the earlier GitHub CI findings above.

### 11.1 Remote branch versus Sandbox worktree

| Location | Observed revision | Meaning |
|---|---|---|
| GitHub branch `iris/rootbook-vm-bridge-recovery` | `006834ea30f250b8c644fab021f540843979b0c6` | Current remote branch head, verified again through GitHub branch API |
| Existing Vercel Sandbox checkout `/vercel/iris-rootbook-vm-bridge-recovery` | local branch `iris/rootbook-vm-bridge-recovery`, HEAD `52ee6963e717d13195bb9cab4eace41e23eb8e66`, parent `c252ba3106bd897b9885ebd8120ed4e22f1f779b` | Three local commits beyond the remote base; not published to the remote branch |
| Sandbox working tree | untracked `IRIS-ROOTBOOK-VM-BRIDGE.patch` | Local artifact only; not a GitHub file |

The local sequence includes `c553dfb` (Build IRIS AWS VM bridge and recovery loop), `c252ba3` (Record sandbox build checkpoint and publication readback), and `52ee696` (Implement Native Work Contract and VM recovery outbox). This is a different candidate from commit `846a549` described in Section 5. Do not merge their evidence: the earlier GitHub CI failure applies to `846a549`; the following tests apply only to the current local Sandbox checkout at `52ee696`.

No push, PR merge, deployment, migration or remote Runtime change was performed.

### 11.2 What the local VM Bridge actually does

The local candidate adds an EC2 control-plane adapter, instance allow-list checks, instance-scoped job keys, idempotency-key and payload validation, work-contract validation, job leases, a Postgres-backed outbox, submission reconciliation, and a VM-job recovery controller. These are execution, queue and recovery responsibilities. They do not constitute source-code scanning, defect classification across arbitrary modules, patch generation, or automatic self-update.

The API factory in this local checkout mounts the VM router behind the existing bearer dependency. A read-only FastAPI TestClient probe produced:

- Request without bearer: HTTP 401, `Invalid or missing bearer token`.
- Authenticated `GET /vm/status`: HTTP 502 with `503: VM_BRIDGE_NOT_CONFIGURED`.
- Authenticated `POST /vm/work`: HTTP 503 with `VM_BRIDGE_NOT_CONFIGURED`.

This demonstrates the local route's authentication guard and fail-closed behavior when the VM bridge is not configured. It does not prove AWS connectivity, EC2 execution, a live Postgres transaction, or production deployment. The test process set an `IRIS_VM_BRIDGE_ENABLED=false` environment variable, but the inspected API wiring mounted the router unconditionally behind bearer authentication; no supported disable-flag behavior was established.

### 11.3 Fresh Bug Indicator probes

Read-only calls to the existing `analyze_event` function in the Sandbox checkout returned:

| Probe input | Observed result | Interpretation |
|---|---|---|
| Successful execution plus `verification: {passed: false}` | `no_rule_triggered`, no findings, `evidence_state=OBSERVED`, `execution_state=EXECUTED` | Confirmed false negative: failed verification suppresses `EXECUTED_NOT_VERIFIED` |
| Successful execution plus `verification: {passed: true}` | `no_rule_triggered`, `execution_state=VERIFIED` | The analyzer accepts the event's own boolean claim; it does not independently authenticate the verifier record |
| Caller-provided `observed_at` with no independent source receipt | `evidence_state=OBSERVED` | Timestamp presence alone promotes the event classification |

The focused test command `pytest -q tests/test_intelligence.py tests/test_vm_bridge.py` completed with **44 passed in 6.01s**. This is local Sandbox test evidence only, not GitHub Actions CI or a production test. The existing `tests/test_intelligence.py` cases do not cover `verification.passed=false`, malformed verification, or caller-supplied observation timestamps.

### 11.4 Updated finding and system-level enforcement boundary

The strongest confirmed Bug Indicator defect remains the false-negative in Section 4.C. The new probes reproduce it directly. The detector currently behaves as an explicit API/MCP capability; the inspected dispatch and worker paths do not call it automatically for every Core event. Therefore a mandatory Bug Indicator must be enforced by the existing Core/Controller policy path, not left to a caller choosing an optional tool and not delegated to a new Agent or Orchestrator.

The local VM Bridge is a separate execution adapter. Its queue recovery can restore or reconcile a work item; it cannot be treated as the Bug Indicator's repair mechanism. Any future source repair should remain a proposal against the existing source repository: preserve the triggering evidence, classify the defect, prepare a candidate diff, test the exact revision, obtain independent verification, and use the existing authorized release path. No automatic production self-modification is evidenced.

### 11.5 Evidence classification for this addendum

| Class | Evidence |
|---|---|
| SOURCE_VERIFIED | GitHub remote Rootbook branch head `006834ea30f250b8c644fab021f540843979b0c6`; existing Runtime source and research document refs already listed above |
| OBSERVED | Sandbox local HEAD `52ee6963e717d13195bb9cab4eace41e23eb8e66`; untracked patch; 44 passing focused tests; three read-only HTTP outcomes; three deterministic analyzer probe results |
| INFERRED | Local VM Bridge is an execution/recovery adapter rather than a source self-repair engine; timestamp presence is insufficient proof of independent observation |
| UNKNOWN | Whether the local Sandbox candidate will be published, whether its AWS/Postgres connectors can complete a real operation, and whether another uninspected Native/external module provides a separate repair path |

Next research topic remains the one recorded in Section 10: trace Event → State → Decision → Adapter → Workflow Lifecycle through the existing Core paths and locate the single mandatory enforcement point. Re-read current source refs at the start of that next round.


## 12. Checkout identity clarification — keep source proof separate from Sandbox execution

A blob-level comparison was completed after the tests above to avoid attributing local execution to the wrong revision:

| File / checkout | Exact identity |
|---|---|
| GitHub IRIS Runtime main at `4d5706a9bb78bb2da28cf1e248b658ea2153b812` | `iris_core_runtime/behavior.py` blob `50859d4d32838002fcded43a87a3b60ad8259d68` |
| Existing Sandbox checkout `/vercel/iris-rootbook-vm-bridge-recovery`, HEAD `52ee6963e717d13195bb9cab4eace41e23eb8e66` | `behavior.py` blob `48c84ff022caf24e47ffc998f280b01baa4ce3c5` |
| Existing Sandbox checkout `/vercel/iris-core-runtime`, local branch `continuity-kernel/integrated-runtime`, HEAD `502741ff73fbd9345c2725f98132c61770fb5095` | `behavior.py` blob `48c84ff022caf24e47ffc998f280b01baa4ce3c5` |
| `tests/test_intelligence.py` in both Sandbox checkouts and GitHub main | blob `558b817a330866ae41090b205e46e269ef303a41` |

Accordingly, the 44-test run and runtime probes in Sections 11.2–11.3 are **OBSERVED on the local Sandbox source blob `48c84ff...`**, not a direct test execution of GitHub main. The current GitHub main finding is independently **SOURCE_VERIFIED by static inspection**: its `behavior.py` line 44 checks only whether `verification` is a dictionary, while lines 80–81 classify any dictionary with `passed=true` as VERIFIED and classify evidence as OBSERVED whenever `observed_at` is present. Line 91 fills `observed_at` during ingestion when the caller did not supply one. Thus a dictionary with `passed=false` bypasses the current high-severity missing-verification rule, and ingestion time is not the same fact as independently observed source time.

This distinction narrows the claim correctly: current-main code contains the static predicate gap; the concrete runtime outputs and 44 passing tests belong to the two local Sandbox worktrees. Neither Sandbox checkout is the current GitHub main ref, and neither result is GitHub Actions CI evidence for main.
