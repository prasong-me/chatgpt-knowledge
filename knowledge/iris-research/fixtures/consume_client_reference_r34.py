"""Read-only owner-backed consumer of exact R33 derived file.
Usage: python consume_client_reference_r34.py SOURCE_ROOT DERIVED OWNER_FILE R33_JSON OUT
Original CK owner read, no route reexecution, no checkpoint append.
"""
import ast,hashlib,json,sys
from pathlib import Path
src,derived,owner_file,r33_file,out=map(Path,sys.argv[1:6])
src=src.resolve()
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(derived)=="64c5910e8bf257cc81572fc1a3886fd0cb27611a322e2699cc8c7fb61a7625f8"
assert sha(r33_file)=="a61a63bcd5f7402cf90a75ea924a26be43e5d55fcc4d2ec79788925c4ae882f2"
r33=json.loads(r33_file.read_bytes())
assert sha(owner_file)==r33["owner_file_sha256"]
pins={"continuity_kernel/state.py":"10d1a4e16e961492fea10a3ad452081fedae82987e95f726dc94923418d20f06",
"continuity_kernel/runtime/actions_adapter.py":"dfa091483388e5e0793c81863f538e3d14a783eb2d4e46dbb75a9a3b91f8b320",
"iris_core_runtime/security.py":"a7d2fe61dca392e7c649f1e077e2a1e51f2187b10128b973e6a17806903c1a29",
"iris_core_runtime/errors.py":"facd00c00dfffdcce53ab965f179ff01f7ee03cf5fd12b5db5f9737dbfc9a896"}
for p,d in pins.items(): assert sha(src/p)==d,p
assert (src/"continuity_kernel/__init__.py").read_bytes()==b""
assert (src/"iris_core_runtime/__init__.py").read_bytes()==b""
sys.path.insert(0,str(src))
from continuity_kernel.state import CheckpointLedger,canonical_json
from iris_core_runtime.errors import RuntimeGuardError
tree=ast.parse((src/"continuity_kernel/runtime/actions_adapter.py").read_text())
ns={"hashlib":hashlib,"canonical_json":canonical_json,"RuntimeGuardError":RuntimeGuardError}
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ("digest","read_owner")],type_ignores=[]),"<pinned owner functions>","exec"),ns)
d=json.loads(derived.read_bytes())
assert d["authority"] is None and d["operation_executed"] is False
assert d["input_sha256"]==sha(r33_file) and d["receipt_reference"]==r33["new_receipt"]
assert d["recorded_action_sha256"]==r33["bounded_read_owner"]["action_sha256"]
store=CheckpointLedger(owner_file.parent,d["receipt_reference"]["scope_id"])
assert store.path.resolve()==owner_file.resolve()
observed=ns["read_owner"](store,d["receipt_reference"],d["recorded_action_sha256"])
record=store.read_checkpoint(d["receipt_reference"])["record"]["checkpoint"]
assert observed==r33["bounded_read_owner"]
# read_owner's existing projection intentionally excludes selected source body.
# Here, a separate bounded consumer extracts identity and hashes, not content.
s=record["action_result"]["data"]["sources"][0]
assert s["path"]==d["selected_source"]["path"] and s["blob_sha"]==d["selected_source"]["blob_sha"]
assert sha(owner_file)==r33["owner_file_sha256"]
result={"classification":"PUBLIC_LAB_ONLY","derived_sha256":sha(derived),"source_result_sha256":sha(r33_file),
"owner_readback":observed,"owner_file_sha256":sha(owner_file),"selected_source_reference":{"path":s["path"],"blob_sha":s["blob_sha"],"returned_content_sha256":hashlib.sha256(s["content"].encode()).hexdigest()},
"owner_authority":None,"operation_reexecuted":False,"owner_appended":False,"production_dispatch":False}
with out.open("x",encoding="utf-8") as f: f.write(json.dumps(result,sort_keys=True,indent=2)+"\n")
