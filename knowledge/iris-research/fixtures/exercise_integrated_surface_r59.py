"""Run the existing FastAPI+MCP surface against private temporary local storage.
No network, model, external service, or actual production credential.
Usage: python -I exercise_integrated_surface_r59.py /path/to/R58-prepared-source
"""
import asyncio
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import httpx

source = Path(sys.argv[1]).resolve(strict=True)
sys.dont_write_bytecode = True
sys.path.insert(0, str(source))
# No inherited service settings/credentials. This exercise operates only in its
# own temporary local workspace; command config is fixed by the lab server.
os.environ.clear()
TOKEN = "synthetic-in-process-lab-token"
SCOPE = "sample-work"
EVIDENCE = "sample-run-original"
COMMAND_ID = "sample-command-original"
WORK = "calculate demonstration"
OPERATION = (
    "import json,sys,pathlib;"
    "p=json.load(sys.stdin);"
    "f=pathlib.Path('lab-operation-count.txt');"
    "n=int(f.read_text()) if f.exists() else 0;"
    "f.write_text(str(n+1));"
    "print(json.dumps({'operation_receipt':'local-synthetic','request':p},sort_keys=True))"
)
async def exercise(root):
    routes = {name: {"kind": "command", "config": {"argv": [sys.executable, "-I", "-c", OPERATION]}}
              for name in ("primary", "secondary")}
    os.environ.update(IRIS_API_TOKEN=TOKEN, IRIS_STORAGE_BACKEND="file",
        IRIS_RUNTIME_WORKSPACE=str(root), IRIS_ROUTES=json.dumps(routes),
        IRIS_PRIMARY_ROUTE="primary", IRIS_SECONDARY_ROUTE="secondary", IRIS_MAX_ATTEMPTS="1",
        CONTINUITY_KERNEL_ENABLED="true", CK_STORAGE_BACKEND="local_jsonl",
        CK_MUTATIONS_ENABLED="false", HOME=str(root))
    from iris_core_runtime.api import create_app
    from iris_core_runtime.dispatch_result import recover_dispatch_result
    from iris_core_runtime.storage import get_ledger
    from iris_core_runtime.tools import dispatch_config
    from iris_core_runtime.controller import RuntimeController
    import fastapi
    import pydantic
    app = create_app(workspace=root, web_dir=source/"web")
    auth = {"Authorization": "Bearer " + TOKEN}
    body = {"scope_id": SCOPE, "evidence_id": EVIDENCE, "payload": {"operation": WORK, "values": [2, 3]}}
    scoped = root/"scopes"/SCOPE
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url="http://lab.invalid",headers=auth) as client:
        console_page = await client.get("/")
        mobile_page = await client.get("/command.html")
        assert console_page.status_code == mobile_page.status_code == 200
        response = await client.post("/run", json=body)
        # The first caller is discarded; next session only knows original ID.
        assert response.status_code == 200, response.text
        first = response.json()
        assert first["success"] is True and first["output_retention"]["status"] == "RETAINED_LOCAL", first
        assert (scoped/"lab-operation-count.txt").read_text() == "1"
    # New app and HTTP client using the existing local storage, no retained response as input.
    app2 = create_app(workspace=root,web_dir=source/"web")
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app2),base_url="http://lab.invalid",headers=auth) as client:
        replay = await client.post("/run",json=body)
        assert replay.status_code == 503 and "DUPLICATE_EVIDENCE_ID" in replay.json()["detail"]
        state = (await client.get("/state/"+SCOPE)).json()
        assert state["ledger"]["valid"] is True and state["ledger"]["entries"] == 2
        mcp = await client.post("/mcp",json={"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"iris_state","arguments":{"scope_id":SCOPE}}})
        assert mcp.status_code == 200, mcp.text
        mcp_payload = json.loads(mcp.json()["result"]["content"][0]["text"])
        assert mcp_payload == state
        recorded = state["latest"]["payload"]
        assert recorded["correlation_id"] == EVIDENCE
        assert recorded["output_retention"]["sha256"] == first["output_retention"]["sha256"]
        # Existing owner-only readback, not an HTTP/MCP raw-output grant.
        recovered = recover_dispatch_result(scoped,get_ledger(scoped,SCOPE),EVIDENCE)
        expected = {"operation_receipt":"local-synthetic","request":body["payload"]}
        assert recovered["output_status"] == "RECOVERED_EXISTING_OUTPUT"
        assert json.loads(recovered["output"]) == expected
        assert hashlib.sha256(recovered["output"].encode()).hexdigest() == recorded["output_retention"]["sha256"]
        assert (scoped/"lab-operation-count.txt").read_text() == "1"
        command = {"scope_id":SCOPE,"evidence_id":COMMAND_ID,"command":WORK}
        cmd = await client.post("/command",json=command)
        assert cmd.status_code == 200,cmd.text
        assert cmd.json()["mode"] == "dispatch" and cmd.json()["evidence_id"] == COMMAND_ID
        command_replay = await client.post("/command",json=command)
        assert command_replay.status_code == 503 and "DUPLICATE_EVIDENCE_ID" in command_replay.json()["detail"]
        command_state = await client.post("/command",json={"scope_id":SCOPE,"command":"อ่านหลักฐาน"})
        assert command_state.status_code == 200 and command_state.json()["ledger"]["entries"] == 4
        assert command_state.json()["latest"]["payload"]["correlation_id"] == COMMAND_ID
        cmd_output = RuntimeController(scoped,dispatch_config()).recover_result(COMMAND_ID)
        assert json.loads(cmd_output["output"])["request"] == {"command":WORK,"source":"iris-web-console"}
        assert (scoped/"lab-operation-count.txt").read_text() == "2"
        # The native read surface is authenticated; a separate scope doesn't have the receipt.
        other = (await client.get("/state/another-scope")).json()
        assert other["exists"] is False and other["ledger"]["entries"] == 0
        unauthenticated = await client.get("/state/"+SCOPE,headers={"Authorization":"Bearer synthetic-invalid"})
        assert unauthenticated.status_code == 401
        list_tools = (await client.post("/mcp",json={"jsonrpc":"2.0","id":2,"method":"tools/list"})).json()
        names = [t["name"] for t in list_tools["result"]["tools"]]
        assert "iris_state" in names
        assert "output" not in mcp_payload["latest"]["payload"]
        return {"classification":"ACTUAL_LOCAL_ASGI_APP_SURFACE_NOT_PRODUCTION",
          "dependencies":{"fastapi":fastapi.__version__,"pydantic":pydantic.__version__,"httpx":httpx.__version__},
          "console_http":console_page.status_code,"mobile_console_http":mobile_page.status_code,
          "first_run_http":response.status_code,"same_original_replay_http":replay.status_code,
          "new_app_rest_mcp_same_owner_snapshot":True,"mcp_http":mcp.status_code,
          "first_scope_ledger_events":state["ledger"]["entries"],"first_owner_output_recovered":True,
          "command_http":cmd.status_code,"same_command_replay_http":command_replay.status_code,
          "command_owner_output_recovered":True,"final_owner_event_count":command_state.json()["ledger"]["entries"],
          "actual_local_operation_count":int((scoped/"lab-operation-count.txt").read_text()),
          "other_scope_event_count":other["ledger"]["entries"],"unauthenticated_http":unauthenticated.status_code,
          "mcp_receipt_metadata_only":True,"existing_mcp_tool_names":names,
          "provider_calls":False,"external_network":False,"deployment":False}
with tempfile.TemporaryDirectory(prefix="iris-r59-local-") as tmp:
    print(json.dumps(asyncio.run(exercise(Path(tmp))),indent=2,sort_keys=True))
