# 2026-12-30 — SQLite Online Backup API, WAL and on-demand IRIS Step 1 session recovery

## Scope and provenance

This chapter researches one bounded question: how the existing IRIS Step 1 Native Python runtime can preserve its SQLite task state on demand and recover it after the Python session ends, without keeping a FastAPI server alive or creating another MCP server.

Research used the official SQLite documentation and upstream SQLite source (`src/backup.c`, `src/wal.c`), Python's `sqlite3` documentation, the installed IRIS Step 1 v0.3.1 source, and a real execution through the existing Host MCP and Native Python Runtime path.

At the time of this original research, the installed plugin was v0.3.1 and the backup/restore capability was not yet integrated. The implementation update at the end of this chapter records the later plugin releases, current behavior, and verification evidence. WAL is still not enabled by default.

## Findings from official documentation and source

### 1. Online Backup API is the correct primitive for a live database snapshot

SQLite's Online Backup API copies one database connection into another database file. The completed destination is a snapshot of the source as it existed when the backup began. The source is read-locked only while pages are read, rather than for the entire copy, so a live source can continue serving other connections during the backup.

The C API lifecycle is:

1. `sqlite3_backup_init(destination, "main", source, "main")`
2. One or more `sqlite3_backup_step()` calls to copy pages.
3. `sqlite3_backup_finish()` to release the backup object and its resources.

Every successful `sqlite3_backup_init()` must have exactly one matching `sqlite3_backup_finish()`. The destination holds a write transaction during the backup. The upstream `src/backup.c` implements the page-copy and backup-object lifecycle; this is not a file-copy shortcut.

Python exposes the same facility as `sqlite3.Connection.backup(target, pages=-1, progress=None, name="main", sleep=0.250)`. It works while other clients access the source, and `pages` can bound each copy step. `pages=-1` copies the whole database in one step; a positive page count permits incremental copying and progress reporting.

**Implication:** IRIS can create a consistent, on-demand snapshot directly from the current SQLite connection without stopping the task controller or starting a separate service.

### 2. WAL is a journal mode, not a backup artifact

In WAL mode, committed changes are appended to the `-wal` file. A commit record can become durable in the WAL before those pages are copied back into the main database file. A checkpoint transfers WAL pages into the main database.

SQLite explicitly states that the WAL file is part of the database's persistent state. Separating the main `.db` file from its `-wal` file can lose previously committed transactions or corrupt the database. The `-shm` wal-index is a transient coordination structure and can be reconstructed; it is not a substitute for the WAL.

Therefore:

- Do not copy only `iris.db` while WAL is active and assume the copy contains all committed work.
- Do not delete or independently move `-wal` to make a backup appear self-contained.
- Prefer `Connection.backup()` to create a self-contained snapshot.
- If raw file-level copying is unavoidable, it must capture a consistent database/WAL set using an SQLite-aware procedure; a casual copy of the main file is not sufficient.

WAL uses shared memory for coordination. All processes accessing the WAL database must be on the same host; WAL is not supported on a network filesystem. A remote repository or object store should hold a closed snapshot artifact, not act as a live shared WAL database.

SQLite's current WAL documentation also records the rare WAL-reset race: versions through 3.51.2 are affected in a narrow checkpoint/concurrent-write sequence; the fix is in 3.51.3 and later (with listed backports). The Native Python environment used in this experiment reports SQLite 3.46.1, so it is within the documented affected version range. This does not prove the race occurred here; it is a version-risk to account for before depending on WAL under concurrent production load.

### 3. Fit to the existing IRIS Step 1 runtime

The installed v0.3.1 runtime has these relevant properties:

- `runtime/database.py` owns the SQLite connection and allows the database path to be set for an invocation.
- `runtime/native_runner.py` invokes the existing FastAPI app through `fastapi.testclient.TestClient` inside the Native Python process. It does not start Uvicorn or a persistent HTTP server.
- `runtime/task_queue.py` persists task identity, run identity, task state, Host request/result, read-back and evidence in `tasks`, `task_runs` and `audit_log`.
- `runtime/host_bridge.py` is only a contract bridge. ChatGPT calls the exact Host MCP tool; the result is passed back to the existing runtime.
- `database.get_db()` does not set `journal_mode=WAL`; SQLite's default journal mode is therefore retained unless an operator explicitly changes it.

This means the smallest compatible recovery mechanism is an on-demand snapshot around the existing database path. It does not require another queue, MCP server, orchestration layer or long-running server.

