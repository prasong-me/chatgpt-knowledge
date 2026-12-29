"""Actual fitted Agent adapter + local ledger/shell emitter; synthetic SDK and tools."""
import asyncio
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import ModuleType, SimpleNamespace

from iris_core_runtime.evidence import EvidenceLedger
from iris_core_runtime.errors import RuntimeGuardError
from iris_core_runtime.agent_attempt import resolve_agent_attempt, recover_agent_attempt_output, register_agent_attempt
from iris_core_runtime.supabase_http import SupabaseHttpEvidenceLedger
from continuity_kernel.agent_events import ShellEventRuntime

REQUEST="synthetic-request"
TEXT="ไทย😀\n"
os.environ["IRIS_STORAGE_BACKEND"]="file"
# Dummy marker only; the SDK class is replaced before adapter import. No provider I/O.
os.environ["OPENAI_API_KEY"]="synthetic-lab-not-a-credential"
os.environ["IRIS_OPENAI_MODEL"]="synthetic-model"

def setup(workspace, mode):
    tools=ModuleType("iris_core_runtime.tools")
    tools.ToolContext=object
    def no_dispatch(*a,**k): raise AssertionError("external dispatch not allowed in exercise")
    tools.dispatch=no_dispatch
    sys.modules["iris_core_runtime.tools"]=tools
    sdk=ModuleType("agents")
    class Value:
        def __init__(self,**kw): self.__dict__.update(kw)
    sdk.Agent=sdk.FunctionTool=sdk.RunConfig=Value
    sdk.RunHooks=object
    class Runner:
        @staticmethod
        async def run(agent,user_input,*,max_turns,run_config,hooks):
            # Prove early association was truly written before synthetic provider entry.
            ledger=EvidenceLedger(workspace)
            with ledger.lock.open("a+"): pass
            rows=ledger.read_recent(100)
            matching=[r["payload"] for r in rows
                if r["event_type"]=="openai_agent_run_registered"
                and r["payload"]["trace_id"]==run_config.trace_id]
            assert len(matching)==1 and matching[0]["request_evidence_id"]==REQUEST
            with (workspace/"model-calls.txt").open("a") as f:f.write("one\n")
            await hooks.on_agent_start(None,agent)
            await asyncio.gather(*(hooks.on_llm_start(None,agent,None,[]) for _ in range(3)))
            await hooks.on_agent_end(None,agent,TEXT)
            return SimpleNamespace(final_output=TEXT)
    sdk.Runner=Runner
    sys.modules["agents"]=sdk
    from iris_core_runtime import openai_runtime as adapter
    if mode!="normal":
        class StopLedger(EvidenceLedger):
            def append(self,event_type,payload):
                if event_type=="openai_agent_run_registered" and mode=="registration_failure":
                    raise RuntimeGuardError("synthetic registration refusal")
                if event_type=="openai_agent_run_completed" and mode=="before":
                    os._exit(31)
                result=super().append(event_type,payload)
                if event_type=="openai_agent_run_completed" and mode=="after":
                    os._exit(32)
                return result
        adapter.get_ledger=lambda root,scope:StopLedger(root)
    else:
        from iris_core_runtime.storage import get_ledger
        adapter.get_ledger=get_ledger
    spec=SimpleNamespace(description="synthetic read",input_schema={"type":"object"},handler=lambda *a:{})
    return adapter, spec

def run_attempt(workspace,mode):
    workspace.mkdir(exist_ok=True,parents=True)
    adapter,spec=setup(workspace,mode)
    return asyncio.run(adapter.execute_openai_agent(scope_id="lab",evidence_id=REQUEST,user_input="synthetic",
        workspace=workspace,tool_context=object(),tool_catalog={"iris_ping":spec},max_shell_calls=0))

