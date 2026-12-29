# R44 — Reuse provider result references from the actual pinned Agents SDK

The distinction is between the whole agent execution, a provider model response, durable owner evidence, and presentation. This is ChatGPT/Dot source research; no newly observed Gemini result is attributed here.

## 1. New capability from the installed dependency contract

The runtime already uses an Agents SDK Runner and records the operation result hash and trace, then returns final output to its caller. Its completion event does not persist the last model's response reference. The separate lifecycle hook reports usage. This is why a trace, checkpoint, or output hash cannot be treated as a provider response ID. There is no real ID to recover from the existing historical bounded readback.

The actual dependency pins openai-agents 0.27.0. The exact public upstream tag was opened:
- [result.py at v0.27.0](https://github.com/openai/openai-agents-python/blob/v0.27.0/src/agents/result.py): `last_response_id` is the last element's response ID, or None when the list is empty.
- [items.py](https://github.com/openai/openai-agents-python/blob/v0.27.0/src/agents/items.py): the model response field is optional across providers.
- [openai_responses.py](https://github.com/openai/openai-agents-python/blob/v0.27.0/src/agents/models/openai_responses.py): the Responses adapter maps the provider response object's ID into the model response field.
- [fake_id.py](https://github.com/openai/openai-agents-python/blob/v0.27.0/src/agents/models/fake_id.py): SDK normalization distinguishes its placeholder from an actual reference.

The upstream [Responses retrieval endpoint](https://developers.openai.com/api/reference/resources/responses/methods/retrieve) and [background guide](https://developers.openai.com/api/docs/guides/background) allow lookup of an existing retained response rather than creating a new request. Retention and data-control settings determine whether lookup remains possible. See [platform data controls](https://developers.openai.com/api/docs/guides/your-data). Retrieving one model response does not reconstruct a multi-tool agent run or independently verify the owner ledger.

## 2. Candidate that can be used with the existing result, without new runtime

[Provider reference helper](fixtures/provider_result_reference_r44.py) captures the SDK's normalized last model reference from the actual `RunResult`. A missing reference remains absent, including the SDK placeholder. For an already bound private Responses client, `retrieve_existing` issues exactly one retrieve call and compares the returned identity. No model execution, creation, retry, cancellation, or owner mutation. The adapter does not choose a provider or project from a reference string. Provider retention and authenticated access still apply. The caller uses the initial owner-authenticated result context; a private provider reference must not be emitted in a public log, page, or research packet.

Offline actual work: compiled the new helper, executed the exact pinned SDK property extracted from the official tag together with the exact upstream normalization code. An empty SDK response list produced an absent reference and made no call to the provided transport. This is a local contract exercise using a minimal empty result, not a live provider call or recovery proof. Existing runtime source was read, not modified. No private response ID, credential, or raw readback was obtained or published.

## 3. Independent provenance is not provider result or presentation

New operational detail from the [GitHub CLI attestation verification manual](https://cli.github.com/manual/gh_attestation_verify): source repository and signer workflow are separate constraints; for reusable workflows it is the reusable signer that needs binding. Predicate type constrains the nature of the claim. [Offline verification documentation](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/verify-attestations-offline) distinguishes trusted root/bundle verification and live repository identity; repository-name reuse can only be reconciled by separate identity evidence. These are concrete ways to validate an actual authorized attestation, rather than interpreting a build hash or observed provider response as independent verification. No independent signer was invoked and no new attestation is asserted.

For the client, the R43 presentation can render bounded status from an already saved owner record without showing the provider identifier or calling an operation again. Its text and UI are different from provider retrieval and remain usable even if an expiring provider ID disappears. No new host or deployment is necessary for this local capability.

**Next real integration boundary:** only when an actual private result consumer and its saved reference are available, connect this helper to that existing consumer. Do not announce recovered data or add a storage owner by inference. Keep the independent verifier and actual source receipt separate. No production change, new credentials, or external transmission was made.
