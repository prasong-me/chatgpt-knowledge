import json,tempfile
from pathlib import Path
from iris_core_runtime.evidence import EvidenceLedger
from iris_core_runtime.errors import DuplicateEvidenceError
from iris_core_runtime.supabase_http import SupabaseHttpEvidenceLedger
from ledger_append_adapter import append_with_receipt
class LocalRpcFixture:
    """No network: emulate SQL return contract with actual local ledger."""
    def __init__(self, ledger, scope):
        self.ledger=ledger; self.scope=scope
    def request(self,method,path,payload=None):
        if method=="POST":
            try: return {"duplicate":False,**self.ledger.append(payload["event_type"],payload["payload"])}
            except DuplicateEvidenceError: return {"duplicate":True,"evidence_id":payload["payload"]["evidence_id"]}
        ver, rows=self.ledger.read_snapshot(100)
        return {"scope_id":self.scope,"verification":ver,"entries":[{"scope_id":self.scope,**row} for row in rows]}
class RawRpc:
    def __init__(self, client): self.client=client; self.scope_id=client.scope
    def append(self,e,p): return self.client.request("POST","fixture",{"event_type":e,"payload":p})
    def read_snapshot(self,limit=100):
        d=self.client.request("GET","fixture");return d["verification"],d["entries"]
def run():
    outcomes={}
    def check(name, actual, expected):
        assert actual["outcome"]==expected,(name,actual)
        outcomes[name]=actual
        return actual
    def call(ledger, event="test",payload=None,scope="fixture"):
        return append_with_receipt(ledger,"fixture",scope,event,payload or {"evidence_id":"x","value":1},(DuplicateEvidenceError,))
    with tempfile.TemporaryDirectory() as tmp:
        local=EvidenceLedger(Path(tmp)/"fixture")
        first=check("local_append",call(local),"APPENDED")
        retry=check("local_retry",call(local),"IDEMPOTENT_REUSED")
        assert first["entry_hash"]==retry["entry_hash"]
        check("payload_conflict",call(local,payload={"evidence_id":"x","value":2}),"EVIDENCE_ID_CONFLICT")
        check("event_conflict",call(local,event="other"),"EVIDENCE_ID_CONFLICT")
        check("scope_mismatch",call(local,scope="else"),"SCOPE_MISMATCH")
        for i in range(100):local.append("filler",{"evidence_id":f"filler-{i}"})
        check("old_id_outside_window",call(local),"DUPLICATE_UNRESOLVED")
        assert local.verify()["entries"]==101
        owner=EvidenceLedger(Path(tmp)/"http")
        client=LocalRpcFixture(owner,"fixture")
        http=SupabaseHttpEvidenceLedger("fixture",client)
        check("http_append",call(http),"APPENDED")
        check("http_retry",call(http),"IDEMPOTENT_REUSED")
        check("http_conflict",call(http,event="different"),"EVIDENCE_ID_CONFLICT")
        raw=RawRpc(client)
        check("raw_rpc_retry",call(raw),"IDEMPOTENT_REUSED")
        check("raw_rpc_new",call(raw,payload={"evidence_id":"y","value":1}),"APPENDED")
        assert owner.verify()["entries"]==2
    return {"status":"PASS","scope":"LOCAL_SOURCE_AND_HTTP_CONTRACT_FIXTURE_ONLY","cases":outcomes}
if __name__=="__main__":print(json.dumps(run(),indent=2,sort_keys=True))