## Tested on-demand backup and restore pattern

The following is a pattern for the existing runtime, not a code change already installed in the plugin.

### Create a consistent snapshot

```python
import sqlite3

def backup_sqlite(source_path, snapshot_path, pages=256):
    source = sqlite3.connect(source_path, timeout=10)
    target = sqlite3.connect(snapshot_path, timeout=10)
    try:
        source.backup(target, pages=pages, sleep=0.25)
    finally:
        target.close()
        source.close()

    check = sqlite3.connect(snapshot_path)
    try:
        integrity = check.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise RuntimeError(f"snapshot integrity failed: {integrity}")
    finally:
        check.close()
```

After the snapshot is closed, compute a SHA-256 digest, record its byte size, the plugin/runtime version, database schema/version, and the task/run identifiers and states represented by the snapshot. Compress if useful. Store the resulting artifact in an authorized durable owner. The SQLite backup file is binary; a text-only Host connector can transport a compressed Base64 envelope, but Base64 is encoding, **not encryption**.

### Restore into a new Native Python session

1. Read the exact snapshot artifact from its durable owner through the Host MCP connector.
2. Verify the owner version/blob reference and the artifact's compressed and uncompressed SHA-256 values.
3. Decode/decompress into a new local `.sqlite3` file. Never overwrite the only available recovery copy.
4. Run `PRAGMA integrity_check` and inspect the expected `tasks` and `task_runs` records.
5. Instantiate the existing `NativeRuntime` with the restored database path.
6. Before continuing an external operation, read the authoritative source owner again. A restored local task state is a recovery reference; it does not prove that an external side effect did or did not happen.
7. Continue the existing task/run identity only after reconciling the source-owner state. Do not blindly replay a write because the local snapshot says `RUNNING` or because an earlier response was lost.

For an in-process restore from one SQLite file to another, the same `Connection.backup()` API can copy the snapshot into a new target connection. The restored file can then be opened by the existing `NativeRuntime`.

## Actual execution evidence

### Installed plugin and runtime

- Plugin: `iris-step1`, ID `Plugin_0240ec6f90d881919246c8ccd0e1eaa4`
- Version/release: `0.3.1` / `splugrel_6b343f83b5508191b83c6796cbe32848`
- Installed runtime manifest: 15 source files read from Plugin Creator and all 15 SHA-256 values matched before import.
- Native Python: Python 3.13.5; SQLite 3.46.1.
- Runtime capability response: FastAPI `TestClient` in the current Python process; `persistent_server=false`; Host MCP remains called directly by ChatGPT.

### Real task flow through the existing runtime

Two tasks were created and completed using the existing NativeRuntime and actual GitHub Host MCP reads:

| Task | Run ID | Operation | Final state |
|---|---|---|---|
| 1 | `7fd24c59-b22c-4454-970d-54bbc82f0b27` | Read the existing GitBook `SUMMARY.md` | `COMPLETED` |
| 2 | `86c9be56-8122-4657-b80d-8bc4e343d05d` | Read the existing backup/recovery research chapter | `COMPLETED` |

Both Host results were submitted to the Runtime and passed read-back verification.

### WAL and backup experiment

On a copy of the actual runtime database:

- Enabled `PRAGMA journal_mode=WAL` for the experiment only.
- Disabled automatic checkpointing on the test connection and committed a probe row, leaving an observable `-wal` file before backup.
- Confirmed the `-wal` file existed and was 8,272 bytes immediately before the snapshot.
- Called `source_connection.backup(destination_connection, pages=1)`.
- The snapshot passed `PRAGMA integrity_check = ok`.
- The snapshot contained the committed WAL probe and both completed task/run identities.
- Restored the snapshot into a separate database file using SQLite's Backup API.
- Opened the restored file in a fresh OS Python subprocess. Exit code was 0; `integrity_check` was `ok`; task IDs 1 and 2 and both exact run IDs were returned with `COMPLETED` state.

### Durable artifact and owner read-back

A sanitized recovery fixture was then stored in the existing GitBook repository:

