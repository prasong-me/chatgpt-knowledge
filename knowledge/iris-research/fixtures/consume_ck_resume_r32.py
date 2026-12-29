"""Consume exact R31 CK receipt using original CK host and resume.reconstruct.
Usage: python consume_ck_resume_r32.py SOURCE_DIR INPUT_DIR NEW_LAB_DIR
INPUT_DIR: three exact R31 files + canonical-index.md from exact public GitHub blob.
Only the bounded result JSON is intended for publication. Raw CK owner output
contains retrieved source text; keep it in the isolated execution workspace.
"""
from __future__ import annotations
import ast
import base64
from dataclasses import dataclass, asdict
import hashlib
import io
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlsplit, parse_qs
from unittest.mock import patch

src, inputs, lab = [Path(p).resolve() for p in sys.argv[1:4]]
lab.mkdir(parents=True, exist_ok=True)
assert not list(lab.iterdir()), "new isolated run directory required"
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
def gid(b): return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
source_pins={
"iris_core_runtime/errors.py":"facd00c00dfffdcce53ab965f179ff01f7ee03cf5fd12b5db5f9737dbfc9a896",
"iris_core_runtime/security.py":"a7d2fe61dca392e7c649f1e077e2a1e51f2187b10128b973e6a17806903c1a29",
"iris_core_runtime/evidence.py":"9f8922c112f1385ae3e13fda25c71eee7d7cdbf0a3e8a160042325d7c9c7dcc9",
"iris_core_runtime/storage.py":"336cfd425e9286a6a909647ac87c282c80efc64e7c8632656377c2ed1cbaae9c",
"iris_core_runtime/tools.py":"67fa1e946b0cecb5f226ce8c2b40f5fed9b333c68c43251737d01d8e2189c6d6",
"iris_core_runtime/resume.py":"7db4ca057351bf335218afc9fcf6bfb3ca255476b5e3ef17bc968475c737ed6d",
"continuity_kernel/state.py":"10d1a4e16e961492fea10a3ad452081fedae82987e95f726dc94923418d20f06",
"continuity_kernel/orchestrator.py":"560017da6c6dd99b6d1e269718ffa8e7d4d739e014f1e3e9a85f602074e5e4cb",
"continuity_kernel/contracts.py":"e896d145d62bd786b753120f2343e031f0dc0421aa27c76e922c6ce0f9da0e76",
"continuity_kernel/host.py":"3319d54c604efef9f809cd92334f3c5aa6c7163c7423dd3448a09ea163f26f08",
"continuity_kernel/runtime/backend_bridge.py":"af11624a2212431281eb9912d8fe9fe2d3e6339b8cd69579f978b90ba20751c4",
"continuity_kernel/runtime/actions_adapter.py":"dfa091483388e5e0793c81863f538e3d14a783eb2d4e46dbb75a9a3b91f8b320",
"continuity_kernel/layers/__init__.py":"001e70a3ad40035b56686e9a1eea62c3f1f31db63235cdba5e26f9f588a47753",
"continuity_kernel/layers/delivery.py":"9f396fbad0cc5a563228104d3f86c9063c2f70bd1df0dbe68c1af8ab65b4c0a8",
"continuity_kernel/layers/continuity.py":"37e89829516526327ecc2f81b2b37ec606fe49fb002a680357eb2ecc9bd3a0f3",
"continuity_kernel/layers/assurance.py":"b30514c0bf0586ee4507d9ffac0c6638e0a7d0eb7ed94fe2cd6c0bfbbbfa8bcd",
"continuity_kernel/layers/action.py":"4619d56328711efe3f7486d6e5092e7b70fea45a6ad58b1f32c78b3e980c75fc",
"continuity_kernel/layers/capability.py":"790098c1c978d66f16293adc2fb1849fb486320676afd61cdd6ddb6165730d7c",
"continuity_kernel/layers/context.py":"c1f221c804bd097885d75a23bd6913587d6603f6f846d21812a19a3ed0943cea",
"continuity_kernel/layers/direction.py":"be8ea8ebf1677e705e95affb007ca906721e62a5dca47b12c693adc1fc39f919",
}
input_pins={
"canonical-index.md":"1e1e929baa9bdcc94826652ca362edd7545f069d1ae3dd9582a57b6964a499f7",
"continuation-handoff-r31.json":"0203374f3e843959e549b793a8b656a559ad7135adc9101709418fad6a3c6812",
"continuation-packet-r31.json":"aa01f6f2591e6cb9ae7ac34cc60eb7ee58b7efa148cc791a9998cbb7693416a1",
"lab-ck-owner-r31.jsonl":"3f5efd7bb82e4842ca1c80d1e1be7880276eb214f39b48349fcfbb4c12f89338",
}
for p,d in source_pins.items(): assert sha(src/p)==d,p
for p,d in input_pins.items(): assert sha(inputs/p)==d,p
for p in ("continuity_kernel/__init__.py","continuity_kernel/runtime/__init__.py","iris_core_runtime/__init__.py"):
    assert (src/p).read_bytes()==b""
