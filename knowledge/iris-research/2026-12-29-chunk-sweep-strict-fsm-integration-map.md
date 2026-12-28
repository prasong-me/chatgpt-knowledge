# 2026-12-29 — 20MB chunk sweep, strict JSON FSM and Single-Page IRIS Integration Map (R7–R14)

ต่อจาก [รอบ 14](2026-12-29-e2e-stream-20mb-pg-ci-swift-fsm.md). แหล่ง: Gemini รอบ 15 วันที่ 29 ธ.ค. 2026. Node benchmarks/conformance เป็น GEMINI-REPORTED EXECUTION; source anchors บางจุดอ่านตรงจาก GitHub ผ่าน connector; map เป็น proposed integration ไม่ใช่ผล E2E production. ไม่เปลี่ยน owner, ไม่แก้ production.

## 1. Chunk-size sweep (Node.js v18.20.4)

20,477,791-byte file สร้างนอก measured subprocess; contract เดิม byte guard + SHA-256.
| Chunk | elapsed ms | peak process RSS MiB |
|---|---:|---:|
| 16 KiB | 330.74 | 46.96 |
| 64 KiB | 313.81 | 46.96 |
| 256 KiB | 375.57 | 46.96 |
| 1 MiB | 393.20 | 78.51 |

ทุกโหมด full digest ตรงกันตาม Gemini:
~~~text
ef856393e2681ca7ff46c497891ead8e7c3f9fd132354a844207082d58c7fc10
~~~
64 KiB เร็วสุดใน fixture นี้และผูกอันดับ memory ต่ำสุดกับ 16/256 KiB. ไม่ตั้งเป็น universal limit; เป็น default candidate สำหรับ adapter ในเครื่องสเปกใกล้เคียง. 1 MiB เพิ่ม peak RSS 31.55 MiB ในรายงาน. ไม่เทียบเวลาข้ามเครื่องหรือข้ามรอบโดยตรง.

## 2. Strict JSON FSM ใหม่ (8/8 reported)

Explicit uHex mode สำหรับ 4 hex digits; simple escapes decode ตาม JSON; highAwaitLow / expectLowU สำหรับคู่ surrogate; grammar states FIRST_KEY, AFTER_KEY, NEED_VAL, AFTER_VAL, NEED_KEY, FIRST_ELEM, NEED_ELEM และ rootDone/EOF. Resource budgets ส่งผ่าน constructor ของ adapter ไม่ใช่ global policy.

| Fixture ใหม่ | Chunk | Reported verdict |
|---|---:|---|
| {"a":1,"\u0061":2} | 3 B | DUP_KEY |
| {"a\nb":1,"a\u000ab":2} | 4 B | DUP_KEY |
| {"a":"\x"} | 2 B | INVALID_ESCAPE |
| {"a":1,} | 2 B | SYNTAX_TRAILING_COMMA |
| {"a" 1} | 2 B | SYNTAX_MISSING_COLON |
| {"\u12GZ":1} | 2 B | INVALID_UNICODE_HEX |
| {"abcdef":1}, maxKeyLen=4 | 4 B | BUDGET_KEY_LEN_EXCEEDED |
| [[[1]]], maxDepth=2 | 2 B | BUDGET_DEPTH_EXCEEDED |

Gemini เรียกว่า Full StrictJsonFsm แต่ยังเสนอเติม primitive grammar ในรอบต่อไป จึงตีความเป็น container/string/escape FSM ที่ผ่านชุดตัวอย่าง 8/8 ไม่ใช่ RFC 8259 complete parser. ในผลไม่ได้แนบ source FSM เต็ม. Swift ยังไม่ compile; SQL harness ยังไม่ได้ execute.

Postgres workflow proposal จากรอบนี้เพิ่ม actions/checkout@v4 และ owner transaction เปลี่ยน epoch+membership:
~~~sql
BEGIN;
SELECT pg_advisory_lock(9001);
UPDATE lab.scope_acl_epochs SET acl_epoch=acl_epoch+1 WHERE scope_id='s1';
UPDATE lab.scope_members SET revoked_at=now() WHERE scope_id='s1' AND subject_id='bob';
SELECT pg_advisory_unlock(9001);
COMMIT;
~~~
Gemini ระบุ Session B แยก script แต่ไม่ได้ให้ barrier ของ B. Unlock ก่อน COMMIT และแค่ wait PID ยังไม่ใช่ deterministic two-session test; bob ยัง revoked ใน seed เดิม จึงไม่พิสูจน์ changed policy ของ active caller. ให้รอบถัดไปทำ handshake และ active-member revoke เป็น transaction จริง.

## 3. Single-page integration map (synthesis; boundaries preserved)

ภาพรวมประกบความรู้รอบ 7–15 กับระบบเดิม:

