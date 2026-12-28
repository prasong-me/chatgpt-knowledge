"""Threaded isolated contract model, not a durable owner implementation.
The effect producer uses its existing owner store; local TTL never authorizes an effect replay.
"""
from threading import Lock, Barrier
from concurrent.futures import ThreadPoolExecutor
from historical_lookup_r22 import digest
import json
class Reservations:
    def __init__(self,max_entries=100):
        self.rows={};self.lock=Lock();self.max_entries=max_entries
    def reserve(self,scope,key,request,now,ttl=30):
        if not scope or not key or ttl<=0:raise ValueError("INVALID_REQUEST")
        h=digest(request);ident=(scope,key)
        with self.lock:
            if ident in self.rows:
                row=self.rows[ident]
                if row["fingerprint"]!=h:return ("CONFLICT",None)
                if row["receipt"] is not None:return ("REUSE",row["receipt"])
                if now>=row["expires"]:return ("OWNER_RECONCILE",None)
                return ("IN_FLIGHT",None)
            if len(self.rows)>=self.max_entries:return ("CAPACITY_RECONCILE",None)
            self.rows[ident]={"fingerprint":h,"expires":now+ttl,"receipt":None}
            return ("RESERVED",None)
    def complete(self,scope,key,request,receipt):
        # Lab caller supplies owner-persisted receipt; no inferred owner authority.
        if not receipt:raise ValueError("INVALID_RECEIPT")
        with self.lock:
            row=self.rows[(scope,key)]
            if row["fingerprint"]!=digest(request):raise ValueError("CONFLICT")
            if row["receipt"] is not None and row["receipt"]!=receipt:raise ValueError("RECEIPT_CONFLICT")
            row["receipt"]=receipt
def run():
    s=Reservations();request={"operation":"fixture","payload":{"value":1}}
    barrier=Barrier(8)
    def caller(_):barrier.wait();return s.reserve("lab","key",request,0)[0]
    with ThreadPoolExecutor(max_workers=8) as pool:out=list(pool.map(caller,range(8)))
    assert out.count("RESERVED")==1 and out.count("IN_FLIGHT")==7
    assert s.reserve("lab","key",request,31)==("OWNER_RECONCILE",None)
    s.complete("lab","key",request,"lab-receipt-1")
    assert s.reserve("lab","key",request,31)==("REUSE","lab-receipt-1")
    assert s.reserve("lab","key",{"operation":"fixture","payload":{"value":2}},31)==("CONFLICT",None)
    assert s.reserve("other","key",request,0)==("RESERVED",None)
    s.complete("lab","key",request,"lab-receipt-1")
    try:s.complete("lab","key",request,"lab-receipt-2")
    except ValueError as e:assert str(e)=="RECEIPT_CONFLICT"
    else:raise AssertionError("changed receipt")
    cap=Reservations(1);cap.reserve("lab","a",request,0)
    assert cap.reserve("lab","b",request,31)==("CAPACITY_RECONCILE",None)
    return {"suite":"R24_EFFECT_RESERVATION_LAB","status":"PASS","threads":8,
            "cases":{"one_reservation":True,"seven_in_flight":True,"expired_in_doubt":"OWNER_RECONCILE",
              "completed_exact_retry_after_expiry":"REUSE","same_key_different_payload":"CONFLICT",
              "scope_separation":"RESERVED","repeat_completion":True,"different_receipt":"RECEIPT_CONFLICT",
              "capacity_no_silent_eviction":"CAPACITY_RECONCILE"}}
if __name__=="__main__":print(json.dumps(run(),indent=2))
