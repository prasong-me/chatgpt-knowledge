"""Isolated file transport research. Consumes R26 unchanged; no network/owner writes."""
import hashlib, json, os, pathlib, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
P=pathlib.Path
HANDOFF_PIN="845742edfd36f48a0f02909b057f193fdfc52680f84e8927bc08607e0b4ec6f6"
OWNER_PIN="3a3cd302c38ff3a21dfc354cc55fa008296287512922da990664627395d02c25"
DELIVERY_ID="lab-r27-handoff-001"
def sha(x): return hashlib.sha256(x).hexdigest()
def encode(x): return (json.dumps(x,sort_keys=True,indent=2)+"\n").encode()
def publish(path, data):
    """Publish immutable record on one filesystem; exact repeat reuses bytes."""
    fd,tmp=tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(data); f.flush(); os.fsync(f.fileno())
        try: os.link(tmp,path)
        except FileExistsError:
            if path.read_bytes()!=data: raise ValueError("IDENTITY_CONFLICT")
        finally:
            os.unlink(tmp)
        dirfd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
        try: os.fsync(dirfd)
        finally: os.close(dirfd)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)
def packet(handoff):
    raw=handoff.read_bytes()
    if sha(raw)!=HANDOFF_PIN: raise ValueError("HANDOFF_PIN_MISMATCH")
    return {"schema":"iris.research.delivery-packet/v1","classification":"PUBLIC_LAB_ONLY",
            "delivery_id":DELIVERY_ID,"input_downstream_sha256":sha(raw),
            "recipient":"isolated-file-recipient","byte_count":len(raw)}
def accept(handoff, dest, req):
    # Receiver computes hash from the actual delivered bytes, not arbitrary response text.
    if packet(handoff)!=req: raise ValueError("PACKET_MISMATCH")
    payload=handoff.read_bytes()
    if sha(payload)!=req["input_downstream_sha256"]: raise ValueError("PAYLOAD_CHANGED")
    publish(dest/"received-handoff.json",payload)
    receipt={**req,"schema":"iris.research.recipient-receipt/v1","status":"RECEIVED_EXACT_BYTES_LOCAL",
             "owner_authority":None}
    publish(dest/"recipient-receipt.json",encode(receipt))
    return receipt
def observe(req, dest, observed):
    rpath=dest/"recipient-receipt.json"
    if not rpath.exists(): return None
    raw=rpath.read_bytes()
    received=(dest/"received-handoff.json").read_bytes()
    if sha(received)!=req["input_downstream_sha256"] or len(received)!=req["byte_count"]: raise ValueError("RECEIVED_BYTES_MISMATCH")
    expected={**req,"schema":"iris.research.recipient-receipt/v1","status":"RECEIVED_EXACT_BYTES_LOCAL","owner_authority":None}
    if raw!=encode(expected): raise ValueError("UNBOUND_RECIPIENT_RECEIPT")
    result={**req,"schema":"iris.research.delivery-observation/v1",
            "state":"LOCAL_DELIVERY_CONFIRMED_BY_BOUND_READBACK",
            "recipient_receipt_sha256":sha(raw),"owner_authority":None,"snapshot_task_key":None}
    publish(observed/"confirmed.json",encode(result))
    return result
def historical(owner, handoff, scope, evidence_id):
    raw=owner.read_bytes()
    if sha(raw)!=OWNER_PIN or sha(handoff.read_bytes())!=HANDOFF_PIN: raise ValueError("SOURCE_PIN_MISMATCH")
    prior=json.loads(handoff.read_bytes())
    # Scope belongs to the independently pinned R26 owner file, not each row.
    if scope!=prior["lab_owner"]["scope_id"]: raise ValueError("SCOPE_MISMATCH")
    stream=next(x for x in prior["dispatched"] if x["stream"]=="append_fixture_old_id")
    bound=stream["local_fixture_full"]
    if evidence_id!=bound["evidence_id"]: raise ValueError("NO_PRIOR_BINDING")
    recs=[json.loads(line) for line in raw.splitlines()]
    matched=[r for r in recs if r["payload"].get("evidence_id")==evidence_id]
    if len(matched)!=1 or matched[0]["entry_hash"]!=bound["entry_hash"] or matched[0]["event_type"]!=bound["event_type"]:
        raise ValueError("HISTORICAL_BINDING_MISMATCH")
    return {"status":"EXISTING_PINNED_LAB_ENTRY","scope_id":scope,"evidence_id":evidence_id,
            "entry_hash":matched[0]["entry_hash"],"owner_file_sha256":sha(raw),"rows":len(recs)}
def run(src, out):
    handoff=src/"downstream-handoff-r26.json"; owner=src/"lab-owner-r26.jsonl"
    req=packet(handoff)
    out.mkdir(exist_ok=True); receiver=out/"receiver"; sender=out/"sender"
    receiver.mkdir(); sender.mkdir()
    prior={**req,"schema":"iris.research.delivery-observation/v1","state":"PERSISTED_ACK_UNKNOWN","owner_authority":None,"snapshot_task_key":None}
    publish(sender/"pending.json",encode(prior))
    assert observe(req,receiver,sender) is None
    # Actual independent process exits after durable write before returning an ACK.
    child=subprocess.run([sys.executable,__file__,"--child",str(handoff),str(receiver)],capture_output=True)
    assert child.returncode==19 and not child.stdout
    assert not (sender/"confirmed.json").exists()
    confirmed=observe(req,receiver,sender)
    assert confirmed and (sender/"pending.json").read_bytes()==encode(prior)
    receipt=receiver/"recipient-receipt.json"; before=sha(receipt.read_bytes())
    with ThreadPoolExecutor(max_workers=4) as pool:
        repeats=list(pool.map(lambda _:accept(handoff,receiver,req),range(8)))
    assert len(set(encode(x) for x in repeats))==1 and sha(receipt.read_bytes())==before
    assert observe(req,receiver,sender)==confirmed
    try: observe({**req,"delivery_id":"unrelated"},receiver,sender)
    except ValueError: pass
    else: raise AssertionError("wrong delivery accepted")
    hist=historical(owner,handoff,"fixture","x")
    try: historical(owner,handoff,"another","x")
    except ValueError: pass
    else: raise AssertionError("scope mismatch accepted")
    assert sha(owner.read_bytes())==OWNER_PIN and sha(handoff.read_bytes())==HANDOFF_PIN
    return {"schema":"iris.research.delivery-recovery-run/v1","classification":"PUBLIC_LAB_ONLY",
            "child_exit_without_ack":child.returncode,"prior_observation":prior,
            "recipient_receipt":json.loads(receipt.read_bytes()),"recovered_observation":confirmed,
            "repeat_thread_accepts":8,"recipient_bytes_sha256":sha((receiver/"received-handoff.json").read_bytes()),"historical_lookup":hist,
            "owner_unchanged":True,"handoff_unchanged":True,"production_delivery":None}
if __name__=="__main__":
    if sys.argv[1]=="--child":
        handoff,dest=map(P,sys.argv[2:]); accept(handoff,dest,packet(handoff)); os._exit(19)
    result=run(P(sys.argv[1]),P(sys.argv[2]))
    print(encode(result).decode(),end="")
