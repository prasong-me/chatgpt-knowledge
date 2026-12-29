import argparse, ast, contextlib, copy, hashlib, io, json, os, re, sys, tempfile
from pathlib import Path
from unittest.mock import patch
from typing import Any
import yaml

root=Path(__file__).resolve().parent
src=Path(sys.argv[1])
adapter=src/"continuity_kernel/runtime/actions_adapter.py"
workflow=src/".github/workflows/autonomous-worker.yml"
base_src=Path(sys.argv[2]) if len(sys.argv)>2 else root/"r35"
base=base_src/".github/workflows/autonomous-worker.yml"
state_source=Path(sys.argv[3]) if len(sys.argv)>3 else base_src/"continuity_kernel/state.py"
owner=json.loads((root/"owner-reference-readback-r34.json").read_text())["owner_readback"]
packet=json.loads((root/"bounded-handoff-r36.json").read_text())
assert packet["receipt_reference"]==owner["receipt"] and packet["recorded_action_sha256"]==owner["action_sha256"]
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def get_funcs(path,names):
    tree=ast.parse(path.read_text())
    return ast.Module(body=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name in names],type_ignores=[])
class RuntimeGuardError(Exception):pass
ns=dict(globals())
ns.update(ROUTES={"read-state":"iris_state","resume-reconstruct":"resume_reconstruct"}, configure=lambda:"123",check_scope_policy=lambda:{"fixture":"NO_LIVE_SCOPE"},operation_arguments=lambda *a:{})
exec(compile(get_funcs(state_source,{"canonical_json"}),str(state_source),"exec"),ns)
exec(compile(get_funcs(adapter,{"main","write_owner_outputs"}),str(adapter),"exec"),ns)
def run(result):
    with tempfile.TemporaryDirectory() as tmp:
        output=Path(tmp)/"output"
        input_result=copy.deepcopy(result)
        ns["run_operation"]=lambda *a:input_result
        with patch.dict(os.environ,{"GITHUB_OUTPUT":str(output)},clear=True),patch.object(sys,"argv",["actions_adapter","resume-reconstruct"]),contextlib.redirect_stdout(io.StringIO()):
            code=ns["main"]()
        raw=output.read_bytes() if output.exists() else b""
        return code,raw
expected={"receipt":ns["canonical_json"](owner["receipt"]),"action_sha256":owner["action_sha256"],"workflow_status":owner["workflow_status"],"independent_verifier":owner["independent_verifier"],"tool":owner["tool"],"owner_count":str(owner["count"]),"owner_head":owner["head"]}
cases={}
code,raw=run(owner)
actual=dict(x.split("=",1) for x in raw.decode().splitlines())
cases["exact_actual_owner_fields"]=code==0 and actual==expected
cases["no_content_or_authority"]=set(actual)==set(expected) and b"owner_observation" not in raw and b"source" not in raw
bad=copy.deepcopy(owner);bad["independent_verifier"]="NOT_CONFIGURED\nother=bad"
bad_code,bad_raw=run(bad)
cases["no_line_injection_or_partial_output"]=bad_code!=0 and bad_raw==b""
later=copy.deepcopy(owner);later["count"]+=1;later["head"]="f"*64
later_code,later_raw=run(later)
later_fields=dict(x.split("=",1) for x in later_raw.decode().splitlines())
cases["fresh_owner_head_not_falsely_pinned"]=later_code==0 and later_fields.get("owner_count")=="4" and later_fields.get("owner_head")=="f"*64 and later_fields["receipt"]==expected["receipt"]
y=yaml.safe_load(workflow.read_text());old=yaml.safe_load(base.read_text())
job=y["jobs"]["run-operation"];fresh=y["jobs"]["owner-readback"]
cases["producer_maps_exact_fields"]=set(job["outputs"])==set(expected) and all(v==f"${{{{ steps.operation.outputs.{k} }}}}" for k,v in job["outputs"].items())
cases["fresh_readback_maps_exact_fields"]=set(fresh.get("outputs",{}))==set(expected) and all(v==f"${{{{ steps.owner.outputs.{k} }}}}" for k,v in fresh.get("outputs",{}).items())
if fresh.get("outputs"): fresh.pop("outputs")
for step in fresh["steps"]:
    if step.get("id")=="owner": step.pop("id")
job["outputs"]=old["jobs"]["run-operation"]["outputs"]
cases["workflow_other_behavior_identical"]=y==old
print(json.dumps({"classification":"PUBLIC_LAB_ONLY","source_packet_sha256":sha(root/"bounded-handoff-r36.json"),"actual_owner_reference_sha256":sha(root/"owner-reference-readback-r34.json"),"execution":"original patched main with actual stored owner metadata and local env file; auth/execution stubbed; no Actions/OIDC/production","output_bytes":len(raw),"output_sha256":hashlib.sha256(raw).hexdigest(),"output_fields":actual,"cases":cases,"pass":sum(cases.values()),"total":len(cases)},indent=2))
if not all(cases.values()):sys.exit(1)