~~~mermaid
flowchart LR
  Native["Native / AI host: source input & device observation"]
  Gateway["Existing gateway / MCP path"]
  Owner["Existing owner: CK checkpoint storage"]
  Policy["Owner policy / scope epoch (proposed extension)"]
  Nonce["Stateless handoff nonce (proposed extension)"]
  Runner["Existing GitHub read-only runner (Workflow Manual)"]
  Resume["Existing resume operations / pinned Git inputs (candidate)"]
  DAG["Derived dependency graph + projection (experimental)"]
  Book["GitBook: research append/read"]
  Native -->|"existing connector; byte/digest contract candidate"| Gateway
  Gateway -->|"current authorization; epoch proposal"| Policy
  Gateway -.->|"explicit continuation handle, proposal"| Nonce
  Gateway -->|"existing scoped CK storage"| Owner
  Gateway -.->|"if receipt unavailable; integration proposal"| Runner
  Resume -.-> DAG
  DAG -.->|"evidence reference, not merge ledgers"| Owner
  Owner -.->|"delivery from existing stored result"| Native
  Runner -.->|"technical findings"| Book
~~~

Solid connections are conceptual existing roles, dotted are research proposals—not a live path proof. Workflow Manual and iris-core-runtime remain separate repositories; only a documented adapter linking them would establish cross-repo execution, not this diagram. CK checkpoint store is separate from general IRIS evidence ledger; do not collapse into a new store. CloudKit CKServerChangeToken is device-specific observation cursor, not the Continuity Kernel checkpoint or owner global sequence.

| Function | Existing source/owner | Attachment from accumulated research | Status |
|---|---|---|---|
| Owner durability | CK checkpoint table/RPC in existing Supabase, continuity_kernel/storage.py | scoped sequence/hash; full digest as identity, hint12/cache GC separate | existing CK durability proved earlier; cache GC 120-node experimental |
| Authorization | existing Runtime Gateway and owner RLS | policy snapshot with scoped epoch / SECURITY INVOKER, current JWT identity, separate execution reuse | proposed SQL not run; no added human approval gate |
| Input/byte representation | runtime input/read path, canonicalization implementation | strict JSON guard + 64 KiB stream SHA; DSSE PAE original bytes, RFC 9530 representation digest, transport signature distinct | Node reported fixtures; Swift unexecuted; not integrated |
| Git snapshot/reuse | resume.py and existing GitHub Actions read-only runner | pinned commit, content/discovery deps, projection early cutoff, epoch feedback | earlier runtime read proof; research fixtures only on selective reuse |
| Stateless handoff | Workflow Manual api/mcp.js source | MRTR/explicit handle + nonce/CIMD, keep side-effect authority with owner | source exists; live MCP end-to-end not proved; new mechanism proposal |
| Native observation | existing iOS/client/LoopController direction | Swift scalar identity, CryptoKit, native observation cursor | Swift unexecuted; native integration not established |
| Shared knowledge | GitBook main | read/append common research with source scope/status | actual persistent book, independent from production runtime |

### Source anchors read in this round (GitHub connector, main)

- iris-core-runtime/iris_core_runtime/resume.py: blob bfa9d1978feb2eb96e45069a0005c75c4a83a4bb; source imports evidence owner storage, not proof pinned-snapshot implementation is complete.
- iris-core-runtime/continuity_kernel/storage.py: blob b00e3eab8128312220f08a37e1cf9eceeb08ccc1; existing adapter says remote storage reuses IRIS HTTP client but writes dedicated CK checkpoint resource.
- iris-core-runtime/supabase/functions/iris-runtime-gateway/index.ts: blob c04462f600c32b3b90755f71729c6ec4f797f182; source shows JWT support and existing stable serialization; a privileged service role is not caller RLS proof.
- project-workflow-manual/.github/workflows/api-runner.yml: blob 26791fdfc1a86f50f225309b0d83cd2b237b2726; workflow_dispatch allowed repository_status, list_files, read_file. This is not a generic write/compute runner and not proof that gateway calls it.
- [Actual GitHub runtime evidence](2026-12-28-github-runtime-evidence.md), [owner prefix](2026-12-29-owner-prefix-recovery-observation-attestation.md), [byte-contract mismatch](2026-12-29-coverage-frontiers-byte-contracts-stateless-mcp.md), [snapshot-bound read](2026-12-29-snapshot-bound-inputs-selective-reuse.md).

No new production run in this round. The map identifies where implementation could go, without creating new infrastructure or changing authority. Relevant standards: [RFC 8259](https://www.rfc-editor.org/rfc/rfc8259), [RFC 8785](https://www.rfc-editor.org/rfc/rfc8785), [RFC 9530](https://www.rfc-editor.org/rfc/rfc9530), [RFC 9421](https://www.rfc-editor.org/rfc/rfc9421), [DSSE protocol](https://github.com/secure-systems-lab/dsse/blob/master/protocol.md), [MCP spec](https://modelcontextprotocol.io/specification), [Node.js streams](https://nodejs.org/api/stream.html).

## Round 16: move to artifacts

1. Deterministic two-session policy + epoch transaction harness; complete script and actual execution if an authorized isolated PG exists.
2. Add primitive number and literal grammar, EOF and malformed values to existing FSM, provide executable source not only table.
3. Golden corpus from a single input to Python/JS/Swift, with actual raw bytes, DSSE PAE, Repr-Digest and snapshot_task_key separate; use recorded full hashes, distinguish explicit identity and authorization. Tie result to existing source/function boundaries in this map.
