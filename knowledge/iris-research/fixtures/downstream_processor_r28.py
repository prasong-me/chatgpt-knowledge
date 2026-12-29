"""Research: independent processing of delivered R26 bytes using R27 receipt.
Use existing facts and return next-stage data, not re-run earlier work.
"""
import hashlib,json,pathlib,sys,os,tempfile
from concurrent.futures import ThreadPoolExecutor
P=pathlib.Path
R26="845742edfd36f48a0f02909b057f193fdfc52680f84e8927bc08607e0b4ec6f6"
R27="de429a141557d26572fa634377614e942f2a9657c09e70a327e612fa4c7e7b3f"
def digest(b): return hashlib.sha256(b).hexdigest()
def encode(v): return (json.dumps(v,sort_keys=True,indent=2)+"\n").encode()
def pinned(path,sha):
 b=path.read_bytes()
 if digest(b)!=sha: raise ValueError("UPSTREAM_CHANGED")
 return json.loads(b)
def one(s,observed):
 name=s["stream"]
 if name=="transport_policy_lab":
  obs=s["observations"]
  work={"policy_transitions":[{"from":a["policy"]["sha256"],"to":b["policy"]["sha256"],"before":a["outcome"],"after":b["outcome"],"observation_ids":[a["id"],b["id"]]} for a,b in zip(obs,obs[1:])],"next_input":"policy_specific_receipt_selection"}
 elif name=="append_fixture":
  work={"receipt_reference":{"ref":s["ref"],"pin":s["source_pin"],"owner_reverified":s["owner_reverified"]},"next_input":"consumer_receipt_reference"}
 elif name=="append_fixture_old_id":
  local=s["local_fixture_full"]; remote=s["bounded_http"]
  work={"scoped_locator":{"scope":local["scope_id"],"evidence_id":local["evidence_id"],"event_type":local["event_type"],"payload_sha256":local["payload_sha256"]},"local_candidate_entry":local["entry_hash"],"remote_lookup_state":remote["status"],"next_input":"owner_exact_read_candidate"}
 elif name=="frontier_lab":
  work={"manifest_ref":{"sha256":s["ref"],"source_pin":s["source_pin"],"scope":s["scope"]},"next_input":"incremental_delta_candidate"}
 elif name=="reservation_lab":
  work={"reconcile_request":{"scope":s["scope"],"source_pin":s["source_pin"],"required":"bound_effect_receipt"},"next_input":"owner_reconciliation","effect_authorized":False}
 elif name=="apple_parity":
  work={"parity_input":{"corpus_sha256":s["source_pin"],"handoff_ref":s["handoff_ref"]},"next_input":"native_task_candidate","apple_executed":False}
 else: raise ValueError("UNKNOWN_STREAM")
 core={"schema":"iris.research.stream-output/v1","stream":name,"scope":s["scope"],
       "input_stream_sha256":digest(encode(s)),"delivery_observation_sha256":digest(encode(observed)),
       "computation_status":"LOCAL_DERIVATION_FINISHED","owner_authority":None,"work":work}
 return {**core,"result_id":"r28:"+digest(encode(core))}
def run(r26,r27):
 h=pinned(r26,R26); r=pinned(r27,R27)
 ack=r["recovered_observation"]; receipt=r["recipient_receipt"]
 if (ack["state"]!="LOCAL_DELIVERY_CONFIRMED_BY_BOUND_READBACK" or ack["delivery_id"]!=receipt["delivery_id"]
  or ack["input_downstream_sha256"]!=R26 or r["recipient_bytes_sha256"]!=R26 or ack["recipient_receipt_sha256"]!=digest(encode(receipt))
  or ack["owner_authority"] is not None or r["production_delivery"] is not None): raise ValueError("INVALID_INPUT_BINDING")
 with ThreadPoolExecutor(max_workers=6) as pool:
  outputs=list(pool.map(lambda s:one(s,ack),h["dispatched"]))
 if len({x["result_id"] for x in outputs})!=6: raise ValueError("STREAM_ID_COLLISION")
 return {"schema":"iris.research.downstream-processed/v1","classification":"PUBLIC_LAB_ONLY",
  "input_handoff_sha256":R26,"input_recovery_sha256":R27,"delivery_observation":ack,"owner_authority":None,
  "outputs":outputs}
if __name__=="__main__":
 result=run(P(sys.argv[1]),P(sys.argv[2]))
 print(encode(result).decode(),end="")
