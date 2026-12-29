"""Prepare a VSA-informed request; DO NOT emit an in-toto attestation."""
import hashlib,json
from pathlib import Path
root=Path(__file__).resolve().parent
def load(f):
 b=(root/f).read_bytes();return json.loads(b),hashlib.sha256(b).hexdigest()
r,rsha=load("independent-verifier-request-r39.json")
t,tsha=load("transport-verifier-request-r40.json")
q=r["request"]; v=r["response_when_unbound"]["verification_result"]
assert t["received_sha256"]==rsha and t["request_sha256"]==r["request_sha256"]
assert t["owner_receipt_reference"]==q["receipt"] and t["verifier_result"]==v
assert v["status"]=="NOT_CONFIGURED" and not v["verified"] and not v["independent"] and q["authority_binding"] is None and t["owner_authority"] is None
out={"schema":"iris.research.vsa-informed-verifier-input/v1","classification":"PUBLIC_LAB_ONLY","potential_format":"https://slsa.dev/verification_summary/v1","document_is_attestation":False,"subject_candidates":[{"name":"independent-verifier-request-r39.json","digest":{"sha256":rsha}},{"name":q["source_reference"]["path"],"digest":{"sha256":q["source_reference"]["sha256"]}}],"source_git_blob_reference":q["source_reference"]["blob_sha"],"owner_receipt_reference":q["receipt"],"owner_action_sha256":q["action_sha256"],"request_sha256":r["request_sha256"],"transport_artifact_sha256":tsha,"transport_receipt_sha256":t["transport_receipt_sha256"],"evidence_input_reference_not_attestation":q["observation_sha256"],"verifier_identity":None,"signer_identity":None,"consumer_trust_binding":None,"verified_policy":None,"verification_summary":None,"iris_unbound_result":v,"workflow_status":q["recorded_workflow_status"],"signature_present":False,"production_authority":None,"promoted_to_completed_verified":False}
print(json.dumps(out,indent=2,sort_keys=True))
