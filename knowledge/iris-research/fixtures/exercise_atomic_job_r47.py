"""Local control-flow exercise only; no PostgreSQL execution or live data."""
import json
from types import SimpleNamespace
from contextlib import contextmanager
from atomic_existing_job_result_r47 import commit_existing_job_result

def call(conn):
    return commit_existing_job_result(conn,scope_id='synthetic-scope',job_id=1,
        job_key='synthetic-job',job_type='ledger_verify',attempt=1,
        worker_id='synthetic-worker', result={'status':'verified','verification':{'valid':True}})

class Spy:
    def __init__(self, already=False, mismatch=False):
        self.info=SimpleNamespace(transaction_status=SimpleNamespace(name="IDLE"))
        self.already=already; self.mismatch=mismatch
        self.calls=[]; self.next=None; self.committed=False; self.rolled_back=False
    @contextmanager
    def transaction(self):
        try:
            yield
        except Exception:
            self.rolled_back=True
            raise
        else:
            self.committed=True
    @contextmanager
    def cursor(self):
        yield self
    def execute(self, sql, args):
        sql=" ".join(sql.split())
        row=(1,'synthetic-scope','synthetic-job','ledger_verify',
             'succeeded' if self.already else 'running',1,None if self.already else 'synthetic-worker',self.already)
        if 'FOR UPDATE' in sql:
            self.calls.append('lock');self.next=row
        elif 'iris_canonical_json' in sql:
            self.calls.append('digest');self.next=('a'*64,)
        elif 'iris_append_evidence' in sql:
            self.calls.append('append');self.next=({'duplicate':False},)
            # Generic evidence projection must not contain the result payload.
            assert 'verification' not in json.loads(args[1])
        elif 'FROM public.iris_evidence_ledger' in sql:
            self.calls.append('read-evidence');self.next=('b'*64,)
        elif 'iris_finish_autonomous_job' in sql:
            self.calls.append('finish');self.next=(1,'synthetic-scope','synthetic-job',
                  'ledger_verify','succeeded',1,None,not self.mismatch)
        else:
            raise AssertionError(sql)
    def fetchone(self):
        return self.next

fresh=Spy(); assert call(fresh)['state']=='COMMITTED' and fresh.committed
assert fresh.calls==['lock','digest','append','read-evidence','finish']
old=Spy(already=True); assert call(old)['state']=='ALREADY_COMMITTED' and old.committed
assert old.calls==['lock','digest','read-evidence']
failed=Spy(mismatch=True)
try:
    call(failed)
    raise AssertionError("expected finish mismatch")
except RuntimeError as e:
    assert str(e)=='OWNER_FINISH_READBACK_MISMATCH' and failed.rolled_back and not failed.committed
print(json.dumps({"classification":"SYNTHETIC_DRIVER_CONTROL_FLOW_ONLY",
    "passed":3,"actual_postgres":False,"actual_owner":False,"cases":[
        "one completion transaction sequence", "already committed skips append and finish",
        "finish mismatch requests rollback"]},indent=2))
