"""Reference-only provider continuation for a completed Agents SDK run.

Use a private, already-authorized owner/caller. A model response is not the
whole agent run; this helper intentionally never starts a run or writes a ledger.
"""
from __future__ import annotations

from typing import Any

def capture(result: Any) -> dict[str, Any]:
    # Pinned Agents SDK exposes the last *model* response, not a trace ID.
    from agents.models.fake_id import normalize_response_id
    value = normalize_response_id(result.last_response_id)
    if not isinstance(value, str) or not value:
        return {"status": "REFERENCE_ABSENT", "model_response_id": None}
    return {"status": "REFERENCE_CAPTURED", "model_response_id": value}

async def retrieve_existing(reference: dict[str, Any], responses_client: Any) -> dict[str, Any]:
    """Use the previously bound Responses API client; perform only one GET.

    The caller must already know this reference belongs to that provider/project.
    This function does not discover credentials or infer ownership from the ID.
    The output is private; do not publish the provider response or its ID.
    """
    value = reference.get("model_response_id")
    if reference.get("status") != "REFERENCE_CAPTURED" or not isinstance(value, str) or not value or value == "__fake_id__":
        return {"status": "REFERENCE_ABSENT", "response": None}
    # No create(), Runner.run(), cancellation, or replacement computation.
    response = await responses_client.retrieve(value)
    if response.id != value:
        raise ValueError("PROVIDER_RESPONSE_ID_MISMATCH")
    return {"status": "REFERENCE_READ", "provider_status": response.status,
            "response": response}
