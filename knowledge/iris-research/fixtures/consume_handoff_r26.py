"""R26 isolated downstream adapter. Use original local EvidenceLedger; HTTP
uses the real bounded client with an injected offline transport. No production
writes and no claim that R21's original owner was recovered.
Run with original pinned iris_core_runtime on PYTHONPATH; see GitBook R26.
"""
import hashlib,json,sys,tempfile
from pathlib import Path
from unittest.mock import patch
from iris_core_runtime.evidence import EvidenceLedger,canonical_json
from iris_core_runtime.security import exclusive_lock
from iris_core_runtime.supabase_http import SupabaseHttpEvidenceLedger

HANDOFF_PIN="470c959779f4ae43d91b68ddea2680ccb393bd98edef7378dd2b38db7cc0d7bf"
R21_PIN="9d19478b1e1f1239c199a066174c09d6196f03ba8a06b7853dac48f032aa795a"
def sha(data):return hashlib.sha256(data).hexdigest()
def pinned(path,pin):
    raw=path.read_bytes()
    if sha(raw)!=pin:raise ValueError("INPUT_PIN_MISMATCH")
    return json.loads(raw)

def observe_exact(bound_scope,target,verification,rows):
    """Caller binding from existing ledger factory, not untrusted row."""
    base={"scope_id":target["scope_id"],"evidence_id":target["evidence_id"],
          "event_type":target["event_type"],"payload_sha256":target["payload_sha256"],
          "effect_authorized":False}
    def result(status,entry_hash=None):
        return {**base,"status":status,"entry_hash":entry_hash}
    if bound_scope!=target["scope_id"]:return result("SCOPE_MISMATCH")
    if verification.get("valid") is not True:return result("OWNER_NOT_VERIFIED")
    matches=[r for r in rows if r.get("payload",{}).get("evidence_id")==target["evidence_id"]]
    if len(matches)!=1:return result("DUPLICATE_UNRESOLVED" if len(matches)==0 else "AMBIGUOUS_ENTRY")
    row=matches[0]
    if row.get("scope_id",bound_scope)!=bound_scope or row["event_type"]!=target["event_type"] or sha(canonical_json(row["payload"]))!=target["payload_sha256"]:
        return result("ENTRY_CONFLICT")
    return result("EXISTING_LAB_ENTRY_RETURNED",row["entry_hash"])

def local_full_read(ledger):
    # Existing private local implementation already verifies full history under lock.
    # Exposes no new production/gateway path and never calls append.
    with exclusive_lock(ledger.lock):
        rows,head,_=ledger._read_verify()
    return {"valid":True,"entries":len(rows),"head":head},rows

class OfflineReadTransport:
    def __init__(self,owner,scope):
        self.owner=owner;self.scope=scope;self.calls=[]
    def request(self,method,path,payload=None):
        self.calls.append((method,path))
        if method!="GET" or path!="/ledger/"+self.scope+"?limit=100":
            raise AssertionError("unexpected request")
        verification,rows=self.owner.read_snapshot(100)
        return {"scope_id":self.scope,"verification":verification,"entries":[{"scope_id":self.scope,**r} for r in rows]}

