"""Exercise actual existing CK MCP request on isolated R33 owner-copy in process.
No socket, live MCP, real token, tool execution, source fetch or owner write.
Never print raw response or owner source body.
"""
import argparse,ast,asyncio,hashlib,json,os,sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any,Callable
import httpx
def sha(b):return hashlib.sha256(b).hexdigest()
def need(v,msg):
    if not v:raise ValueError(msg)
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("source",type=Path);p.add_argument("workspace",type=Path)
args=p.parse_args()
src=args.source.resolve(); root=args.workspace.resolve()
api=src/"continuity_kernel/api.py"; state=src/"continuity_kernel/state.py"; tools=src/"iris_core_runtime/tools.py"
need(sha(api.read_bytes())=="079d482dd50065610a6a3847ae8782e13e0e32c97ce007531cb7e96d7b96a399","api_pin")
need(sha(state.read_bytes())=="10d1a4e16e961492fea10a3ad452081fedae82987e95f726dc94923418d20f06","state_pin")
need(sha(tools.read_bytes())=="67fa1e946b0cecb5f226ce8c2b40f5fed9b333c68c43251737d01d8e2189c6d6","tool_pin")
routing=Path(__file__).resolve().parent/"received-routing-r41.json"
raw=routing.read_bytes()
need(sha(raw)=="c393ea4a2a1c17826eefa0ee48c348c2757d18c7447dcdba07ac0db5423418ea","r41_pin")
r=json.loads(raw);ref=r["retry_reference"];scope=ref["receipt"]["scope_id"]
owner=root/scope/"continuity-kernel/checkpoints.jsonl"
old=sha(owner.read_bytes());need(old=="8eb41b4efb2d1365786481ad53c93816ddbe4c1a290eb0809559064f341883e0","owner_copy_pin")
sys.path.insert(0,str(src))
os.environ["CK_STORAGE_BACKEND"]="local_jsonl"
os.environ["CK_MUTATIONS_ENABLED"]="false"
from continuity_kernel.api import create_continuity_app
from continuity_kernel.state import canonical_json
from iris_core_runtime.security import jailed_path
from iris_core_runtime.errors import RuntimeGuardError
tree=ast.parse(tools.read_bytes())
ns={"dataclass":dataclass,"Callable":Callable,"Any":Any}
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=="ToolContext"],type_ignores=[]),str(tools),"exec"),ns)
def resolve(s):
    if s not in (scope,"default"):raise RuntimeGuardError("LAB_SCOPE_UNBOUND")
    return jailed_path(root,s)
# Test authorization predicate only; deliberately not an actual token/OAuth service.
class LabAuth:
    def verify_bearer(self,header):return header=="Bearer local-lab-fixture"
app=create_continuity_app(ns["ToolContext"](resolve),{},LabAuth(),root)
async def main():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url="http://local.test",headers={"authorization":"Bearer local-lab-fixture"}) as client:
        async def call(mid,method,params=None):
            req={"jsonrpc":"2.0","id":mid,"method":method}
            if params is not None:req["params"]=params
            response=await client.post("/mcp",json=req);response.raise_for_status();data=response.json()
            need("error" not in data,"actual_mcp_error")
            return data["result"],sha(response.content)
        init,_=await call(1,"initialize",{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"R42-local","version":"0"}})
        listed,_=await call(2,"tools/list")
        contract=next(t for t in listed["tools"] if t["name"]=="ck_checkpoints")["inputSchema"]
        need(set(contract["properties"]["receipt"]["required"])==set(ref["receipt"]),"receipt_schema_mismatch")
        args={"scope_id":scope,"receipt":ref["receipt"]}
        result,response_sha=await call(3,"tools/call",{"name":"ck_checkpoints","arguments":args})
        # The API returns the full checkpoint, including a private source excerpt.
        # Only metadata derived from it is persisted in the research artifact.
        payload=json.loads(result["content"][0]["text"])
        checkpoint=payload["record"]["checkpoint"]
        action_sha=sha(canonical_json(checkpoint["action_result"]).encode())
        need(payload["receipt"]==ref["receipt"] and action_sha==ref["expected_action_sha256"] and payload["valid"] is True,"exact_record_mismatch")
        need(sha(owner.read_bytes())==old,"owner_changed")
        out={"classification":"PUBLIC_LAB_ONLY","execution":"actual source create_continuity_app ASGI in-process, local auth predicate fixture, empty tool execution catalog, existing owner copy only","input_r41_sha256":sha(raw),"source_api_sha256":sha(api.read_bytes()),"source_state_sha256":sha(state.read_bytes()),"advertised_protocol_version":init["protocolVersion"],"advertised_capabilities":init["capabilities"],"advertised_tools":[t["name"] for t in listed["tools"]],"invoked_tool":"ck_checkpoints","tool_arguments":args,"owner_receipt":payload["receipt"],"owner_count":payload["count"],"owner_head":payload["head"],"recorded_action_sha256":action_sha,"recorded_workflow_status":checkpoint["status"],"recorded_verifier_status":checkpoint["verification"]["status"],"owner_file_sha256":old,"owner_bytes_unchanged":True,"raw_response_sha256":response_sha,"raw_response_published":False,"ck_run_invoked":False,"live_mcp":False,"production_authority":None,"external_verifier_invoked":False}
        print(json.dumps(out,indent=2,sort_keys=True))
asyncio.run(main())
