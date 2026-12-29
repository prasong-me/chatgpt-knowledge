"""Consume R32's actual selected MCP input using original CK and Resume code.
python consume_selected_source_r33.py SOURCE_DIR R32_JSON R32_OWNER INDEX_MD SELECTED_MD NEW_LAB
Raw owner includes source text; only bounded metadata JSON is for publication.
"""
from __future__ import annotations
import ast, base64, hashlib, io, json, os, sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlsplit, parse_qs
from unittest.mock import patch

src, prior_json, prior_owner, index_file, selected_file, lab = [Path(p).resolve() for p in sys.argv[1:7]]
lab.mkdir(parents=True, exist_ok=True)
assert not list(lab.iterdir())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def gid(b): return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
assert sha(prior_json)=="c4e120a32d4cad63981e48226ac9b1f25e3f43c988a71c76840fed8e4d7edf42"
r32=json.loads(prior_json.read_bytes())
assert sha(prior_owner)==r32["owner_file_sha256"]
for filename,pin in r32["source_pins"].items(): assert sha(src/filename)==pin,filename
for p in ("continuity_kernel/__init__.py","continuity_kernel/runtime/__init__.py","iris_core_runtime/__init__.py"):
    assert (src/p).read_bytes()==b""
assert sha(index_file)==r32["input_pins"]["canonical-index.md"]
selected_bytes=selected_file.read_bytes()
selected_blob="5546d252ebb7cec046e4a1e8bba26e97fa77126d"
assert gid(selected_bytes)==selected_blob and sha(selected_file)=="d3366dc633640e47c0167adc76758fe593cdd9e6374cfc98e6bd6bfe1489c0ea"
sys.path.insert(0,str(src))
os.environ.update(IRIS_STORAGE_BACKEND="file",CK_STORAGE_BACKEND="local_jsonl",CK_MUTATIONS_ENABLED="false")
from continuity_kernel.host import build_kernel
from continuity_kernel.state import CheckpointLedger,canonical_json
from continuity_kernel.runtime.backend_bridge import build_ck_run_arguments
from iris_core_runtime import resume as resume_ops
from iris_core_runtime.errors import RuntimeGuardError
# Exact single original server catalog entry, not full unrelated capabilities.
tree=ast.parse((src/"iris_core_runtime/tools.py").read_text())
classes=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name in ("ToolContext","ToolSpec")]
ns={"__name__":"__main__","dataclass":dataclass,"Any":Any,"Callable":Callable,"resume_ops":resume_ops}
exec(compile(ast.Module(body=classes,type_ignores=[]),"<exact classes>","exec"),ns)
cat=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="build_catalog")
ns["scope_field"]=ast.literal_eval(next(n.value for n in cat.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="scope_field" for t in n.targets)))
spec_nodes=[n for n in ast.walk(cat) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=="ToolSpec" and any(k.arg=="name" and isinstance(k.value,ast.Constant) and k.value.value==r32["next_mcp_input"]["tool"] for k in n.keywords)]
assert len(spec_nodes)==1
spec=eval(compile(ast.Expression(spec_nodes[0]),"<exact selected spec>","eval"),ns)
atree=ast.parse((src/"continuity_kernel/runtime/actions_adapter.py").read_text())
an={"hashlib":hashlib,"canonical_json":canonical_json,"RuntimeGuardError":RuntimeGuardError}
exec(compile(ast.Module(body=[n for n in atree.body if isinstance(n,ast.FunctionDef) and n.name in ("digest","read_owner")],type_ignores=[]),"<exact owner functions>","exec"),an)
read_owner,digest=an["read_owner"],an["digest"]

