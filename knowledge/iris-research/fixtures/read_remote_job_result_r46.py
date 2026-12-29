"""Reuse an existing autonomous job's result through its already bound owner.

This does not support direct /ai/run jobs, claim work, start compute, update or
write storage, or discover credentials. The DB connection is a private,
authorized connection already owned by the worker/consumer.
"""
from __future__ import annotations
from typing import Any, Mapping

QUERY = """
SELECT job_type,status,result
FROM public.iris_autonomous_jobs
WHERE scope_id = %s AND job_key = %s
"""

def read_completed_job_result(conn: Any, scope_id: str, job_key: str) -> dict[str, Any]:
    """One parameterized read of the pre-existing scope+key, never a rerun."""
    if not isinstance(scope_id, str) or not scope_id or not isinstance(job_key, str) or not job_key:
        raise ValueError("An existing scope and job key are required")
    with conn.cursor() as cursor:
        cursor.execute(QUERY, (scope_id, job_key))
        row = cursor.fetchone()
    if row is None:
        return {"state": "NO_MATCH", "result": None}
    if isinstance(row, Mapping):
        job_type, status, result = row["job_type"], row["status"], row["result"]
    else:
        job_type, status, result = row
    if status != "succeeded":
        return {"state": "NOT_COMPLETED", "job_type": job_type,
                "recorded_status": status, "result": None}
    if not isinstance(result, dict) or not result:
        return {"state": "NO_RETAINED_RESULT", "job_type": job_type,
                "recorded_status": status, "result": None}
    # The JSON object is private owner data, not a newly verified result.
    return {"state": "EXISTING_RESULT", "job_type": job_type,
            "recorded_status": status, "result": result,
            "independent_verification": None}

def presentation_projection(observation: dict[str, Any]) -> dict[str, Any]:
    """A bounded status-only view; do not export the original job's payload."""
    return {
        "historical_owner_observation": True,
        "state": observation.get("state") if observation.get("state") in {
            "NO_MATCH", "NOT_COMPLETED", "NO_RETAINED_RESULT", "EXISTING_RESULT"
        } else "UNKNOWN",
        "recorded_completion": observation.get("recorded_status") == "succeeded",
        "retained_object_present": isinstance(observation.get("result"), dict)
            and bool(observation["result"]),
        "independent_verification": None,
    }
