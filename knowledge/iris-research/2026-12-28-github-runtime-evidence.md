# 2026-12-28 — GitHub Runtime: observed execution and result reuse

## Observation

The research on independent Compute, Persistence, and Delivery was followed by an actual GitHub Actions execution on the existing IRIS runtime. This is an execution record, not a proposed architecture.

| Actual source | Observed result |
|---|---|
| [run-operation](https://github.com/prasong-me/iris-core-runtime/actions/runs/52341540628/job/161885876482) | Completed successfully; executed the existing CK operation |
| [owner-readback](https://github.com/prasong-me/iris-core-runtime/actions/runs/52341540628/job/161886174397) | Completed successfully on a fresh hosted runner; resolved the prior receipt |
| [Runtime CI](https://github.com/prasong-me/iris-core-runtime/actions/runs/52341540664) | Tests and Gateway pagination contract passed |
| [Pages deployment](https://github.com/prasong-me/iris-core-runtime/actions/runs/52341960491) | Success |
| [Current main](https://github.com/prasong-me/iris-core-runtime/commit/69939a220c9f960d4cfad5a6a733187aa2aed813) | Observed HEAD after the integration |

The two job logs were read directly from GitHub Actions. Receipt sequence, receipt entry hash and action SHA-256 matched; count was 1 in both, hash validation true, and a cross-scope read was denied HTTP 403 in both jobs.

## Relation to the preceding research

The observation supports the distinction between ephemeral compute and owner-held result/state: the second runner retrieves the result associated with the first runner's existing receipt. It does not prove that every failure scenario in the previous chapter is solved or that the external durable-execution products should be deployed.

```
GitHub event -> existing run-operation -> owner storage/receipt
                                       -> fresh owner-readback -> existing result
GitHub Pages -> operator-facing delivery surface
```

[Existing command console](https://prasong-me.github.io/iris-core-runtime/command.html).

## Scope of evidence

VERIFIED: push-triggered execution and fresh-runner readback; exact receipt/action hash match, checkpoint count and foreign-scope denial; CI and Pages deployment statuses. NOT VERIFIED in these runs: interaction from a native iOS application, manual dispatch from the console, resume-reconstruct, independent verification, persistent MCP server. GitHub Actions is event-based compute, not a permanent FastAPI host.

Research continues from the real observed execution and its unresolved areas, without revisiting completed actions unnecessarily.
