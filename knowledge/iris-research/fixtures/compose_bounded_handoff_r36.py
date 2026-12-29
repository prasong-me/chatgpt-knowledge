"""Compose the next reader/verifier handoff from existing public lab artifacts.
Not a dispatcher, owner, verifier or authority. Run from the fixture directory.
"""
import hashlib, json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
def load(name):
    raw = (ROOT / name).read_bytes()
    return json.loads(raw), hashlib.sha256(raw).hexdigest()
def digest(name):
    return hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
def require(c, msg):
    if not c: raise ValueError(msg)

def compose():
    owner, owner_sha = load("owner-reference-readback-r34.json")
    obs, obs_sha = load("separate-source-observation-r34.json")
    contract, contract_sha = load("verification-contract-r34.json")
    client, client_sha = load("iris-derived-continuation-r33.json")
    r36, r36_sha = load("client-state-run-r36.json")
    r32, r32_sha = load("resume-continuation-r32.json")
    require(all(x["classification"]=="PUBLIC_LAB_ONLY" for x in (owner,obs,contract,client,r36,r32)), "wrong research scope")
    ref = owner["owner_readback"]
    require(owner["derived_sha256"] == client_sha and client["receipt_reference"] == ref["receipt"], "owner reference mismatch")
    require(ref["action_sha256"] == client["recorded_action_sha256"], "action mismatch")
    require(contract["observation_sha256"] == obs_sha and contract["owner_unchanged"] is True, "observation mismatch")
    require(contract["actual_existing_completion_status"] == ref["workflow_status"] == "EXECUTED_UNVERIFIED" and contract["verified"] is False and contract["independent"] is False, "state mismatch")
    require(r36["input_sha256"]==owner["source_result_sha256"] and r36["expected_output_sha256"]==client_sha and r36["pass"]==r36["total"]==8, "client parity failed")
    # Do not republish earlier selected paths as a new operation: that work has a receipt already.
    packet = {
        "schema":"iris-bounded-research-handoff-r36",
        "classification":"PUBLIC_LAB_ONLY",
        "receipt_reference":{k:ref["receipt"][k] for k in ("scope_id","work_id","sequence","entry_hash")},
        "recorded_action_sha256":ref["action_sha256"],
        "workflow_status":ref["workflow_status"],
        "owner_authority":None,
        "production_dispatch":False,
        "next_recipient":"existing-independent-verifier-interface",
        "next_action":"bind_authorized_verifier_identity_and_owner_readback",
        "next_dispatch_input":None,
        "pins":{
           "r32_selected_input_sha256":r32_sha,
           "r33_input_sha256":owner["source_result_sha256"],
           "r33_derived_output_sha256":client_sha,
           "r34_owner_readback_sha256":owner_sha,
           "r34_observation_sha256":obs_sha,
           "r34_verification_contract_sha256":contract_sha,
           "r35_patch_sha256":digest("actions-selected-paths-r35.patch"),
           "r36_client_state_sha256":r36_sha,
        }
    }
    encoded = json.dumps(packet,sort_keys=True,separators=(",",":"))
    require(len(encoded.encode("utf-16-le")) < 1024*1024, "job output too large")
    return encoded

if __name__=="__main__":
    print(compose())
