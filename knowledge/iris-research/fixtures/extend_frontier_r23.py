"""R23 lab extension of the R22 independently pinned complete prefix.
Requires trusted previous pin and independently obtained expected owner anchor.
No owner write. Prefix membership remains a derived cache, not a new ledger.
"""
from historical_lookup_r22 import digest,core,build_manifest,lookup
from copy import deepcopy
import json

def extend(previous,pin,suffix,expected):
    if digest(previous)!=pin: raise ValueError("PIN_MISMATCH")
    if previous["scope_id"]!=expected["scope_id"]:raise ValueError("SCOPE_MISMATCH")
    if previous["count"]+len(suffix)!=expected["count"]:raise ValueError("COUNT_MISMATCH")
    new=deepcopy(previous);last=new["anchor_id"];head=new["head_hash"]
    for row in suffix:
        eid=row["payload"].get("evidence_id")
        if row["scope_id"]!=new["scope_id"]:raise ValueError("SCOPE_MISMATCH")
        if type(row["id"]) is not int or not last<row["id"]<=expected["anchor_id"]:raise ValueError("ORDER")
        if not isinstance(eid,str) or not eid:raise ValueError("INVALID_ID")
        if eid in new["members"]:raise ValueError("DUPLICATE_ID")
        if row["prev_hash"]!=head or digest(core(row))!=row["entry_hash"]:raise ValueError("CHAIN")
        head=row["entry_hash"];last=row["id"]
        new["members"][eid]={"id":last,"entry_hash":head}
    if (last,head)!=(expected["anchor_id"],expected["head_hash"]):raise ValueError("ANCHOR_MISMATCH")
    new.update(anchor_id=last,head_hash=head,count=expected["count"])
    return new

def fixture():
    rows=[];head="0"*64
    for i in range(1,141):
        r=dict(scope_id="lab-a",id=i*3,ts="2026-12-29T00:00:00Z",event_type="fixture",
               prev_hash=head,payload={"evidence_id":f"ev-{i}","value":i})
        r["entry_hash"]=digest(core(r));head=r["entry_hash"];rows.append(r)
    prefix=build_manifest(rows[:130],"lab-a",390,130,rows[129]["entry_hash"])
    pin=digest(prefix);suffix=rows[130:]
    anchor=dict(scope_id="lab-a",count=140,anchor_id=420,head_hash=head)
    new=extend(prefix,pin,suffix,anchor);new_pin=digest(new)
    full=build_manifest(rows,"lab-a",420,140,head)
    assert new==full and digest(prefix)==pin
    assert lookup(rows[0],"lab-a","ev-1",new,new_pin)=="VERIFIED_PREFIX_MEMBER"
    assert extend(new,new_pin,[],anchor)==new
    results={"suffix_equals_full":True,"old_member_preserved":True,"empty_exact_anchor":True}
    def reject(name,p,s,a,expected,pin_value=pin):
        try:extend(p,pin_value,s,a)
        except ValueError as e:assert str(e)==expected,(name,e);results[name]=str(e)
        else:raise AssertionError(name)
    reject("missing_suffix",prefix,suffix[:-1],anchor,"COUNT_MISMATCH")
    reject("bad_scope",prefix,suffix,{**anchor,"scope_id":"lab-b"},"SCOPE_MISMATCH")
    reject("empty_wrong_anchor",new,[],{**anchor,"anchor_id":421},"ANCHOR_MISMATCH",new_pin)
    forged=deepcopy(prefix);forged["members"]["ev-1"]["entry_hash"]="f"*64
    reject("rewritten_prefix_index",forged,suffix,anchor,"PIN_MISMATCH")
    wrong=deepcopy(suffix);wrong[0]["payload"]["evidence_id"]="ev-1";wrong[0]["entry_hash"]=digest(core(wrong[0]))
    reject("cross_boundary_duplicate",prefix,wrong,anchor,"DUPLICATE_ID")
    wrong=deepcopy(suffix);wrong[0]["prev_hash"]="f"*64;wrong[0]["entry_hash"]=digest(core(wrong[0]))
    reject("broken_predecessor",prefix,wrong,anchor,"CHAIN")
    reject("bad_head",prefix,suffix,{**anchor,"head_hash":"f"*64},"ANCHOR_MISMATCH")
    reject("reordered",prefix,[suffix[1],suffix[0],*suffix[2:]],anchor,"CHAIN")
    return {"suite":"R23_FRONTIER_EXTENSION_LAB","status":"PASS","prior_count":130,
            "new_count":140,"suffix_checked":10,"prior_pin":pin,"new_lab_pin":new_pin,"cases":results}
if __name__=="__main__": print(json.dumps(fixture(),indent=2))
