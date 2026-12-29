"""Read previously persisted R40 delivery and map a retry reference, no dispatch."""
import ast,hashlib,json,sys
from pathlib import Path
root=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def read(path):
 b=path.read_bytes();return json.loads(b),sha(b)
def need(value,reason):
 if not value:raise ValueError(reason)
def encode(v):return (json.dumps(v,sort_keys=True,indent=2)+"\n").encode()

adapter=Path(sys.argv[1]); recipient=Path(sys.argv[2])
raw=adapter.read_bytes()
need(sha(raw)=="dfa091483388e5e0793c81863f538e3d14a783eb2d4e46dbb75a9a3b91f8b320","adapter_pin_mismatch")
tree=ast.parse(raw)
scope=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(k,ast.Name) and k.id=="SCOPE" for k in n.targets))
need(any(isinstance(n,ast.FunctionDef) and n.name=="read_owner" for n in tree.body),"recipient_route_missing")
r,rsha=read(root/"transport-verifier-request-r40.json")
x,xsha=read(root/"independent-verifier-request-r39.json")
v,vsha=read(root/"vsa-informed-input-r40.json")
stored,storedsha=read(recipient/"received-handoff.json")
rr,rrsha=read(recipient/"recipient-receipt.json")
need(rsha=="6e8363660c0e7055aa869690c36c2d07c7724db292b1e45c311afd6ff0729ace","r40_pin_mismatch")
need(xsha==r["received_sha256"]==storedsha==rr["input_downstream_sha256"] and stored==x,"recipient_payload_mismatch")
need(rr==r["transport_receipt"] and rrsha==r["transport_receipt_sha256"]==r["sender_observation"]["recipient_receipt_sha256"],"receipt_mismatch")
need(rr["delivery_id"]==r["delivery_id"] and rr["status"]=="RECEIVED_EXACT_BYTES_LOCAL" and rr["owner_authority"] is None,"transport_state_mismatch")
need(x["request_sha256"]==r["request_sha256"]==v["request_sha256"] and v["transport_artifact_sha256"]==rsha and v["transport_receipt_sha256"]==rrsha,"request_binding_mismatch")
need(r["owner_receipt_reference"]==x["request"]["receipt"]==v["owner_receipt_reference"],"owner_reference_mismatch")
need(r["verifier_result"]==v["iris_unbound_result"]==x["response_when_unbound"]["verification_result"] and v["document_is_attestation"] is False and v["signature_present"] is False and v["consumer_trust_binding"] is None,"verifier_state_mismatch")
out={"classification":"PUBLIC_LAB_ONLY","schema":"iris-research-received-routing-r41","actual_recipient_receipt_sha256":rrsha,"actual_received_sha256":storedsha,"actual_received_bytes":len((recipient/"received-handoff.json").read_bytes()),"delivery_id":rr["delivery_id"],"source_artifact_sha256":rsha,"vsa_input_sha256":vsha,"retry_reference":{"receipt":r["owner_receipt_reference"],"expected_action_sha256":x["request"]["action_sha256"],"request_sha256":r["request_sha256"]},"routing":{"pathway":"continuity_kernel/runtime/actions_adapter.py::read_owner","source_sha256":sha(raw),"owner_scope":scope,"received_scope":r["owner_receipt_reference"]["scope_id"],"scope_matches":scope==r["owner_receipt_reference"]["scope_id"],"status":"UNBOUND_SCOPE_MISMATCH" if scope!=r["owner_receipt_reference"]["scope_id"] else "MATCHED_SCOPE_AUTHORITY_UNBOUND","authority":None,"dispatch_input":None,"dispatch_performed":False},"local_transport":"EXACT_RECEIPT_AND_STORED_BYTES_MATCH","local_resend_required":False,"remote_delivery_proven":False,"verification_result":r["verifier_result"],"workflow_status":v["workflow_status"],"promoted_to_completed_verified":False,"owner_invoked":False}
print(encode(out).decode(),end="")
