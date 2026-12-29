"""Exercise the candidate with actual original local owner and synthetic text only."""
import hashlib
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from iris_core_runtime.errors import RuntimeGuardError
from iris_core_runtime.evidence import EvidenceLedger
from iris_core_runtime.local_agent_output import retain_local_output, recover_local_output

def completed(ledger, workspace, request, run, text):
    ref = retain_local_output(workspace, ledger, run, text)
    ledger.append("openai_agent_run_completed", {
        "evidence_id": run, "request_evidence_id": request, "status": "model_completed",
        "output_sha256": hashlib.sha256(text.encode()).hexdigest(),
        "output_chars": len(text), "output_artifact": ref,
    })

with tempfile.TemporaryDirectory() as td:
    workspace = Path(td)
    ledger = EvidenceLedger(workspace)
    text = "Synthetic local mechanism exercise — ตัวอย่าง"
    run = "openai-run-" + "1" * 32
    req = "synthetic-request"
    # Production shape: bytes and completion event exist before HTTP response.
    completed(ledger, workspace, req, run, text)
    del ledger
    # Treat the response as lost; reconstruct owner and recover actual saved bytes.
    second = EvidenceLedger(workspace)
    result = recover_local_output(workspace, second, req)
    assert result["final_output"] == text and result["status"] == "RECOVERED_EXISTING_RESULT"
    assert second.verify()["entries"] == 1
    try:
        retain_local_output(workspace, second, run, "different payload")
        raise AssertionError("overwrite accepted")
    except RuntimeGuardError as e:
        assert str(e) == "LOCAL_RESULT_ID_CONFLICT"
    orphan = "openai-run-" + "2" * 32
    retain_local_output(workspace, second, orphan, "orphan")
    assert recover_local_output(workspace, second, "unrecorded", orphan)["status"] == "NOT_RECORDED"
    completed(second, workspace, req, "openai-run-" + "3" * 32, "second completed run")
    assert recover_local_output(workspace, second, req)["status"] == "AMBIGUOUS_REQUEST"
    assert recover_local_output(workspace, second, req, run)["final_output"] == text
    assert second.verify()["entries"] == 2
    target = workspace / "agent-results" / (run + ".txt")
    target.write_text("corrupted test artifact")
    try:
        recover_local_output(workspace, second, req, run)
        raise AssertionError("corrupt result accepted")
    except RuntimeGuardError as e:
        assert str(e) == "LOCAL_RESULT_BYTES_MISMATCH"
    print(json.dumps({"test_data":"synthetic local fixture only", "owner":"original EvidenceLedger",
        "completed": ["result after lost delivery", "no overwrite", "orphan not completed",
        "ambiguous request and exact run", "corruption detected"], "passed":5,
        "no_model_run":True, "no_production_owner":True}, indent=2))
