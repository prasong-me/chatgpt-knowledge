"""Research example: derived membership index after a complete verified owner prefix.
A bare high-water id and head hash never prove membership of an older row.
No new owner storage. Pin provenance is external; this lab pins a generated manifest.
"""
import hashlib,json
from copy import deepcopy
def encode(x):
    return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()
def digest(x):return hashlib.sha256(encode(x)).hexdigest()
def core(row):return {k:row[k] for k in ("ts","event_type","prev_hash","payload")}
def build_manifest(rows, scope, anchor_id, expected_count, expected_head):
    members={};prev="0"*64;last=0
    for row in rows:
        eid=row["payload"]["evidence_id"]
        if (row["scope_id"]!=scope or not last<row["id"]<=anchor_id or eid in members
            or row["prev_hash"]!=prev or digest(core(row))!=row["entry_hash"]):
            raise ValueError("OWNER_CHAIN_MISMATCH")
        members[eid]={"id":row["id"],"entry_hash":row["entry_hash"]}
        prev=row["entry_hash"];last=row["id"]
    if (len(members),prev,last)!=(expected_count,expected_head,anchor_id):
        raise ValueError("OWNER_PREFIX_INCOMPLETE")
    return {"scope_id":scope,"anchor_id":anchor_id,"count":expected_count,
            "head_hash":expected_head,"members":members}
def lookup(row,scope,eid,manifest=None,pin=None):
    if not row:return "NOT_FOUND"
    if row.get("scope_id")!=scope or row["payload"].get("evidence_id")!=eid:
        return "ROW_IDENTITY_MISMATCH"
    if digest(core(row))!=row["entry_hash"]:return "ROW_HASH_MISMATCH"
    if manifest is None or pin is None:return "SELF_HASH_VALID_PREFIX_UNPROVEN"
    if digest(manifest)!=pin:return "MEMBERSHIP_PIN_MISMATCH"
    if manifest["scope_id"]!=scope:return "FRONTIER_SCOPE_MISMATCH"
    if row["id"]>manifest["anchor_id"]:return "ABOVE_FRONTIER"
    if manifest["members"].get(eid)!={"id":row["id"],"entry_hash":row["entry_hash"]}:
        return "MEMBERSHIP_MISMATCH"
    return "VERIFIED_PREFIX_MEMBER"
def run():
    rows=[];prev="0"*64
    for i in range(1,131):
        # Non-contiguous IDs are valid across separate scopes.
        row={"scope_id":"lab-a","id":i*2,"ts":"2026-12-29T00:00:00Z",
             "event_type":"fixture","prev_hash":prev,"payload":{"evidence_id":f"ev-{i}","value":i}}
        row["entry_hash"]=digest(core(row));prev=row["entry_hash"];rows.append(row)
    manifest=build_manifest(rows,"lab-a",260,130,prev)
    pin=digest(manifest) # trust only in generated lab; persist independently in real design
    old=rows[0];forged=deepcopy(old);forged["payload"]["value"]=999;forged["entry_hash"]=digest(core(forged))
    tampered_manifest=deepcopy(manifest);tampered_manifest["members"]["ev-1"]["entry_hash"]=forged["entry_hash"]
    corrupted=deepcopy(old);corrupted["payload"]["value"]=888
    wrong=deepcopy(old);wrong["scope_id"]="lab-b"
    above=deepcopy(rows[-1]);above["id"]=262;above["payload"]["evidence_id"]="ev-131";above["entry_hash"]=digest(core(above))
    cases={
      "old_outside_snapshot_window":not any(r["payload"]["evidence_id"]=="ev-1" for r in rows[-100:]),
      "exact_old_member":lookup(old,"lab-a","ev-1",manifest,pin),
      "no_member_proof":lookup(old,"lab-a","ev-1"),
      "rehashed_old_row":lookup(forged,"lab-a","ev-1",manifest,pin),
      "rewritten_index":lookup(forged,"lab-a","ev-1",tampered_manifest,pin),
      "corrupt_row":lookup(corrupted,"lab-a","ev-1",manifest,pin),
      "wrong_scope":lookup(wrong,"lab-a","ev-1",manifest,pin),
      "above_frontier":lookup(above,"lab-a","ev-131",manifest,pin)}
    assert cases=={"old_outside_snapshot_window":True,"exact_old_member":"VERIFIED_PREFIX_MEMBER",
      "no_member_proof":"SELF_HASH_VALID_PREFIX_UNPROVEN","rehashed_old_row":"MEMBERSHIP_MISMATCH",
      "rewritten_index":"MEMBERSHIP_PIN_MISMATCH","corrupt_row":"ROW_HASH_MISMATCH",
      "wrong_scope":"ROW_IDENTITY_MISMATCH","above_frontier":"ABOVE_FRONTIER"},cases
    try:build_manifest(rows[:-1],"lab-a",260,130,prev)
    except ValueError:cases["partial_prefix"]="REJECTED"
    else:raise AssertionError("partial prefix accepted")
    return {"suite":"R22_MEMBERSHIP_LAB","status":"PASS","rows":130,
        "head_hash":prev,"lab_manifest_pin":pin,"cases":cases}
if __name__=="__main__":print(json.dumps(run(),indent=2))