def run(directory,owner):
    h=pinned(directory/"composed-handoff-r25.json",HANDOFF_PIN)
    r21=pinned(directory/"ledger-append-r21.json",R21_PIN)["cases"]
    target=r21["old_id_outside_window"]
    assert h["classification"]=="PUBLIC_LAB_ONLY" and h["owner_authority"] is None
    before=sha(owner.path.read_bytes())
    client=OfflineReadTransport(owner,"fixture");remote=SupabaseHttpEvidenceLedger("fixture",client)
    v,bounded=remote.read_snapshot(100)
    unresolved=observe_exact("fixture",target,v,bounded)
    assert unresolved["status"]=="DUPLICATE_UNRESOLVED" and v["entries"]==101
    full,rows=local_full_read(owner)
    found=observe_exact("fixture",target,full,rows)
    assert found["status"]=="EXISTING_LAB_ENTRY_RETURNED"
    assert found["entry_hash"]!=r21["local_append"]["entry_hash"] # distinct independently seeded owner
    assert observe_exact("other",target,full,rows)["status"]=="SCOPE_MISMATCH"
    assert observe_exact("fixture",{**target,"event_type":"other"},full,rows)["status"]=="ENTRY_CONFLICT"
    assert observe_exact("fixture",{**target,"payload_sha256":"f"*64},full,rows)["status"]=="ENTRY_CONFLICT"
    assert observe_exact("fixture",target,{"valid":False},rows)["status"]=="OWNER_NOT_VERIFIED"
    out=[]
    for item in h["independent_next"]:
        action=item["next"];base={"stream":item["stream"],"scope":item["scope"],"source_pin":item["input"]}
        if action=="LOOKUP_EXISTING_OWNER_ENTRY":
            assert item["scope"]==target["scope_id"] and item["input"]==R21_PIN
            out.append({**base,"bounded_http":unresolved,"local_fixture_full":found})
        elif action=="REUSE_PRIOR_RECEIPT":
            assert item["input"]==R21_PIN and item["entry_hash"]==r21["local_retry"]["entry_hash"]
            out.append({**base,"status":"REUSED_PERSISTED_R21_RECEIPT","ref":item["entry_hash"],"owner_reverified":False})
        elif action=="REUSE_DERIVED_MANIFEST":
            out.append({**base,"status":"REUSED_PERSISTED_DERIVED_PIN","ref":item["manifest_pin"]})
        elif action=="OWNER_RECONCILE":
            out.append({**base,"status":"OWNER_RECONCILE_PENDING","effect_authorized":False,"reason":"NO_BOUND_EFFECT_RECEIPT_IN_INPUT"})
        elif action=="RETAIN_OBSERVATIONS_CONSUME_WITH_POLICY_ID":
            out.append({**base,"status":"OBSERVATIONS_RETAINED","observations":h["observations"]})
        else:
            out.append({**base,"status":"UNEXECUTED_APPLE","handoff_ref":HANDOFF_PIN})
    after=sha(owner.path.read_bytes());assert before==after
    return {"schema":"iris.research.downstream-handoff-consumption/v1","classification":"PUBLIC_LAB_ONLY",
      "input_handoff_sha256":HANDOFF_PIN,"r21_receipt_pin":R21_PIN,
      "owner_authority":None,"snapshot_task_key":None,
      "lab_owner":{"scope_id":"fixture","independently_seeded":True,"entries":full["entries"],"head":full["head"],
        "bytes_sha256_before":before,"bytes_sha256_after":after,"unchanged":True},
      "http_transport":"ACTUAL_CLIENT_OFFLINE_TRANSPORT","http_calls":client.calls,
      "append_calls_during_consumption":0,"dispatched":out,
      "new_assertions":{"old_id_http_window_unresolved":True,"local_full_old_id_recovered":True,
        "distinct_from_r21_owner":True,"scope_mismatch":True,"event_conflict":True,"payload_conflict":True,
        "unverified_owner":True,"owner_unchanged":True}}
def main(directory):
    # New fixture has same logical target but its own ledger identity/hash.
    # Seed once, then consume read-only. Persist fixture bytes separately.
    with tempfile.TemporaryDirectory() as root:
        owner=EvidenceLedger(Path(root)/"fixture")
        with patch("iris_core_runtime.evidence.time.strftime",return_value="2026-12-29T00:00:00Z"):
            owner.append("test",{"evidence_id":"x","value":1})
            for i in range(100):owner.append("filler",{"evidence_id":f"r26-filler-{i}"})
        d=run(directory,owner)
        (directory/"lab-owner-r26.jsonl").write_bytes(owner.path.read_bytes())
        # External input and output never share path.
        dst=directory/"downstream-handoff-r26.json"
        data=json.dumps(d,indent=2,ensure_ascii=False)+"\n"
        dst.write_text(data,encoding="utf-8");assert dst.read_text()==data
        print(data,end="")
if __name__=="__main__":main(Path(sys.argv[1] if len(sys.argv)>1 else "."))
