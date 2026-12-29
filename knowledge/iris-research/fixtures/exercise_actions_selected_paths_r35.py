"""Candidate patch exercise against existing exact R32/R33 result receipts.
Usage: python exercise_actions_selected_paths_r35.py ORIGINAL_DIR PATCHED_DIR
          CK_SOURCE_ROOT R32_JSON R33_JSON OWNER_FILE OUT
No OIDC, live Actions execution, or owner writes; exact path and source contracts.
"""
import ast,hashlib,json,sys
from pathlib import Path
import yaml
orig,patched,src,r32_file,r33_file,owner_file,out=map(Path,sys.argv[1:8])
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
adapter="continuity_kernel/runtime/actions_adapter.py"
workflow=".github/workflows/autonomous-worker.yml"
pins={"original_adapter":sha(orig/adapter),"original_workflow":sha(orig/workflow),
"patched_adapter":sha(patched/adapter),"patched_workflow":sha(patched/workflow)}
assert pins=={"original_adapter":"dfa091483388e5e0793c81863f538e3d14a783eb2d4e46dbb75a9a3b91f8b320",
"original_workflow":"d78534a214cc8b9f59ccd088c2f4f2ab94d68ecb2ffa82bcd36046a3e6c4d86b",
"patched_adapter":"6b65a6f28a38c52bf1bdaefaac79365e05c1e799495ed27a73ae6eb13affdbe5",
"patched_workflow":"deac38e55ccf3fe57ed7114747998302b26aa740447ef5af763cd8181436c845"}
assert sha(r32_file)=="c4e120a32d4cad63981e48226ac9b1f25e3f43c988a71c76840fed8e4d7edf42"
assert sha(r33_file)=="a61a63bcd5f7402cf90a75ea924a26be43e5d55fcc4d2ec79788925c4ae882f2"
assert sha(owner_file)=="8eb41b4efb2d1365786481ad53c93816ddbe4c1a290eb0809559064f341883e0"
r32=json.loads(r32_file.read_bytes());r33=json.loads(r33_file.read_bytes())
for p,d in r32["source_pins"].items():assert sha(src/p)==d,p
for p in ("continuity_kernel/__init__.py","continuity_kernel/runtime/__init__.py","iris_core_runtime/__init__.py"):assert (src/p).read_bytes()==b""
sys.path.insert(0,str(src.resolve()))
from continuity_kernel.state import CheckpointLedger,canonical_json
from continuity_kernel.runtime.backend_bridge import build_ck_run_arguments
from iris_core_runtime.errors import RuntimeGuardError
t=ast.parse((patched/adapter).read_text())
names={"digest","read_owner","operation_arguments"}
nodes=[n for n in t.body if isinstance(n,ast.FunctionDef) and n.name in names]
route=next(n.value for n in t.body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=="ROUTES" for x in n.targets))
routes=ast.literal_eval(route)
assert routes=={"read-state":"iris_state","resume-reconstruct":"resume_reconstruct"}
ns={"hashlib":hashlib,"json":json,"canonical_json":canonical_json,"RuntimeGuardError":RuntimeGuardError,"ROUTES":routes}
exec(compile(ast.Module(body=nodes,type_ignores=[]),"<patched exact functions>","exec"),ns)
parse,read_owner=ns["operation_arguments"],ns["read_owner"]
checks=[]
def ok(case,result=True):
    assert result
    checks.append({"case":case,"result":"PASS"})
def rejects(case,fn,code):
    try:fn()
    except RuntimeGuardError as e:assert str(e)==code,(case,str(e))
    else:raise AssertionError(case)
    ok(case)
paths=r32["next_mcp_input"]["arguments"]["paths"]
arguments=parse("resume-reconstruct",json.dumps(paths))
spec_args=build_ck_run_arguments(routes["resume-reconstruct"],arguments,r32["new_receipt"]["scope_id"])
ok("real_r32_selected_paths_into_original_bridge",spec_args["arguments"]==r32["next_mcp_input"]["arguments"] and spec_args["authorized"] is False)
ok("legacy_read_state",parse("read-state")=={"limit":20})
ok("legacy_reconstruct_empty",parse("resume-reconstruct","[]")=={})
ok("legacy_receipt_resume_no_paths",parse("resume","")=={})
rejects("read_state_nonempty_paths_rejected",lambda:parse("read-state",json.dumps(paths)),"ACTIONS_PATHS_ROUTE_MISMATCH")
rejects("receipt_resume_nonempty_paths_rejected",lambda:parse("resume",json.dumps(paths)),"ACTIONS_PATHS_ROUTE_MISMATCH")
rejects("malformed_json_rejected",lambda:parse("resume-reconstruct","["),"ACTIONS_PATHS_JSON_INVALID")
rejects("canonical_scope_traversal_rejected",lambda:parse("resume-reconstruct",'["knowledge/../private.md"]'),"ACTIONS_PATHS_INVALID")
rejects("over_existing_count_rejected",lambda:parse("resume-reconstruct",json.dumps(paths*9)),"ACTIONS_PATHS_INVALID")
owner=CheckpointLedger(owner_file.parent,r33["new_receipt"]["scope_id"])
assert owner.path.resolve()==owner_file.resolve()
same=read_owner(owner,r33["new_receipt"],r33["bounded_read_owner"]["action_sha256"],expected_paths=paths)
ok("reuse_real_r33_with_exact_selected_paths",same==r33["bounded_read_owner"])
rejects("same_work_different_paths_rejected",lambda:read_owner(owner,r33["new_receipt"],expected_paths=[]),"ACTIONS_EXISTING_WORK_PATHS_MISMATCH")
r32old=read_owner(owner,r32["new_receipt"],r32["bounded_read_owner"]["action_sha256"],expected_paths=[])
# Current owner has seq3, so readback count/head update; exact receipt/action unchanged.
ok("legacy_empty_selection_reads_old_receipt",r32old["receipt"]==r32["new_receipt"] and r32old["action_sha256"]==r32["bounded_read_owner"]["action_sha256"])
ok("bounded_public_output_does_not_include_paths",paths[0] not in json.dumps(same))
# Semantic YAML diff: only added dispatch input and one env entry, no permission,
# concurrency, runner, job, receipt, or script command changes.
a=yaml.load((orig/workflow).read_text(),Loader=yaml.BaseLoader)
b=yaml.load((patched/workflow).read_text(),Loader=yaml.BaseLoader)
new_input=b["on"]["workflow_dispatch"]["inputs"].pop("paths")
step=next(x for x in b["jobs"]["run-operation"]["steps"] if x.get("id")=="operation")
env=step["env"].pop("IRIS_RESUME_PATHS_JSON")
ok("workflow_only_path_transport_changed",a==b and new_input["type"]=="string" and new_input["default"]=="[]" and "inputs.paths" in env)
ok("owner_file_unchanged",sha(owner_file)==r33["owner_file_sha256"])
result={"classification":"PUBLIC_LAB_ONLY","source_pins":pins,"cases":checks,"actual_input_sha256":sha(r32_file),"actual_selected_result_sha256":sha(r33_file),
"owner_sha256":sha(owner_file),"selected_path_count":len(paths),"prior_receipt":same["receipt"],"operation_reexecuted":False,"live_oidc_used":False,"production_dispatch":False,"full_workflow_run":False}
with out.open("x",encoding="utf-8") as f:f.write(json.dumps(result,sort_keys=True,indent=2)+"\n")
print(json.dumps({"cases":len(checks),"sha256":sha(out),"owner_unchanged":True}))