def main():
    cases=[]
    with tempfile.TemporaryDirectory() as work:
        root=Path(work)
        for mode,code in [("before",31),("after",32)]:
            ws=root/mode
            child=subprocess.run([sys.executable,__file__,str(ws),mode],check=False)
            assert child.returncode==code
            ledger=EvidenceLedger(ws)
            resolved=resolve_agent_attempt(ledger,REQUEST)
            assert (ws/"model-calls.txt").read_text()=="one\n"
            assert len(list((ws/"agent-results").iterdir()))==1
            if mode=="before":
                assert resolved["status"]=="REGISTERED_OUTCOME_UNRESOLVED" and "completion" not in resolved
                assert recover_agent_attempt_output(ws,ledger,REQUEST)["status"]=="REGISTERED_OUTCOME_UNRESOLVED"
                cases.append("before completion append: original request finds exact attempt, not completed or rerun")
            else:
                assert resolved["status"]=="REGISTERED_COMPLETION_RECORDED"
                result=recover_agent_attempt_output(ws,ledger,REQUEST)
                assert result["private_result"]["final_output"]==TEXT
                cases.append("after completion append: new process recovers exact result from original request")
                for i in range(101): ledger.append("fixture_event",{"evidence_id":f"later-{i}"})
                assert recover_agent_attempt_output(ws,ledger,REQUEST)["private_result"]["final_output"]==TEXT
                cases.append("same existing owner resolves historical registered completion beyond window")
        ws=root/"refused"
        try:
            run_attempt(ws,"registration_failure")
            raise AssertionError("runner unexpectedly invoked")
        except RuntimeGuardError as e: assert str(e)=="synthetic registration refusal"
        assert not (ws/"model-calls.txt").exists()
        cases.append("unacknowledged registration does not enter synthetic runner")
        ws=root/"repeated"
        a=run_attempt(ws,"normal")
        b=run_attempt(ws,"normal")
        assert a["evidence_id"]!=b["evidence_id"]
        ledger=EvidenceLedger(ws)
        rows=ledger.read_recent(100)
        events=[r["payload"] for r in rows if r["event_type"]=="agent_runtime_event"]
        assert len(events)==12 and len({e["evidence_id"] for e in events})==12
        assert {e["run_evidence_id"] for e in events}=={a["evidence_id"],b["evidence_id"]}
        assert {e["session_id"] for e in events}=={REQUEST}
        for identity in (a["evidence_id"],b["evidence_id"]):
            assert sorted(e["event_ordinal"] for e in events if e["run_evidence_id"]==identity)==list(range(1,7))
            assert recover_agent_attempt_output(ws,ledger,REQUEST,identity)["private_result"]["final_output"]==TEXT
        assert a["ledger_events_written"]==6 and b["ledger_events_written"]==6
        # Completion payload records five preceding observations; response includes the sixth.
        assert all(r["payload"]["ledger_events_written"]==5 for r in rows if r["event_type"]=="openai_agent_run_completed")
        v=resolve_agent_attempt(ledger,REQUEST)
        assert v["status"]=="AMBIGUOUS_REQUEST" and len(v["run_ids"])==2
        assert resolve_agent_attempt(ledger,"other-request",a["evidence_id"])["status"]=="ATTEMPT_ASSOCIATION_CONFLICT"
        assert a["event_warnings"]==[] and b["event_warnings"]==[]
        shell_log=(ws/"continuity-kernel/agent-events/sessions"/REQUEST/"events.tsv").read_text().splitlines()
        assert len(shell_log)==13
        assert len({line.split("\t")[5] for line in shell_log[1:]})==12
        cases.append("two distinct explicit attempts share request/session, unique concurrent hook ledger and shell event identities, no implicit choice")
        class HttpSpy:
            def __init__(self):self.seen=[]
            def request(self,method,path,payload=None):
                assert method=="POST" and path=="/ledger/lab"
                assert payload["payload"]["evidence_id"]
                self.seen.append(payload)
                return {"ok":True}
        spy=HttpSpy();remote=SupabaseHttpEvidenceLedger("lab",spy)
        r=ShellEventRuntime(root/"http","lab",REQUEST,ledger=remote,run_evidence_id=a["evidence_id"])
        r.emit("test","OBSERVED",{"trace_id":"synthetic"})
        assert r.ledger_events_written==1 and not r.warnings and len(spy.seen)==1
        assert spy.seen[0]["payload"]["run_evidence_id"]==a["evidence_id"]
        cases.append("actual original HTTP ledger client accepts repaired event shape with synthetic transport")
        legacy=EvidenceLedger(root/"legacy")
        run="openai-run-"+"a"*32
        legacy.append("openai_agent_run_completed",{"evidence_id":run,"request_evidence_id":REQUEST,
              "status":"model_completed","trace_id":"iris-trace-"+"b"*32,"model":"synthetic-model"})
        assert resolve_agent_attempt(legacy,REQUEST)["status"]=="LEGACY_COMPLETION_RECORDED"
        class Window:
            def read_snapshot(self,limit):return {"valid":True,"entries":101},legacy.read_recent(100)
        assert resolve_agent_attempt(Window(),REQUEST)["status"]=="REQUEST_WINDOW_INCOMPLETE"
        assert resolve_agent_attempt(Window(),REQUEST,run)["status"]=="COMPLETION_ASSOCIATION_PARTIAL"
        cases.append("legacy completion distinct from partial history; exact run and request lookup are not interchangeable")
    print(json.dumps({"classification":"ACTUAL_ADAPTER_LOCAL_OWNER_SYNTHETIC_SDK",
        "passed":len(cases),"cases":cases,"real_provider":False,"real_remote":False,
        "production_modified":False,"remote_transport":"synthetic_spy"},indent=2,ensure_ascii=False))

if __name__=="__main__":
    if len(sys.argv)==3:
        run_attempt(Path(sys.argv[1]),sys.argv[2])
        raise AssertionError("child unexpectedly returned")
    main()
