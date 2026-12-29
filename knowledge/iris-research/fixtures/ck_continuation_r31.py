"""R31 local CK lifecycle fixture; original CK storage and read_owner implementation.
Run: python ck_continuation_r31.py SOURCE_ROOT INPUT_DIR EMPTY_OUTPUT_DIR
Source root contains the four pinned upstream files plus inert package initializers.
No cloud dispatch, network, production receipt, or new controller.
"""
import ast
import hashlib
import json
import sys
from pathlib import Path

source, inputs, out = map(Path, sys.argv[1:4])
source = source.resolve()
out.mkdir(parents=True, exist_ok=True)
assert not list(out.iterdir()), "Use an empty lab output directory"
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def save(name, obj):
    p=out/name
    with p.open("x", encoding="utf-8") as f:
        f.write(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
        f.flush()
        import os
        os.fsync(f.fileno())
    return sha(p)

source_pins={
 "continuity_kernel/state.py":"10d1a4e16e961492fea10a3ad452081fedae82987e95f726dc94923418d20f06",
 "continuity_kernel/runtime/actions_adapter.py":"dfa091483388e5e0793c81863f538e3d14a783eb2d4e46dbb75a9a3b91f8b320",
 "iris_core_runtime/security.py":"a7d2fe61dca392e7c649f1e077e2a1e51f2187b10128b973e6a17806903c1a29",
 "iris_core_runtime/errors.py":"facd00c00dfffdcce53ab965f179ff01f7ee03cf5fd12b5db5f9737dbfc9a896"
}
input_pins={
 "caller-run-r30.json":"b6b553b6585855283d72f32484c6fe3e317813201e7d1d7615cb6dd4b09f9643",
 "repro-bundle-r30.json":"28b12715dd515885c7348ac67470077a340ab82732aae949aa96ca07b68f7ca2",
 "native-cli-parity-r30.json":"0792c43197963a881bac997e90b19678d06d22b60b4e811b8d741dddd63981c2"
}
for p,d in source_pins.items(): assert sha(source/p)==d,p
for p,d in input_pins.items(): assert sha(inputs/p)==d,p
sys.path.insert(0,str(source))
from continuity_kernel.state import CheckpointLedger, canonical_json
from iris_core_runtime.errors import RuntimeGuardError

# Execute the unmodified functions from the pinned module; don't load its host,
# credential, and network dependencies in this isolated exercise.
tree=ast.parse((source/"continuity_kernel/runtime/actions_adapter.py").read_text())
names={"digest","read_owner"}
nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
assert {n.name for n in nodes}==names
ns={"hashlib":hashlib,"canonical_json":canonical_json,"RuntimeGuardError":RuntimeGuardError}
exec(compile(ast.Module(body=nodes,type_ignores=[]),"<pinned actions_adapter functions>","exec"),ns)
read_owner,digest=ns["read_owner"],ns["digest"]
caller=json.loads((inputs/"caller-run-r30.json").read_bytes())
bundle=json.loads((inputs/"repro-bundle-r30.json").read_bytes())
native=json.loads((inputs/"native-cli-parity-r30.json").read_bytes())
assert caller["post_calls"]==0 and bundle["caller_result_sha256"]==input_pins["caller-run-r30.json"]
# The real research artifacts are reference inputs. The tool outcome is an
# explicitly synthetic CK observation; we do not call iris_state here.
scope,work="lab-r31-ck-continuation","lab-r31-work-001"
store=CheckpointLedger(out/"owner",scope)
action={"status":"SUCCESS","tool_name":"iris_state","data":{
 "scope_id":scope,"storage_backend":"local_jsonl","returned_count":len(caller["cases"]),
 "complete":False,"fixture_input_refs":input_pins}}
checkpoint={"scope_id":scope,"work_id":work,"status":"COMPLETED",
 "action_result":action,"verification":{"status":"UNEXECUTED"},
 "classification":"SYNTHETIC_CK_OBSERVATION_WITH_REAL_RESEARCH_REFERENCES"}
saved=store.save_checkpoint(checkpoint)
receipt={k:saved[k] for k in ("scope_id","work_id","sequence","entry_hash")}
owner_sha=sha(store.path)
# Fresh owner instance, exact receipt; this is the actual Actions read_owner
# function, not a reimplementation or a tool execution.
fresh=CheckpointLedger(out/"owner",scope)
observed=read_owner(fresh,receipt,digest(action))
assert observed["valid"] and observed["receipt"]==receipt and observed["action_sha256"]==digest(action)
assert observed["owner_observation"]["complete"] is False
# Lab routing example ONLY: incomplete state view -> candidate reconstruction
# input for next independent cycle. Production selection requires its real context.
next_operation={"route":"resume-reconstruct","input":{"limit":None},
 "route_reason":"fixture state observation marked complete=false",
 "execution":"NOT_DISPATCHED","production_authority":None}
# Existing route uses {} not limit. No invented args.
next_operation["input"]={}
packet={"schema":"iris-research-ck-continuation-r31","classification":"PUBLIC_LAB_ONLY",
 "scope_id":scope,"work_id":work,"owner_authority":None,"production_scope":False,
 "native_task_identifier":None,"r30_post_calls":caller["post_calls"],
 "upstream_pins":input_pins,"source_pins":source_pins,"owner_file_sha256":owner_sha,
 "receipt":receipt,"readback":observed,"next_operation":next_operation}
packet_sha=save("continuation-packet-r31.json",packet)
assert json.loads((out/"continuation-packet-r31.json").read_bytes())==packet
# A new downstream ledger instance consumes JSON and owner file without append.
readback_packet=json.loads((out/"continuation-packet-r31.json").read_bytes())
assert read_owner(CheckpointLedger(out/"owner",scope),readback_packet["receipt"],
                  readback_packet["readback"]["action_sha256"])==observed
assert sha(store.path)==owner_sha
# Job outputs are demonstrated with metadata only. JSON packet is independent
# artifact payload; no actual upload, OIDC, dispatch, or owner claims.
handoff={"classification":"PUBLIC_LAB_ONLY","packet_sha256":packet_sha,
 "source_stage":"owner-readback","receipt":receipt,
 "action_sha256":observed["action_sha256"],"next_operation":next_operation,
 "source_owner_sha256":owner_sha,"artifact_uploaded":False,"native_exported":False}
save("continuation-handoff-r31.json",handoff)
print(json.dumps({"packet_sha256":packet_sha,"owner_sha256":owner_sha,
 "receipt":receipt,"read_owner_executed":True,"owner_bytes_unchanged_after_read":True,
 "next_operation":next_operation,"native_transport_executed":False},sort_keys=True,indent=2))