- Artifact: [`evidence/iris-step1-sqlite-recovery-snapshot.json`](evidence/iris-step1-sqlite-recovery-snapshot.json)
- The fixture contains a gzip-compressed SQLite snapshot in Base64. Large source/result text was redacted; task IDs, run IDs, states and the WAL probe were retained.
- SQLite snapshot: 147,456 bytes; SHA-256 `7280da92866992cbc229f3f0657c2f45632eabbf37f9d7c8f267f51c3af5aa02`.
- Gzip payload: 3,748 bytes; SHA-256 `8a598e7e64aefca6ba107105e79edb238e036522a1bb41d80c44f91fad8be3ab`.
- GitHub create-file commit: `3598f6a58cb6b56d956d25ed7771b464bb316051`.
- GitHub owner read-back returned blob SHA `5c9ef1b141889ccbd09044936f7f47f397665b2d`; this equals the Git blob SHA computed from the exact expected artifact bytes.
- The read-back-verified artifact payload was decoded and its compressed and uncompressed SHA-256 values matched. A fresh Python subprocess opened the restored database and again returned `integrity_check=ok`, both completed tasks, both exact run IDs, and the committed WAL probe.

This proves a small, sanitized task-state snapshot can be transported through the existing GitHub Host MCP owner, read back, and restored in a fresh process. It is not a production backup-retention policy, encrypted backup vault, automatic scheduler, or proof that every future task payload is recoverable. The artifact is a test fixture, not a substitute for the source owner's current state.

## Conclusions for IRIS Step 1

**Evidence-backed conclusions**

1. The existing v0.3.1 runtime can be snapshotted on demand with Python's built-in `sqlite3.Connection.backup()` without a persistent FastAPI server.
2. The Online Backup API captures committed WAL content correctly; copying only the main database file is unsafe while WAL is active.
3. A snapshot becomes useful across Python sessions only after it is persisted to an external durable owner and can be read back by a later session.
4. Recovery must validate both the SQLite file (`integrity_check`, digest, expected task/run rows) and the external source owner's state before any resumed write.
5. The tested GitHub artifact transport is suitable as a small research/evidence fixture. It is not a recommendation to use a Git repository as a high-volume live database or as an unencrypted store for private task payloads.

**Current gap / not yet implemented**

- The installed plugin does not yet expose a dedicated `backup`, `restore`, `snapshot-manifest` or `resume-from-snapshot` operation. This research did not modify the plugin.
- There is no automatic snapshot schedule or lifecycle/retention policy. The proven operation is explicitly on demand.
- The experiment used SQLite 3.46.1. Before enabling WAL for sustained concurrent production work, verify the SQLite library version and account for the documented WAL-reset fix in 3.51.3 or an applicable backport.
- The uploaded evidence fixture is sanitized and unencrypted. A real private work snapshot needs an authorized private storage owner and encryption/access controls before it contains non-public payloads.

## Recommended next integration boundary

Keep the existing seven-layer structure. Add a narrowly scoped on-demand snapshot/restore capability to the existing Native Python Runtime and route durable artifact storage through the existing Host MCP Adapter:

`existing task/run state -> SQLite Connection.backup() -> integrity + SHA-256 -> compressed snapshot artifact -> existing Host MCP owner write -> owner read-back -> fresh-session restore -> integrity + task/run inspection -> source-owner reconciliation -> resume`

This is a proposed integration boundary, not an implementation performed in this research. No new MCP server, database service, queue, controller or external runtime is required by the tested pattern.

## Sources

