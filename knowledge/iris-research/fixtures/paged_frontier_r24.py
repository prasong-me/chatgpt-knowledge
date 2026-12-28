"""Derived cursor continuation; requires external pins, not self-authorizing.
Hashes use R22 synthetic canonical JSON profile. No owner mutation.
"""
from historical_lookup_r22 import digest, core, build_manifest
from copy import deepcopy
import json

def start(previous, pin, target):
    if digest(previous)!=pin: raise ValueError("PREFIX_PIN")
    if previous["scope_id"]!=target["scope_id"]: raise ValueError("SCOPE")
    if previous["count"]>target["count"] or previous["anchor_id"]>target["anchor_id"]: raise ValueError("TARGET_BEHIND")
    cursor={"manifest":deepcopy(previous),"prefix_pin":pin,"target":deepcopy(target),"complete":False}
    return settle(cursor)

def settle(cursor):
    m,t=cursor["manifest"],cursor["target"]
    if m["count"]>t["count"] or m["anchor_id"]>t["anchor_id"]: raise ValueError("TARGET_EXCEEDED")
    cursor["complete"]=all(m[k]==t[k] for k in ("scope_id","anchor_id","count","head_hash"))
    if not cursor["complete"] and (m["count"]==t["count"] or m["anchor_id"]==t["anchor_id"]):
        raise ValueError("TARGET_MISMATCH")
    return cursor

def apply_page(cursor, trusted_pin, page, bound=1000):
    if digest(cursor)!=trusted_pin: raise ValueError("CURSOR_PIN")
    if cursor["complete"] or not 0<len(page)<=bound: raise ValueError("PAGE_LENGTH_OR_COMPLETE")
    # Stage a copy. A bad row after a good row must not advance durable cursor.
    next_cursor=deepcopy(cursor);m=next_cursor["manifest"];t=next_cursor["target"]
    for row in page:
        eid=row["payload"].get("evidence_id")
        if row["scope_id"]!=m["scope_id"]: raise ValueError("SCOPE")
        if type(row["id"]) is not int or not m["anchor_id"]<row["id"]<=t["anchor_id"]:raise ValueError("ORDER")
        if not isinstance(eid,str) or not eid or eid in m["members"]:raise ValueError("DUPLICATE_OR_INVALID_ID")
        if row["prev_hash"]!=m["head_hash"] or digest(core(row))!=row["entry_hash"]:raise ValueError("CHAIN")
        m["anchor_id"],m["head_hash"]=row["id"],row["entry_hash"];m["count"]+=1
        m["members"][eid]={"id":row["id"],"entry_hash":row["entry_hash"]}
    return settle(next_cursor)

def run():
    rows=[];head="0"*64
    for i in range(1,1251):
        r=dict(scope_id="lab",id=i*2,ts="2026-12-29T00:00:00Z",event_type="fixture",
               prev_hash=head,payload={"evidence_id":f"ev-{i}","value":i})
        r["entry_hash"]=digest(core(r));head=r["entry_hash"];rows.append(r)
    prefix=build_manifest(rows[:100],"lab",200,100,rows[99]["entry_hash"])
    target=dict(scope_id="lab",anchor_id=2500,count=1250,head_hash=head)
    cursor=start(prefix,digest(prefix),target);pin=digest(cursor)
    cases={}
    def reject(name,c,p,page,expected):
        before=digest(c)
        try:apply_page(c,p,page)
        except ValueError as e:assert str(e)==expected,(name,e);cases[name]=str(e)
        else:raise AssertionError(name)
        assert digest(c)==before
    pages=[rows[100:400],rows[400:650],rows[650:1050],rows[1050:]]
    reject("missing_page",cursor,pin,pages[1],"CHAIN")
    reject("empty_page",cursor,pin,[],"PAGE_LENGTH_OR_COMPLETE")
    reject("over_page_bound",cursor,pin,rows[100:1101],"PAGE_LENGTH_OR_COMPLETE")
    broken=deepcopy(pages[0]);broken[1]["entry_hash"]="f"*64
    reject("late_bad_row_atomic_rollback",cursor,pin,broken,"CHAIN")
    cursor=apply_page(cursor,pin,pages[0]);pin=digest(cursor)
    assert not cursor["complete"];cases["partial_not_complete"]=True
    saved=json.dumps(cursor);cursor=json.loads(saved);assert digest(cursor)==pin
    cases["resume_serialized_cursor"]=True
    forged=deepcopy(cursor);forged["manifest"]["count"]+=1
    reject("rewritten_resume",forged,pin,pages[1],"CURSOR_PIN")
    reject("duplicate_page",cursor,pin,pages[0],"ORDER")
    reject("reordered_page",cursor,pin,pages[2],"CHAIN")
    for p in pages[1:]:
        cursor=apply_page(cursor,pin,p);pin=digest(cursor)
    assert cursor["complete"] and cursor["manifest"]==build_manifest(rows,"lab",2500,1250,head)
    cases["final_equals_full_manifest"]=True
    reject("already_complete",cursor,pin,pages[-1],"PAGE_LENGTH_OR_COMPLETE")
    return {"suite":"R24_PAGED_FRONTIER_LAB","status":"PASS","prefix":100,"suffix":1150,"pages":[len(p) for p in pages],
            "final_lab_manifest_pin":digest(cursor["manifest"]),"cases":cases}
if __name__=="__main__":print(json.dumps(run(),indent=2))
