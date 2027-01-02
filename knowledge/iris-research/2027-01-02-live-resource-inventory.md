# 2027-01-02 — Live resource inventory

Event: RESOURCE-INVENTORY-20270102-1332-ICT

Baseline read: README blob 467119fad02e1b14a3ed14b9532bcfa75690a1b4; SUMMARY blob c762a2cd4930487382ec8acd74e5db52a0bf8572; Dec 31 sparse readback and Bug Indicator chapters; runtime README and workflow session state. No production changes or provider dispatch.

| Resource | Invocation / dependency | Observed result | Limit |
|---|---|---|---|
| IRIS MCP | existing connected iris_ping | status ok, service iris-core-runtime | no worker dispatch tested |
| GitHub | connected prasong-me fetch_file main | research and runtime source read | write and quota separate |
| Resume | resume_load | Portable-Memory-Ledger main blob 246d8cbc6d76b3813bd1016e2e95285995cec033, 19286 bytes | index dated Dec 18, not current research baseline |
| Storage / state | iris_state default limit 1, supabase_http | valid=true, 12605 entries, head 3e7896776fb2cb8fb5c0225d8e0e5b4d3df3cbbec9b416a64cec444e422bc2d3 | one returned entry, not full export |
| Edge worker | existing autonomous_job_result | job 9136, worker-job-9136-attempt-1, ledger_verify, verified, 2027-01-02T06:30:12Z | observed via ledger, not new dispatch |

All calls used existing connections; no paid compute invoked; account quota/billing not verified. CPU/GPU/RAM, native iOS execution, new runner dispatch, OAuth refresh and arbitrary worker execution remain unproven in this round. Historical Rootbook candidate compile failure run 52154826202 is not a fresh test. Next: inspect existing compute and runner entitlement and test only zero-cost permitted execution. No new service or production change.