1. [SQLite — Online Backup API](https://www.sqlite.org/backup.html)
2. [SQLite — Online Backup API C interface](https://sqlite.org/c3ref/backup_finish.html)
3. [SQLite — Write-Ahead Logging](https://www.sqlite.org/wal.html)
4. [SQLite upstream source — `src/backup.c`](https://github.com/sqlite/sqlite/blob/master/src/backup.c)
5. [SQLite upstream source — `src/wal.c`](https://github.com/sqlite/sqlite/blob/master/src/wal.c)
6. [Python 3.13 — `sqlite3.Connection.backup`](https://docs.python.org/3.13/library/sqlite3.html#sqlite3.Connection.backup)

Related existing chapters: [Lumo backup/restore assurance](2026-12-29-lumo-backup-restore-owner-boundary.md), [existing dispatch output and fresh-process recovery](2026-12-29-existing-dispatch-output-retention.md).


---

## Implementation update — 2026-12-30

This section supersedes the v0.3.1 baseline above for the current installed plugin. The original research text and its evidence are retained.

### Published existing plugin

- Existing Plugin ID: `Plugin_0240ec6f90d881919246c8ccd0e1eaa4`
- Current version: **0.4.5**
- Release ID: `splugrel_6b3449cea13081918c027244b1cf0f0f`
- Scope: USER / PRIVATE
- Plugin package: 32 files, including the original seven skill paths; two new runtime/test modules were added in the v0.4.0 series and the sanitized legacy fixture is included.
- Runtime source manifest: 16 runtime files; verified before import.

### Implemented runtime capabilities

The existing Native Python Runtime now exposes:

- `snapshot_checkpoint(task_id, run_id)` — calls the existing FastAPI app through TestClient and creates a consistent SQLite snapshot using `Connection.backup()`.
- `restore_checkpoint(payload, expected_task_id, expected_run_id, replace_existing=False)` — verifies compressed/raw SHA-256, SQLite integrity, required tables, foreign keys and task/run identity, then atomically restores into the configured local DB. It refuses to replace a non-empty task DB without explicit override.
- `resume_task(task_id, run_id)` — returns the exact existing next action (pending Host MCP call, read-back verification, approval or delivery) without creating a new run or replaying an already-issued action.
- `import_legacy_checkpoint(artifact)` — imports the original GitBook `iris-step1-sqlite-recovery-snapshot/v1` gzip artifact, validates its hashes and recorded task/run states, and converts it to the current checkpoint envelope.
- `checkpoint_document_markdown()`, `extract_checkpoint_from_markdown()`, `checkpoint_index_markdown()`, and `extract_checkpoint_index()` — serialize and verify checkpoint documents and an append-only index, including Dropbox Paper's fence-stripped and pretty-printed read-back forms.

The seven existing layers remain in place. The Host MCP Adapter still delegates actual storage operations to ChatGPT's connected Host MCP tools. Python does not create an MCP client/server, and FastAPI is not left running as a persistent server.

### Real verification after publication

- Runtime tests: **17 passed**; Python compile check passed.
- Source manifest: **16/16** hashes verified.
- WAL acceptance: a committed row was left in the WAL before snapshot; the snapshot preserved it and passed `PRAGMA integrity_check`.
- Cross-session acceptance: a task was snapshotted while `WAITING_HOST_TOOL`, stored in the existing private Dropbox recovery area through Dropbox Paper MCP, read back, restored in a fresh Python process, and resumed with the same task ID and run ID. The exact pending GitHub MCP call was returned, executed, read back from GitHub, and the task completed. A post-completion checkpoint was then stored and restored in another fresh process; `resume_task` returned `COMPLETED / DELIVER`.
- Legacy compatibility: the original GitBook gzip snapshot was imported through the new runtime, restored in a fresh Python process, and returned both original task/run pairs unchanged:
  - Task 1 / Run `7fd24c59-b22c-4454-970d-54bbc82f0b27`
  - Task 2 / Run `86c9be56-8122-4657-b80d-8bc4e343d05d`
  Both remained `COMPLETED` and returned `next_action=DELIVER`.
- Private checkpoint storage: immutable checkpoint documents and an append-only index were written to the user's existing private Dropbox recovery area (the exact private path is intentionally omitted from this public GitBook page); the checkpoint document and index were read back and matched by checkpoint ID, SHA-256 and task/run identity. No private checkpoint payload was written to this public GitBook repository.

### Operational limits and safety

- Snapshot/restore is **on-demand**, not an automatic scheduler. The workflow must call snapshot at the intended checkpoint boundary.
- The current Native Python acceptance environment reports SQLite **3.46.1**. The runtime reports `wal_reset_bug_fixed=false` and marks WAL use as single-writer/single-process only until the SQLite library is upgraded to a fixed release. The runtime does not force WAL mode.
- The current Dropbox Paper transport is text-based and capped at 8 MiB compressed snapshot payload. Larger databases need a binary-capable Host storage adapter.
- Base64 is transport encoding, not encryption. Private checkpoint documents are kept in the user's private Dropbox recovery area; they are not client-side encrypted by this runtime. Do not store non-public data in GitBook.
- The cross-session acceptance task was created specifically for runtime acceptance. The GitBook fixture's two tasks are sanitized historical test tasks, not a claim that an arbitrary live production task was migrated automatically.
- Restore into a non-empty DB remains blocked unless `replace_existing=True` is explicitly supplied. A restored local state is not proof that an external side effect happened; reconcile the source owner before continuing writes.

### Updated conclusion

The v0.3.1 research gap is now closed for the on-demand checkpoint, private Host MCP persistence/read-back, verified restore, legacy fixture import, and task/run resume path. Automatic scheduling, client-side encryption/key management, large binary snapshot transport, and concurrent WAL operation on an updated SQLite library remain separate work items.
