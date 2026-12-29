"""Read-only, generation-aware classification of one existing job attempt.

Uses existing SQL owner and canonical JSON. No result content is returned.
Call with a private, already-authorized PostgreSQL connection; no compute,
new evidence, finish, claim, or owner mutation.
"""
from __future__ import annotations
from typing import Any, Mapping

SELECTED = """
 SELECT j.id,j.scope_id,j.job_key,j.job_type,j.status,j.attempts,j.locked_by,j.result,
        %s::integer AS target_attempt
 FROM public.iris_autonomous_jobs j
 WHERE j.scope_id=%s AND j.job_key=%s
"""
BODY = """
, joined AS (
 SELECT j.*, e.event_type,e.payload,e.entry_hash,
   CASE j.job_type WHEN 'news_collect' THEN 'collected'
                   WHEN 'ledger_verify' THEN 'verified' END AS success_status,
   jsonb_build_object(
      'evidence_id','worker-job-'||j.id||'-attempt-'||j.target_attempt,
      'job_id',j.id,'job_key',j.job_key,'job_type',j.job_type,
      'status',e.payload->>'status',
      'worker_id',e.payload->>'worker_id') AS base
 FROM selected j LEFT JOIN public.iris_evidence_ledger e
   ON e.scope_id=j.scope_id AND e.evidence_id='worker-job-'||j.id||'-attempt-'||j.target_attempt
), flags AS (
 SELECT *,
  coalesce(event_type='autonomous_job_result'
      AND jsonb_typeof(payload->'worker_id')='string'
      AND length(payload->>'worker_id')>0
      AND payload->>'status' IN (success_status,'recovery_pending'),false) AS common_event,
  coalesce(payload-'result_summary'=base
      AND jsonb_typeof(payload->'result_summary')='object'
      AND CASE WHEN payload->>'status'='recovery_pending' THEN
           job_type='news_collect' AND payload->'result_summary'->>'status'='recovery_pending'
         WHEN job_type='news_collect' THEN
           jsonb_typeof(payload->'result_summary'->'new_items')='number'
           AND jsonb_typeof(payload->'result_summary'->'feeds')='object'
           AND payload->'result_summary'=jsonb_build_object(
             'new_items',payload->'result_summary'->'new_items',
             'feeds',payload->'result_summary'->'feeds')
         WHEN job_type='ledger_verify' THEN
           payload->'result_summary'->>'status'='verified'
           AND jsonb_typeof(payload->'result_summary'->'verification')='object'
         ELSE false END,false) AS legacy_layout,
  coalesce(payload=base||jsonb_build_object('result_summary',
      CASE job_type WHEN 'news_collect' THEN jsonb_build_object(
        'new_items',result->'new_items','feeds',result->'feeds') ELSE result END),false) AS legacy_exact,
  coalesce(payload=base||jsonb_build_object('result_owner','autonomous_job',
      'result_sha256',encode(sha256(convert_to(public.iris_canonical_json(result),'UTF8')),'hex')),false) AS atomic_exact,
  coalesce(jsonb_typeof(result)='object' AND result<>'{}'::jsonb
      AND result->>'status'=success_status,false) AS retained_success,
  coalesce(payload-ARRAY['result_owner','result_sha256']=base
      AND payload->>'status'=success_status
      AND payload->>'result_owner'='autonomous_job'
      AND payload->>'result_sha256' ~ '^[0-9a-f]{64}$',false) AS new_layout
 FROM joined
)
SELECT CASE
 WHEN success_status IS NULL THEN 'UNSUPPORTED_JOB_TYPE'
 WHEN target_attempt>attempts THEN 'ATTEMPT_NOT_OBSERVED'
 WHEN entry_hash IS NULL THEN 'NO_EVIDENCE_FOR_ATTEMPT'
 WHEN NOT common_event OR NOT (legacy_layout OR new_layout) THEN 'EVIDENCE_CONFLICT'
 WHEN target_attempt<attempts THEN 'PRIOR_ATTEMPT_EVENT'
 WHEN legacy_layout AND payload->>'status'='recovery_pending'
      AND status<>'succeeded' THEN 'LEGACY_RECOVERY_EVENT'
 WHEN status='succeeded' AND retained_success AND payload->>'status'=success_status AND legacy_layout AND legacy_exact
      THEN 'LEGACY_COMPLETED_MATCH'
 WHEN status='succeeded' AND retained_success AND atomic_exact THEN 'NEW_RECEIPT_MATCH'
 WHEN status='succeeded' THEN 'COMPLETION_METADATA_CONFLICT'
 WHEN legacy_layout AND (locked_by IS NULL OR locked_by=payload->>'worker_id')
      THEN 'LEGACY_EVENT_WITHOUT_CURRENT_COMPLETION'
 WHEN new_layout THEN 'NEW_EVENT_WITHOUT_CURRENT_COMPLETION'
 ELSE 'EVIDENCE_CONFLICT'
 END AS classification,
 target_attempt=attempts AS current_attempt,
 status='succeeded' AND target_attempt=attempts AS recorded_completion,
 entry_hash IS NOT NULL AS evidence_present,
 CASE WHEN common_event AND legacy_layout AND payload->>'status'='recovery_pending'
      THEN 'LEGACY_RECOVERY'
      WHEN common_event AND legacy_layout THEN 'LEGACY_SUCCESS'
      WHEN common_event AND new_layout THEN 'NEW_RESULT_REFERENCE'
      ELSE 'UNKNOWN' END AS observed_event_kind
FROM flags
"""
QUERY = "WITH selected AS (" + SELECTED + ")" + BODY

def read_job_attempt_history(conn: Any, scope_id: str, job_key: str, attempt: int) -> dict[str, Any]:
    if not scope_id or not job_key or type(attempt) is not int or attempt < 1:
        raise ValueError("Existing scope, job key and positive attempt required")
    with conn.cursor() as cur:
        cur.execute(QUERY,(attempt,scope_id,job_key))
        row=cur.fetchone()
    if row is None:
        return {"classification":"NO_MATCH","independent_verification":None}
    columns=("classification","current_attempt","recorded_completion","evidence_present","observed_event_kind")
    observed=dict(row) if isinstance(row, Mapping) else dict(zip(columns,row))
    # Recorded matches do not imply the legacy write was atomic or even that
    # a newer-shaped receipt was committed atomically. No auto execution.
    return {k:observed[k] for k in columns}|{"independent_verification":None}
