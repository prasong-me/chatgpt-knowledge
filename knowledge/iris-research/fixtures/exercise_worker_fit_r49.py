"""Synthetic control-flow exercise of the patched real Python worker source.
No database, provider, queue, network, or actual news operation.
"""
import json
import os
import sys
import types
from contextlib import contextmanager
from pathlib import Path
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
# Import-time dependencies only; do not invoke a real connection.
pg=types.ModuleType('psycopg'); pg.connect=lambda *a,**k: (_ for _ in ()).throw(AssertionError("DB called"))
pg_rows=types.ModuleType('psycopg.rows'); pg_rows.dict_row=object()
sys.modules['psycopg']=pg;sys.modules['psycopg.rows']=pg_rows
for name, attr, value in [('errors','RuntimeGuardError',RuntimeError),
                          ('news','collect_news',lambda *a,**k: None),
                          ('storage','PostgresEvidenceLedger',object)]:
    m=types.ModuleType('iris_core_runtime.'+name);setattr(m,attr,value)
    sys.modules[m.__name__]=m
from iris_core_runtime import autonomous as original
os.environ['IRIS_STORAGE_BACKEND']='postgres'
job={"id":1,"scope_id":"synthetic-scope","job_key":"synthetic-job",
     "job_type":"ledger_verify","attempts":2,"max_attempts":3}
result={"status":"verified","verification":{"valid":True}}
def setup():
    worker=original.AutonomousWorker('synthetic-no-database','synthetic-scope')
    calls=[]; queue=iter([job,None])
    worker.claim=lambda:next(queue)
    worker.initialize=lambda: (_ for _ in ()).throw(AssertionError("legacy init called"))
    worker.schedule_recurring=lambda: (_ for _ in ()).throw(AssertionError("legacy schedule called"))
    @contextmanager
    def conn():
        yield object()
    worker.connect=conn
    worker.execute=lambda j: calls.append('compute') or result
    worker._owner_failure=lambda *a: calls.append('failure_finish') or 'recovery_pending'
    worker._recover_owner_completion=lambda j: calls.append('readback') or result
    original.read_job_attempt_history=lambda c,scope,key,attempt: (
      {"classification":"PRIOR_ATTEMPT_EVENT","observed_event_kind":"LEGACY_RECOVERY"} if attempt==1
      else {"classification":"NO_EVIDENCE_FOR_ATTEMPT","observed_event_kind":"UNKNOWN"})
    original.commit_existing_job_result=lambda *a,**k: calls.append('completion')
    return worker,calls
w,c=setup()
assert w.tick()['jobs'][0]['status']=='succeeded' and c==['compute','completion']
w,c=setup()
def unknown(*a,**k):
    c.append('completion')
    raise RuntimeError("synthetic lost reply")
original.commit_existing_job_result=unknown
r=w.tick()['jobs'][0]
assert r['completion_source']=='owner_readback' and c==['compute','completion','readback']
w,c=setup();original.commit_existing_job_result=unknown
w._recover_owner_completion=lambda j:c.append('readback') or None
assert w.tick()['jobs'][0]['status']=='completion_unknown' and c==['compute','completion','readback']
w,c=setup()
original.read_job_attempt_history=lambda *a:{"classification":"PRIOR_ATTEMPT_EVENT","observed_event_kind":"LEGACY_SUCCESS"}
assert w.tick()['jobs'][0]['status']=='reconciliation_required' and c==[]
w,c=setup()
def fails(j):
    c.append('compute');raise RuntimeError("synthetic operation failure")
w.execute=fails
assert w.tick()['jobs'][0]['status']=='recovery_pending' and c==['compute','failure_finish']
print(json.dumps({"classification":"SYNTHETIC_WORKER_CONTROL_FLOW_ONLY","passed":5,"actual_db":False,
    "cases":["fresh completed result","lost commit reply readback","unresolved commit no failure finish",
             "prior successful evidence no compute","operation failure existing recovery branch"]},indent=2))