scope=r32["new_receipt"]["scope_id"]
root=lab/scope
root.mkdir()
ctx=ns["ToolContext"](lambda s: root if s==scope else (_ for _ in ()).throw(RuntimeGuardError("SCOPE_MISMATCH")))
kernel=build_kernel(ctx,{spec.name:spec},root,scope)
owner=kernel.state_store
prefix=prior_owner.read_bytes()
assert not owner.path.exists()
owner.path.write_bytes(prefix)
old=read_owner(owner,r32["new_receipt"],r32["bounded_read_owner"]["action_sha256"])
assert old==r32["bounded_read_owner"]
selected=r32["next_mcp_input"]["arguments"]
assert selected["scope_id"]==scope and len(selected["paths"])==1
path=selected["paths"][0]
assert path=="knowledge/iris-token-free-html-execution-clients.md"
index_blob=r32["canonical_index"]["blob_sha"]
index_bytes=index_file.read_bytes()
assert gid(index_bytes)==index_blob
sources={resume_ops.INDEX_PATH:(index_blob,index_bytes),path:(selected_blob,selected_bytes)}
calls=[]
def transport(req,timeout=None):
    u=urlsplit(req.full_url)
    assert u.scheme=="https" and u.netloc=="api.github.com" and parse_qs(u.query)=={"ref":["main"]}
    prefix="/repos/"+resume_ops.REPOSITORY+"/contents/"
    assert u.path.startswith(prefix)
    key=u.path[len(prefix):]
    blob,b=sources[key]
    calls.append({"method":req.get_method(),"path":key,"blob_sha":blob})
    return io.BytesIO(json.dumps({"type":"file","encoding":"base64","content":base64.b64encode(b).decode(),"sha":blob,"html_url":"https://github.com/"+resume_ops.REPOSITORY+"/blob/main/"+key,"size":len(b)}).encode())
args=build_ck_run_arguments(spec.name,selected,scope)
with patch("urllib.request.urlopen",transport):
    result=kernel.run(**args,work_id="lab-r33-"+sha(prior_json)[:16])
assert result.action_result.status=="SUCCESS"
assert result.status.value=="EXECUTED_UNVERIFIED" and result.verification.status=="NOT_CONFIGURED"
assert result.handoff["readback_status"]=="OWNER_RECORD_MATCHED"
receipt=result.handoff["receipt"]
read=read_owner(CheckpointLedger(owner.root,scope),receipt,digest(asdict(result.action_result)))
assert receipt["sequence"]==3 and owner.path.read_bytes().startswith(prefix)
assert sha(prior_owner)==r32["owner_file_sha256"]
data=result.action_result.data
assert len(data["sources"])==1 and data["sources"][0]["blob_sha"]==selected_blob
assert data["sources"][0]["content"]==selected_bytes.decode()[:16000]
assert len(calls)==2 and [x["path"] for x in calls]==[resume_ops.INDEX_PATH,path]
assert not (root/"evidence_ledger.jsonl").exists()
# Actual selected source's design distinguishes local deterministic work from
# owner-backed operations. Derive a next *client* task, not an owner route.
body=data["sources"][0]["content"]
assert "Browser-local HTML + JavaScript" in body and "shared state" in body and "MCP Apps" in body
candidate={"operation":"prepare_continuation_file","execution_location":"browser-local",
 "reason":"selected canonical design permits deterministic computation without protected credentials or shared state",
 "inputs":["bounded handoff metadata","independent expected file digest"],
 "outputs":["derived continuation file, not an owner receipt"],
 "owner_required_for":["authorization","durable state","protected operation execution"],
 "model_api_required":False,"deployment_requested":False}
out={"classification":"PUBLIC_LAB_ONLY","prior_result_sha256":sha(prior_json),"prior_receipt":r32["new_receipt"],"prior_owner_sha256":sha(prior_owner),
 "invoked_tool":spec.name,"invoked_paths":selected["paths"],"handler_status":result.action_result.status,"workflow_status":result.status.value,
 "independent_verifier":result.verification.status,"handoff_status":result.handoff["readback_status"],"new_receipt":receipt,
 "bounded_read_owner":read,"owner_file_sha256":sha(owner.path),"owner_prefix_preserved":True,
 "retrieved_source":{"repository":data["repository"],"branch":data["branch"],"path":path,"blob_sha":selected_blob,"sha256":sha(selected_file),"bytes":len(selected_bytes),"excerpt_chars":len(body)},
 "offline_source_calls":calls,"network_requests":0,"production_dispatch":False,"source_body_published":False,"next_client_candidate":candidate}
(lab/"selected-source-continuation-r33.json").write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
print(json.dumps(out,indent=2))
