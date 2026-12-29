# R54 — Existing two-tier dispatch: distinguish an acknowledged operation from missing output

The R52 retained-result candidate is the base for this change. R53 is an independent Agent association change. This round connects existing route outcomes to the existing recovery record instead of creating a new runner or gate.

## Actual route and configuration contract

The [deployment route selection](https://github.com/prasong-me/iris-core-runtime/blob/main/iris_core_runtime/tools.py) reads IRIS_ROUTES, the two route names and bounded attempts; the caller cannot supply its own route. The [README](https://github.com/prasong-me/iris-core-runtime/blob/main/README.md) gives a generic HTTPS placeholder. The [Render config](https://github.com/prasong-me/iris-core-runtime/blob/main/render.yaml) and [Vercel config](https://github.com/prasong-me/iris-core-runtime/blob/main/vercel.json) do not define a specific operation's idempotency contract. [Existing runtime tests](https://github.com/prasong-me/iris-core-runtime/blob/main/tests/test_runtime.py) explicitly expect primary failure/exception to use secondary and recovery evidence after exhaustion. These are source contracts; actual target configuration and behavior are not established here.

[Original routes.py](https://github.com/prasong-me/iris-core-runtime/blob/main/iris_core_runtime/routes.py) collapses body read or decode failure into generic non-ok after an HTTPS POST. [Original controller](https://github.com/prasong-me/iris-core-runtime/blob/main/iris_core_runtime/controller.py) treats non-ok as another attempt/fallback. Thus even a previously received success-class status can lead to retransmission if body delivery fails. That is an identified source control-flow issue; no actual external duplicate operation was observed.

[RFC 9110 §9.2.2](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2) distinguishes a non-idempotent retry from reliable knowledge that an effect is idempotent or was not applied; [§15.3](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.3) defines success-class responses (202 is acceptance, not completion). [Python subprocess documentation](https://docs.python.org/3/library/subprocess.html#subprocess.run) describes process timeout/termination, which does not undo preceding effects. [Python urllib errors](https://docs.python.org/3/library/urllib.error.html) distinguishes an HTTP error response from other transport failures. None supplies evidence of a specific configured target's business effect.

## Narrow implementation in the existing route and controller

[Two-file candidate patch](fixtures/dispatch-effect-r54.patch) adds an effect observation to actual route results and their already-existing attempt metadata. Syntax/serialization/configuration failure known before invocation is distinguished from a nonzero process exit, timeout, HTTP error/unknown outcome, import or callable exception after possible effects, successful adapter return, and HTTP acceptance. An existing selected-route success does not conceal prior unresolved attempts; the existing DISPATCH_FINISHED payload carries that distinction. The HTTP response cap remains 1,000,000 bytes; a result exactly at the cap is marked as such, not claimed full endpoint bytes.

One specific control-flow change is based on observed source-level evidence: if an actual HTTPS success-class status was seen and the response body then fails to arrive/decode, the candidate keeps that status and records `ROUTE_ACKNOWLEDGED_OUTPUT_UNAVAILABLE` using the existing recovery_pending path. It does not submit that same work again to primary or secondary in this tick simply because delivery failed. It does not declare work completed. It does not grant permission to retrieve a raw private result or invent a target's recovery endpoint.

For no observed success status, existing configured retries/fallback remain unchanged because actual target-specific effect/idempotency relations are not established; the candidate explicitly records their uncertainty, not a new safe-retry claim. Generic custom runner behavior and genuine preparation failures retain existing failover. No new gate, approval rule, route configuration flag, idempotency header or implication that separate target resources share the same effect owner.

## Actual local evidence

Patch over R52 controller (SHA-256 `a02a659b4f272341667512029cbfed070b0d6456e92c22287a63af64069fc3a2`) and original routes.py (SHA-256 `4e2c623853c0914d2ed0a589d404854804d835aaa3cafba47388d2f2116764c1`) applied fresh with zero offset/fuzz, matched candidate bytes, and compiled. [Exercise](fixtures/exercise_dispatch_effect_r54.py) and [observed output](fixtures/dispatch-effect-run-r54.json) used actual fitted controller/owner, actual benign local command and callable paths, and explicitly synthetic HTTPS transport only.

Nine new cases passed:
- 202 with body timeout and 200 with invalid body UTF-8: one submission in the synthetic transport (configured budget three), no secondary, existing recovery record.
- Invalid HTTPS configuration: no invocation; original fallback works.
- Missing acknowledgment and HTTP 503: unknown effects remain visible; existing configured behavior unchanged, not proven safe.
- Real benign local command exits nonzero after writing a fixture marker; real callable throws after a fixture side effect: neither is classified no-effect.
- Exactly-at-cap result reports bounded capture; 202 with returned body remains adapter success/accepted observation, not business completion proof.

Patch SHA `22c2942353e63301873742abb9d0b88cf214973398aeb20d2d3cd2a9e3d3f107`; exercise SHA `768b770060e18c6d59dfc801665a69827eb74e9717bf483f00ab07a271569fcd`; observed JSON SHA `6495056fcbb14668891c681d5c1f8c8912c66321da13b0aef19623838a00abe3`. No live HTTPS operation, provider call, production write, deployment, full CI or prior fixture rerun. The new implementation only resolves the concrete positive-response/lost-output boundary; actual target contracts and remote result readback remain needed for unknown-effect reconciliation.