sys.path.insert(0,str(src))
os.environ.update(IRIS_STORAGE_BACKEND="file",CK_STORAGE_BACKEND="local_jsonl",CK_MUTATIONS_ENABLED="false")
from continuity_kernel.state import CheckpointLedger,canonical_json
from continuity_kernel.host import build_kernel
from continuity_kernel.runtime.backend_bridge import build_ck_run_arguments
from iris_core_runtime import resume as resume_ops
from iris_core_runtime.errors import RuntimeGuardError

# Use two exact source classes and one exact registered catalog expression.
# Full tools.py also imports unrelated live dispatch/news/behavior capabilities.
source_tree=ast.parse((src/"iris_core_runtime/tools.py").read_text())
classes=[n for n in source_tree.body if isinstance(n,ast.ClassDef) and n.name in ("ToolContext","ToolSpec")]
ns={"__name__":"__main__","dataclass":dataclass,"Any":Any,"Callable":Callable}
exec(compile(ast.Module(body=classes,type_ignores=[]),"<exact ToolSpec and ToolContext>","exec"),ns)
nodes=[n for n in ast.walk(source_tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=="ToolSpec" and any(k.arg=="name" and isinstance(k.value,ast.Constant) and k.value.value=="resume_reconstruct" for k in n.keywords)]
assert len(nodes)==1
catalog_tree=next(n for n in source_tree.body if isinstance(n,ast.FunctionDef) and n.name=="build_catalog")
scope_field=next(n.value for n in catalog_tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="scope_field" for t in n.targets))
ns.update(scope_field=ast.literal_eval(scope_field),resume_ops=resume_ops)
spec=eval(compile(ast.Expression(nodes[0]),"<exact resume_reconstruct ToolSpec>","eval"),ns)

# Exact Actions route map and read_owner functions, no OIDC or network imports.
atree=ast.parse((src/"continuity_kernel/runtime/actions_adapter.py").read_text())
route_node=next(n for n in atree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="ROUTES" for t in n.targets))
routes=ast.literal_eval(route_node.value)
owner_funcs=[n for n in atree.body if isinstance(n,ast.FunctionDef) and n.name in ("digest","read_owner")]
ans={"hashlib":hashlib,"canonical_json":canonical_json,"RuntimeGuardError":RuntimeGuardError}
exec(compile(ast.Module(body=owner_funcs,type_ignores=[]),"<exact read_owner>", "exec"),ans)
read_owner,digest=ans["read_owner"],ans["digest"]

