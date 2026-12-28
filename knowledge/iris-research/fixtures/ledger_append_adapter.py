"""R21 caller adapter for the existing scope-bound IRIS ledger contract.
No owner state, authorization or storage implementation is introduced here.
"""
import hashlib
import json
import re

def payload_bytes(payload):
    return json.dumps(payload, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")

def append_with_receipt(ledger, bound_scope, scope, event_type, payload, duplicate_exc_types=()):
    """bound_scope must come from the trusted ledger factory, not request data.
    For file mode, bind the existing scoped workspace; PG/HTTP provide scope_id.
    Never pass a credential or use this function as an authorization mechanism.
    """
    if not isinstance(payload, dict):
        raise TypeError("payload object required")
    eid = payload.get("evidence_id")
    expected = payload_bytes(payload)
    base = dict(schema="iris.ledger-append-receipt/v1", scope_id=scope,
                evidence_id=eid, event_type=event_type,
                payload_sha256=hashlib.sha256(expected).hexdigest())
    def result(outcome, reason, entry_hash=None):
        return {**base, "outcome": outcome, "reason": reason, "entry_hash": entry_hash}
    if not isinstance(eid,str) or not eid.strip() or not isinstance(event_type,str) or not event_type:
        return result("INVALID_INPUT","EVIDENCE_ID_AND_EVENT_REQUIRED")
    if not scope or scope != bound_scope or getattr(ledger,"scope_id",bound_scope) != bound_scope:
        return result("SCOPE_MISMATCH","LEDGER_SCOPE_BINDING_MISMATCH")
    def matching(rec):
        return (isinstance(rec,dict) and rec.get("scope_id",bound_scope)==scope
                and rec.get("event_type")==event_type and isinstance(rec.get("payload"),dict)
                and payload_bytes(rec["payload"])==expected)
    def valid_hash(rec):
        return isinstance(rec,dict) and isinstance(rec.get("entry_hash"),str) and bool(re.fullmatch("[0-9a-f]{64}",rec["entry_hash"]))
    def resolve():
        verification, entries = ledger.read_snapshot(limit=100)
        if not isinstance(verification,dict) or verification.get("valid") is not True or not isinstance(entries,list):
            return result("DUPLICATE_UNRESOLVED","OWNER_SNAPSHOT_NOT_VERIFIED")
        candidates = [r for r in entries if isinstance(r,dict) and isinstance(r.get("payload"),dict) and r["payload"].get("evidence_id")==eid]
        if len(candidates)!=1 or not valid_hash(candidates[0]):
            return result("DUPLICATE_UNRESOLVED","EXACT_ENTRY_NOT_VISIBLE")
        rec=candidates[0]
        if not matching(rec):
            return result("EVIDENCE_ID_CONFLICT","SAME_ID_DIFFERENT_SCOPE_EVENT_OR_PAYLOAD")
        return result("IDEMPOTENT_REUSED","EXACT_SCOPE_EVENT_PAYLOAD_MATCH",rec["entry_hash"])
    try:
        response=ledger.append(event_type,payload)
    except duplicate_exc_types:
        return resolve()
    if isinstance(response,dict) and response.get("duplicate") is True:
        # A contradictory duplicate ID is not safe to resolve as the requested ID.
        if response.get("evidence_id") != eid:
            return result("APPEND_UNRESOLVED","DUPLICATE_RESPONSE_ID_MISMATCH")
        return resolve()
    if not valid_hash(response) or not matching(response):
        return result("APPEND_UNRESOLVED","OWNER_RESPONSE_NOT_BOUND")
    return result("APPENDED","NEW_ENTRY_WRITTEN",response["entry_hash"])
