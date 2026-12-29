"""Reuse R27's immutable transport functions on exact R39 bytes.
Local isolated recipient only, not the IRIS owner or independent verifier.
"""
import hashlib, json, pathlib, subprocess, sys
from importlib import util

ROOT=pathlib.Path(__file__).resolve().parent
PIN="9f0708c484497b73aa559a712260c2d1fe72a5551c3d188dfe6288147f23338a"
SRC_PIN="de56103cac0dee562e6f1da785776ee7f2d325cbced77f94bfe2967c168024b3"
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def load():
    f=ROOT/"independent-verifier-request-r39.json"
    raw=f.read_bytes()
    if sha(raw)!=PIN:raise ValueError("R39_BYTES_MISMATCH")
    x=json.loads(raw)
    if sha(canon(x["request"]))!=x["request_sha256"]:raise ValueError("R39_REQUEST_MISMATCH")
    if x["request"]["authority_binding"] is not None or x["response_when_unbound"]["verification_result"]["status"]!="NOT_CONFIGURED":raise ValueError("AUTHORITY_MISMATCH")
    p=ROOT/"delivery_recovery_r27.py"
    if sha(p.read_bytes())!=SRC_PIN:raise ValueError("R27_CODE_MISMATCH")
    spec=util.spec_from_file_location("r27_transport",p)
    m=util.module_from_spec(spec);spec.loader.exec_module(m)
    m.HANDOFF_PIN=PIN
    m.DELIVERY_ID="r40:"+sha(canon({"recipient":"isolated-file-recipient","payload_sha256":PIN,"request_sha256":x["request_sha256"]}))
    return m,f,x

if __name__=="__main__":
    m,f,x=load();req=m.packet(f)
    if sys.argv[1]=="--recipient":
        m.accept(f,pathlib.Path(sys.argv[2]),req)
        sys.exit(0)
    out=pathlib.Path(sys.argv[1]);out.mkdir()
    sender=out/"sender";recipient=out/"recipient";sender.mkdir();recipient.mkdir()
    pending={"schema":"iris.research.delivery-observation/v1",**req,"state":"PENDING_LOCAL_DELIVERY","transport_receipt":None,"owner_authority":None}
    m.publish(sender/"pending.json",m.encode(pending))
    # Actual separate process calls the existing R27 accept function.
    result=subprocess.run([sys.executable,__file__,"--recipient",str(recipient)],capture_output=True,check=True)
    confirmed=m.observe(req,recipient,sender)
    assert confirmed["state"]=="LOCAL_DELIVERY_CONFIRMED_BY_BOUND_READBACK"
    receive=recipient/"received-handoff.json";receipt=recipient/"recipient-receipt.json"
    assert receive.read_bytes()==f.read_bytes()
    assert sha(f.read_bytes())==PIN
    assert (sender/"pending.json").read_bytes()==m.encode(pending)
    outdoc={"classification":"PUBLIC_LAB_ONLY","transport_entry_point":"R27 accept and observe; separate local subprocess","input_sha256":PIN,"request_sha256":x["request_sha256"],"recipient_process_exit":result.returncode,"delivery_id":req["delivery_id"],"received_bytes":len(receive.read_bytes()),"received_sha256":sha(receive.read_bytes()),"transport_receipt":json.loads(receipt.read_bytes()),"transport_receipt_sha256":sha(receipt.read_bytes()),"sender_observation":confirmed,"owner_receipt_reference":x["request"]["receipt"],"verifier_result":x["response_when_unbound"]["verification_result"],"owner_authority":None,"owner_invoked":False,"independent_verifier_called":False,"production_delivery":False}
    print(m.encode(outdoc).decode(),end="")
