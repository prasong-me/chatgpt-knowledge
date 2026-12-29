"""Prepare an independent-verifier request from persisted public lab artifacts.
This does not call the tool, read/modify the owner, or authorize a verifier.
Usage: python compose_verifier_request_r39.py <original-runtime-source>
"""
import ast
import hashlib
import importlib.util
import json
import sys
from dataclasses import asdict
from pathlib import Path

root=Path(__file__).resolve().parent
source=Path(sys.argv[1])
def read(p):
    b=p.read_bytes()
    return json.loads(b),hashlib.sha256(b).hexdigest()
def canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def req(ok,reason):
    if not ok:raise ValueError(reason)
def pinned(path,expected):
    b=path.read_bytes();req(hashlib.sha256(b).hexdigest()==expected,"source_pin_mismatch")
    return b
meta,msha=read(root/"actions-metadata-run-r37.json")
handoff,hsha=read(root/"bounded-handoff-r36.json")
obs,osha=read(root/"separate-source-observation-r34.json")
contract,csha=read(root/"verification-contract-r34.json")
compose,bsha=read(root/"integration-composition-r38.json")
for x in (meta,handoff,obs,contract,compose):
    req(x["classification"]=="PUBLIC_LAB_ONLY","scope_mismatch")
fields=meta["output_fields"]
receipt=json.loads(fields["receipt"])
req(receipt==handoff["receipt_reference"]==obs["receipt_reference"],"receipt_binding")
req(fields["action_sha256"]==handoff["recorded_action_sha256"]==obs["action_sha256"],"action_binding")
req(meta["source_packet_sha256"]==hsha and handoff["pins"]["r34_observation_sha256"]==osha and contract["observation_sha256"]==osha and handoff["pins"]["r34_verification_contract_sha256"]==csha,"artifact_binding")
req(fields["workflow_status"]==contract["actual_existing_completion_status"]=="EXECUTED_UNVERIFIED" and fields["independent_verifier"]=="NOT_CONFIGURED","recorded_state_mismatch")
req(handoff["owner_authority"] is None and obs["production_authority"] is None and handoff["production_dispatch"] is False and contract["verified"] is False and contract["independent"] is False and compose["production_modified"] is False,"authority_mismatch")
# Instantiate source-pinned original dataclass and original unavailable adapter
# without importing or invoking any runtime or network client.
contracts=source/"continuity_kernel/contracts.py"
host=source/"continuity_kernel/host.py"
pinned(contracts,"e896d145d62bd786b753120f2343e031f0dc0421aa27c76e922c6ce0f9da0e76")
hb=pinned(host,"3319d54c604efef9f809cd92334f3c5aa6c7163c7423dd3448a09ea163f26f08")
spec=importlib.util.spec_from_file_location("original_ck_contracts_r39",contracts)
mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod;spec.loader.exec_module(mod)
tree=ast.parse(hb)
klass=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=="IndependentVerifierUnavailable")
ns={k:getattr(mod,k) for k in ("VerificationResult","WorkItem","ActionResult","ContextSnapshot")}
exec(compile(ast.Module(body=[klass],type_ignores=[]),str(host),"exec"),ns)
unavailable=asdict(ns["IndependentVerifierUnavailable"]().verify(None,None,None))
req(unavailable["status"]==fields["independent_verifier"] and unavailable["verified"] is False and unavailable["independent"] is False and unavailable["readback"] is None,"source_adapter_mismatch")
request={
 "schema":"iris-research-independent-verification-request-r39",
 "classification":"PUBLIC_LAB_ONLY",
 "receipt":receipt,
 "action_sha256":fields["action_sha256"],
 "source_reference":obs["selected_source"],
 "recorded_workflow_status":fields["workflow_status"],
 "recorded_verifier_status":fields["independent_verifier"],
 "observation_sha256":osha,
 "metadata_artifact_sha256":msha,
 "handoff_artifact_sha256":hsha,
 "integration_composition_sha256":bsha,
 "authority_binding":None,
 "requested_operation":"independent_owner_and_source_readback",
 "dispatch_performed":False,
}
result={
 "schema":"iris-research-independent-verifier-contract-r39",
 "request":request,
 "request_sha256":hashlib.sha256(canonical(request)).hexdigest(),
 "response_when_unbound":{
   "verification_result":unavailable,
   "workflow_status":fields["workflow_status"],
   "independent_verifier_call_performed":False,
   "owner_authority":None,
   "promoted_to_completed_verified":False,
 },
 "future_binding_inputs_not_provisioned":[
   "separately authorized verifier principal and server-side scope/read-only policy",
   "owner-sourced exact receipt/action and pinned source readback from that principal",
   "verifier result bound to request digest and independently authenticated source",
 ],
 "prior_owner_unchanged":True,
 "production_dispatch":False,
}
print(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True))