packet=json.loads((inputs/"continuation-packet-r31.json").read_bytes())
handoff=json.loads((inputs/"continuation-handoff-r31.json").read_bytes())
assert handoff["packet_sha256"]==input_pins["continuation-packet-r31.json"]
assert handoff["receipt"]==packet["receipt"]
scope=packet["scope_id"]
root=lab/scope
root.mkdir()
ctx=ns["ToolContext"](lambda s: root if s==scope else (_ for _ in ()).throw(RuntimeGuardError("SCOPE_MISMATCH")))
kernel=build_kernel(ctx,{spec.name:spec},root,scope)
owner=kernel.state_store
prefix=(inputs/"lab-ck-owner-r31.jsonl").read_bytes()
assert not owner.path.exists()
owner.path.write_bytes(prefix)  # copy existing bytes, not re-execution
prior=read_owner(owner,packet["receipt"],handoff["action_sha256"])
assert prior==packet["readback"]
next_op=packet["next_operation"]
assert next_op["route"]=="resume-reconstruct" and next_op["input"]=={}
args=build_ck_run_arguments(routes[next_op["route"]],next_op["input"],scope)
assert args["tool_name"]==spec.name and args["authorized"] is False
# Exact canonical index Git blob fetched through authorized connector,
# replay its actual bytes as GitHub Contents response in isolated environment.
idx=(inputs/"canonical-index.md").read_bytes()
index_blob="246d8cbc6d76b3813bd1016e2e95285995cec033"
assert gid(idx)==index_blob
url="https://github.com/prasong-me/Portable-Memory-Ledger/blob/main/"+resume_ops.INDEX_PATH
calls=[]
def offline_urlopen(req,timeout=None):
    got=urlsplit(req.full_url)
    assert got.scheme=="https" and got.netloc=="api.github.com" and got.path=="/repos/"+resume_ops.REPOSITORY+"/contents/"+resume_ops.INDEX_PATH and parse_qs(got.query)=={"ref":["main"]}
    calls.append({"method":req.get_method(),"path":got.path,"blob_sha":index_blob})
    return io.BytesIO(json.dumps({"type":"file","encoding":"base64","content":base64.b64encode(idx).decode(),"sha":index_blob,"html_url":url,"size":len(idx)}).encode())
work_id="lab-r32-"+input_pins["continuation-packet-r31.json"][:16]
with patch("urllib.request.urlopen",offline_urlopen):
    result=kernel.run(**args,work_id=work_id)
assert result.action_result.status=="SUCCESS" and result.status.value=="EXECUTED_UNVERIFIED"
assert result.handoff["readback_status"]=="OWNER_RECORD_MATCHED"
assert result.verification.status=="NOT_CONFIGURED"
assert len(calls)==1
receipt=result.handoff["receipt"]
recorded=read_owner(CheckpointLedger(owner.root,scope),receipt,digest(asdict(result.action_result)))
data=result.action_result.data
assert data["index_source"]["blob_sha"]==index_blob
assert data["runtime_evidence"]["verification"]=={"valid":True,"entries":0,"head":"0"*64}
assert receipt["sequence"]==2 and owner.path.read_bytes().startswith(prefix)
assert not (root/"evidence_ledger.jsonl").exists()
assert sha(inputs/"lab-ck-owner-r31.jsonl")==input_pins["lab-ck-owner-r31.jsonl"]
# Current reconstruction yields real indexed source paths (only technical
# relevant candidate published, no source text). The existing CK adapter's
# Actions resume-reconstruct cannot accept paths; MCP ToolSpec can.
paths=sorted(set(re.findall(r"knowledge/[A-Za-z0-9._/-]+\.md",data["index_excerpt"])))
technical_path="knowledge/iris-token-free-html-execution-clients.md"
out={"classification":"PUBLIC_LAB_ONLY","source_pins":source_pins,
     "input_pins":input_pins,"prior_receipt":packet["receipt"],
     "next_operation_invoked":args["tool_name"],
     "actual_work_id":work_id,"handler_status":result.action_result.status,
     "workflow_status":result.status.value,"independent_verifier":result.verification.status,
     "handoff_status":result.handoff["readback_status"],"new_receipt":receipt,
     "bounded_read_owner":recorded,"owner_file_sha256":sha(owner.path),
     "owner_prefix_preserved":True,"source_transport":"GITHUB_CONNECTOR_BYTES_REPLAY",
     "canonical_index":{"blob_sha":index_blob,"bytes":len(idx),"returned_excerpt_chars":len(data["index_excerpt"]),"source":url},
     "network_requests":0,"offline_source_calls":calls,"local_evidence_entries":0,
     "original_r31_owner_unchanged":True,"source_body_published":False,
     "next_mcp_input":{"tool":"resume_reconstruct","arguments":{"scope_id":scope,"paths":[technical_path]}} if technical_path in paths else None,
     "production_dispatch":False}
(lab/"resume-continuation-r32.json").write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
print(json.dumps({k:v for k,v in out.items() if k not in ("source_pins","input_pins")},indent=2))
