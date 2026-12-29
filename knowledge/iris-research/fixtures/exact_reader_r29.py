"""Candidate consumer of exact projection response. Expects existing authenticated client.
No fallback POST, no scope conversion, and no owner write.
"""
from urllib.parse import quote, urlencode
import json, re, hashlib, sys
from pathlib import Path
from iris_core_runtime.supabase_http import SupabaseHttpEvidenceLedger
from iris_core_runtime.errors import RuntimeGuardError
def exact_read(ledger: SupabaseHttpEvidenceLedger, evidence_id: str):
    if not isinstance(evidence_id,str) or not evidence_id or len(evidence_id)>160:
        raise RuntimeGuardError("EVIDENCE_ID_REQUIRED")
    result=ledger.client.request("GET",ledger.path+"?"+urlencode({"evidence_id":evidence_id}))
    v=result.get("verification",{}); l=result.get("lookup",{}); row=l.get("entry")
    if (result.get("scope_id")!=ledger.scope_id or result.get("complete_snapshot") is not True or
        v.get("valid") is not True or type(v.get("entries")) is not int or v["entries"]<0 or
        not re.fullmatch(r"[0-9a-f]{64}",str(v.get("head"))) or l.get("evidence_id")!=evidence_id or l.get("derived_delivery") is not None):
        raise RuntimeGuardError("EXACT_PROJECTION_BINDING_MISMATCH")
    if l.get("status")=="NOT_FOUND_IN_VERIFIED_SNAPSHOT" and row is None:
        return {"status":l["status"],"verification":v,"entry":None}
    if (l.get("status")!="FOUND_IN_VERIFIED_SCOPE" or not isinstance(row,dict) or
        v["entries"]<1 or row.get("scope_id")!=ledger.scope_id or row.get("payload",{}).get("evidence_id")!=evidence_id or
        not re.fullmatch(r"[0-9a-f]{64}",str(row.get("entry_hash")))):
        raise RuntimeGuardError("EXACT_PROJECTION_ROW_MISMATCH")
    return {"status":l["status"],"verification":v,"entry":row}
if __name__=="__main__":
    # Consume actual response produced by patched handler lab, not a fake network success.
    src=Path(sys.argv[1]).read_bytes(); payload=json.loads(src)["exact_readback"]
    class OfflineTransport:
        def __init__(self): self.calls=[]
        def request(self,method,path):
            self.calls.append([method,path])
            if path!="/ledger/github-actions-runtime?evidence_id=x" or method!="GET":
                raise RuntimeGuardError("LAB_CALL_MISMATCH")
            return payload
    tr=OfflineTransport()
    result=exact_read(SupabaseHttpEvidenceLedger("github-actions-runtime",tr),"x")
    assert result["entry"]["entry_hash"]=="40cf40c97f3178c9bf7fc34e4f5026f275ae8a7c5c5421a62e6d24ab0fd930a1"
    print(json.dumps({"classification":"PUBLIC_LAB_ONLY","actual_gateway_test_output_sha256":hashlib.sha256(src).hexdigest(),"calls":tr.calls,"result":result,"remote_owner_authority":None},indent=2,sort_keys=True))
