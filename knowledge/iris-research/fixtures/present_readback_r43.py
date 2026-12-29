"""Offline presentation of an existing bounded readback; no owner or network call."""
from __future__ import annotations
import html
import json
import sys
from pathlib import Path

def present(record):
    if not isinstance(record, dict) or record.get("invoked_tool") != "ck_checkpoints":
        raise ValueError("Expected bounded checkpoint readback")
    # Only known status tokens are displayed. Unknown values are not interpreted.
    def status(name, known):
        value = record.get(name)
        return value if isinstance(value, str) and value in known else "UNKNOWN"
    def flag(name):
        value = record.get(name)
        return value if type(value) is bool else None
    def count(name):
        value = record.get(name)
        return value if type(value) is int and value >= 0 else None
    projection = {
        "kind": "historical_readback_presentation",
        "workflow": status("recorded_workflow_status", {"EXECUTED_UNVERIFIED","VERIFIED","FAILED","BLOCKED"}),
        "verifier": status("recorded_verifier_status", {"NOT_CONFIGURED","VERIFIED","FAILED","UNVERIFIED"}),
        "checkpoint_count": count("owner_count"),
        "owner_bytes_unchanged": flag("owner_bytes_unchanged"),
        "live_mcp": flag("live_mcp"),
        "execution_invoked": flag("ck_run_invoked"),
        "external_verifier_invoked": flag("external_verifier_invoked"),
    }
    labels = {"workflow":"Workflow (recorded)", "verifier":"Verifier (recorded)",
              "checkpoint_count":"Checkpoint count (recorded)",
              "owner_bytes_unchanged":"Owner bytes unchanged (recorded)",
              "live_mcp":"Live MCP", "execution_invoked":"Execution invoked",
              "external_verifier_invoked":"External verifier invoked"}
    def human(value):
        return "Unknown" if value is None else str(value)
    text = "Historical readback only; not a fresh owner observation or new verification.\n" + "\n".join(
        f"{label}: {human(projection[key])}" for key,label in labels.items())
    rows = "".join(f"<dt>{html.escape(label)}</dt><dd>{html.escape(human(projection[key]))}</dd>" for key,label in labels.items())
    page = ('<!doctype html><html lang="en"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'">'
            '<title>Historical readback</title><style>body{font:1rem system-ui;max-width:40rem;margin:auto;padding:1rem;line-height:1.55}dt{font-weight:600;margin-top:.8rem}dd{margin-left:0;overflow-wrap:anywhere}</style>'
            '<main><h1>Historical readback</h1><p>Recorded result only. Not a fresh owner observation or new verification.</p><dl>'
            + rows + '</dl></main></html>')
    # A host can render the text and structured data; no UI capability is claimed here.
    return {"content":[{"type":"text","text":text}],"structuredContent":projection}, page

if __name__ == "__main__":
    record = json.loads(Path(sys.argv[1]).read_text())
    result, page = present(record)
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    (out / "text-fallback.json").write_text(json.dumps(result, indent=2) + "\n")
    (out / "readback.html").write_text(page + "\n")
