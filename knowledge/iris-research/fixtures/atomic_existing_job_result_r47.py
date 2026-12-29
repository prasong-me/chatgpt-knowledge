"""Candidate for the existing claimed-job worker, not a new job or database.

Call ONLY in a private, already-authorized owner connection after an actual
supported job's operation returns a successful result. Never run compute here.
Requires psycopg 3 connection in IDLE state and the existing public RPCs.
"""
from __future__ import annotations
import json
from typing import Any, Mapping

SUCCESS = {"news_collect": "collected", "ledger_verify": "verified"}

def _one(cursor, columns):
    row = cursor.fetchone()
    if row is None:
        return None
    return dict(row) if isinstance(row, Mapping) else dict(zip(columns, row))

def commit_existing_job_result(conn: Any, *, scope_id: str, job_id: int,
                               job_key: str, job_type: str, attempt: int,
                               worker_id: str, result: dict[str, Any],
                               duration_ms: int = 0) -> dict[str, Any]:
    if getattr(conn.info.transaction_status, "name", None) != "IDLE":
        raise RuntimeError("Expected idle owner connection, not nested savepoint")
    if (job_type not in SUCCESS or not isinstance(result, dict)
            or result.get("status") != SUCCESS[job_type]):
        raise ValueError("Expected completed result of an existing registered job type")
    if type(job_id) is not int or job_id < 1 or type(attempt) is not int or attempt < 1:
        raise ValueError("Existing job/attempt identity required")
    if not all(isinstance(x, str) and x for x in (scope_id, job_key, worker_id)):
        raise ValueError("Existing scope, key, and worker identity required")
    encoded = json.dumps(result, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    evidence_id = f"worker-job-{job_id}-attempt-{attempt}"
    # Return only after the outer DB transaction really exits. A transport
    # failure during commit has unknown outcome; use R46 readback, no rerun.
    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute("""SELECT id,scope_id,job_key,job_type,status,attempts,locked_by,
                                  result = %s::jsonb AS result_matches
                           FROM public.iris_autonomous_jobs
                           WHERE id=%s AND scope_id=%s AND job_key=%s
                           FOR UPDATE""", (encoded,job_id,scope_id,job_key))
            row = _one(cur, ("id","scope_id","job_key","job_type","status","attempts","locked_by","result_matches"))
            if not row or row["job_type"] != job_type or row["attempts"] != attempt:
                raise RuntimeError("JOB_OWNER_OR_ATTEMPT_MISMATCH")
            # Actual database canonicalization, not cross-language JSON guesses.
            cur.execute("""SELECT encode(sha256(convert_to(
                                  public.iris_canonical_json(%s::jsonb),'UTF8')),'hex') AS digest""",
                        (encoded,))
            digest = _one(cur, ("digest",))["digest"]
            payload = json.dumps({
                "evidence_id": evidence_id, "job_id": job_id, "job_key": job_key,
                "job_type": job_type, "status": result["status"], "worker_id": worker_id,
                "result_sha256": digest, "result_owner": "autonomous_job"
            }, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
            if row["status"] == "succeeded":
                if not row["result_matches"]:
                    raise RuntimeError("COMPLETED_JOB_RESULT_CONFLICT")
                state = "ALREADY_COMMITTED"
            else:
                if row["status"] not in ("running", "recovering") or row["locked_by"] != worker_id:
                    raise RuntimeError("JOB_LEASE_LOST")
                cur.execute("""SELECT public.iris_append_evidence(
                                  %s,'autonomous_job_result',%s::jsonb) AS receipt""",
                            (scope_id,payload))
                receipt = _one(cur, ("receipt",))["receipt"]
                if not isinstance(receipt, dict):
                    raise RuntimeError("EVIDENCE_RECEIPT_INVALID")
                # The existing append RPC reports duplicate by ID only.
                # The following exact read distinguishes equality from conflict.
                state = "COMMITTED"
            cur.execute("""SELECT entry_hash
                           FROM public.iris_evidence_ledger
                           WHERE scope_id=%s AND evidence_id=%s
                             AND event_type='autonomous_job_result' AND payload=%s::jsonb""",
                        (scope_id,evidence_id,payload))
            evidence = _one(cur, ("entry_hash",))
            if not evidence or not evidence.get("entry_hash"):
                raise RuntimeError("EVIDENCE_CONFLICT_OR_MISSING")
            if state == "COMMITTED":
                cur.execute("""SELECT id,scope_id,job_key,job_type,status,attempts,locked_by,
                                      result = %s::jsonb AS result_matches
                               FROM public.iris_finish_autonomous_job(
                                   %s,%s,%s::jsonb,NULL,%s)""",
                            (encoded,job_id,worker_id,encoded,max(0,int(duration_ms))))
                done = _one(cur, ("id","scope_id","job_key","job_type","status","attempts","locked_by","result_matches"))
                if (not done or done["id"] != job_id or done["scope_id"] != scope_id
                        or done["job_key"] != job_key or done["job_type"] != job_type
                        or done["attempts"] != attempt or done["status"] != "succeeded"
                        or done["locked_by"] is not None or not done["result_matches"]):
                    raise RuntimeError("OWNER_FINISH_READBACK_MISMATCH")
            response = {"state": state, "recorded_completion": True,
                        "entry_hash": evidence["entry_hash"],
                        "independent_verification": None}
    return response
