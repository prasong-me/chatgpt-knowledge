"""Offline original class + R30 patch, real R29 gateway response."""
import copy, hashlib, json, sys
from pathlib import Path
from iris_core_runtime.supabase_http import SupabaseHttpEvidenceLedger
from iris_core_runtime.errors import RuntimeGuardError
raw=Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(raw).hexdigest()=="a98b7d3e48fb777976310db0250f4dc4545de98590783d6fae249f00f493afb5"
original=json.loads(raw)["exact_readback"]
class Transport:
    def __init__(self,response=None,oidc=True):
        self.actions_oidc="lab-identity" if oidc else ""
        self.token="" if oidc else "lab-legacy"
        self.response=copy.deepcopy(original if response is None else response)
        self.calls=[]
    def request(self,method,path,payload=None):
        self.calls.append([method,path])
        assert method=="GET" and path=="/ledger/github-actions-runtime?evidence_id=x"
        return self.response
cases=[]
def check(label,fn,expected,**kwargs):
    t=Transport(**kwargs)
    l=SupabaseHttpEvidenceLedger("github-actions-runtime",t)
    try:
        r=fn(l)
        status=r["status"]
    except RuntimeGuardError as exc:
        status=str(exc)
    assert status==expected,(label,status)
    cases.append({"case":label,"status":status,"calls":t.calls})
    return t
call=lambda l:l.reconcile_existing("test",{"evidence_id":"x","value":1})
check("exact_existing",call,"EXISTING_ENTRY_RETURNED")
check("payload_conflict",lambda l:l.reconcile_existing("test",{"evidence_id":"x","value":2}),"EVIDENCE_ID_CONFLICT")
check("event_conflict",lambda l:l.reconcile_existing("other",{"evidence_id":"x","value":1}),"EVIDENCE_ID_CONFLICT")
assert not check("legacy_denied",call,"EXACT_LOOKUP_SCOPE_IDENTITY_REQUIRED",oidc=False).calls
assert not check("wrong_scope",lambda l:call(SupabaseHttpEvidenceLedger("wrong",l.client)),"EXACT_LOOKUP_SCOPE_IDENTITY_REQUIRED").calls
r=copy.deepcopy(original);r["lookup"]["derived_delivery"]={"invalid":True}
check("derived_delivery_rejected",call,"EXACT_PROJECTION_BINDING_MISMATCH",response=r)
r=copy.deepcopy(original);r["lookup"]["entry"]=None;r["lookup"]["status"]="NOT_FOUND_IN_VERIFIED_SNAPSHOT"
check("absent_not_retry",call,"DUPLICATE_UNRESOLVED",response=r)
r=copy.deepcopy(original);r["lookup"]["entry"]["scope_id"]="wrong"
check("row_scope_conflict",call,"EXACT_PROJECTION_ROW_MISMATCH",response=r)
assert all(c[0]=="GET" for x in cases for c in x["calls"])
print(json.dumps({"classification":"PUBLIC_LAB_ONLY","gateway_response_sha256":hashlib.sha256(raw).hexdigest(),"cases":cases,"post_calls":0,"owner_authority":None},indent=2,sort_keys=True))
