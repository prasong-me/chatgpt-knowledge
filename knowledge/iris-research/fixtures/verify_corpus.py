#!/usr/bin/env python3
"""Offline public research verifier; requires Python cryptography."""
import base64, gzip, hashlib, json, sys
from pathlib import Path
from cryptography.hazmat.primitives import serialization
from cryptography.exceptions import InvalidSignature

def rfc9530_sha256(data: bytes) -> str:
    return "sha-256=:" + base64.b64encode(hashlib.sha256(data).digest()).decode("ascii") + ":"

def dsse_pae(ptype: str, body: bytes) -> bytes:
    t = ptype.encode("utf-8")
    return b" ".join([b"DSSEv1", str(len(t)).encode(), t, str(len(body)).encode(), body])

def verify_ed25519(pub, sig: bytes, msg: bytes) -> bool:
    try:
        pub.verify(sig, msg)
        return True
    except InvalidSignature:
        return False

def main(fixture_dir: str) -> None:
    if not __debug__:
        raise RuntimeError("Run without Python -O; research assertions must be enabled")
    d = Path(fixture_dir)
    r16 = json.loads((d / "golden-corpus-r16.json").read_text(encoding="utf-8"))
    r17 = json.loads((d / "golden-corpus-r17.json").read_text(encoding="utf-8"))
    raw = r16["payload_utf8"].encode("utf-8")
    assert len(raw) == r16["payload_length"]
    assert rfc9530_sha256(raw) == r16["repr_digest"]
    hr = r17["http_representation"]
    gz = base64.b64decode(hr["gzip_representation_b64"], validate=True)
    assert len(gz) == hr["gzip_bytes"]
    assert rfc9530_sha256(gz) == hr["gzip_repr_and_content_digest"]
    assert hr["gzip_repr_and_content_digest"] != hr["origin_repr_and_content_digest"]
    decoded = gzip.decompress(gz)
    assert decoded == raw
    assert rfc9530_sha256(decoded) == hr["decoded_artifact_digest"]
    dsse = r17["dsse_ed25519"]
    pub = serialization.load_der_public_key(base64.b64decode(dsse["public_key_spki_b64"], validate=True))
    sig = base64.b64decode(dsse["signature_b64"], validate=True)
    ptype = dsse["payload_type"]
    pae = dsse_pae(ptype, decoded)
    assert len(pae) == r16["pae_length"]
    assert hashlib.sha256(pae).hexdigest() == r16["pae_sha256"]
    ok_valid = verify_ed25519(pub, sig, pae)
    ok_payload_mut = verify_ed25519(pub, sig, dsse_pae(ptype, decoded.replace(b"s1", b"s2")))
    ok_type_mut = verify_ed25519(pub, sig, dsse_pae("application/json", decoded))
    assert ok_valid and not ok_payload_mut and not ok_type_mut
    assert r16["snapshot_task_key"] is None and r17["snapshot_task_key"]["value"] is None
    print(json.dumps({"verifier":"verify_corpus.py","gzip_bytes":len(gz),"gzip_digest_ok":True,
        "decoded_artifact_matches_raw":True,"dsse_valid_after_gunzip":ok_valid,
        "dsse_payload_mutated":ok_payload_mut,"dsse_type_mutated":ok_type_mut,
        "snapshot_task_key":None,"status":"PASS"}))

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).resolve().parent))
