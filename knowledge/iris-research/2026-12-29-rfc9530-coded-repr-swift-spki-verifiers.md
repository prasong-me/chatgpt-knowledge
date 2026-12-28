# 2026-12-29 — RFC 9530 coded representation, Swift SPKI adapter and runnable corpus verifiers (R18)

## Outcome and runnable artifacts

Round 18 combines the Gemini result with the shared R16 and R17 fixtures. The following files are real, standalone source files in this GitBook, not production deployment:

- [Node verifier](fixtures/verify_corpus.mjs) — standard Node libraries; zero network, no persistent secrets.
- [Python verifier](fixtures/verify_corpus.py) — requires the installed `cryptography` package; no network at runtime.
- [Swift CryptoKit adapter](fixtures/VerifyCorpus.swift) — source candidate, **UNEXECUTED**, accepts raw fixture values; not a verified macOS/iOS build.
- [R16 raw corpus](fixtures/golden-corpus-r16.json) and [R17 signed and gzip corpus](fixtures/golden-corpus-r17.json) remain unchanged.

Run from the fixtures directory: `node verify_corpus.mjs` and `python3 verify_corpus.py`. An optional fixture directory may be passed. These scripts are adapted from the Gemini R18 source by adding actual PAE SHA-256/length checks, default paths, the origin identity positive case, content-type coverage in the proxy signature, and rejecting optimized Python execution that would suppress assertions. No production key or credentials are involved.

## New empirical results

Gemini reported both verifiers exited 0. Independently executed the adapted files against the exact GitHub fixtures in an isolated local runtime; both exited 0:

```text
v24.24.0
{"verifier":"verify_corpus.mjs","gzip_bytes":81,"gzip_digest":"sha-256=:s0AtrHePXL+NeckbkZv++N6cVp/LHrItnOueEImPMbw=:","origin_verify_on_identity":true,"origin_verify_on_gzip_coded_repr":false,"proxy_verify_on_gzip_coded_repr":true,"dsse_valid_after_gunzip":true,"dsse_payload_mutated":false,"dsse_type_mutated":false,"snapshot_task_key":null,"status":"PASS"}
Python 3.12.16
{"verifier": "verify_corpus.py", "gzip_bytes": 81, "gzip_digest_ok": true, "decoded_artifact_matches_raw": true, "dsse_valid_after_gunzip": true, "dsse_payload_mutated": false, "dsse_type_mutated": false, "snapshot_task_key": null, "status": "PASS"}
```

These are deterministic artifact checks plus randomized ephemeral transport-key signatures over synthetic RFC 9421 signature bases, not real proxy network traffic, HTTP structured-field parsing, authority validation, or production integration.

## Data flow

```text
raw artifact bytes -> DSSE PAE -> producer signature
       |
       +-> identity HTTP representation (digest over 80 bytes)
              -> proxy gzip representation (digest over 81 coded bytes)
              -> proxy signature covers changed coding/digests
              -> receiver checks wire representation
              -> gunzip restores raw artifact -> producer DSSE verifies
```

For complete messages, RFC 9530 Content-Digest and Repr-Digest are computed over the coded representation here. An identity digest cannot be reused as the gzip Repr-Digest. The decoded artifact digest and DSSE signature are separate; losing an origin transport signature after changing covered digest fields does not invalidate the preserved artifact signature. Cryptographic verification alone does not establish owner/key authority. Key trust, scope, freshness and role remain independently evaluated.

The Swift adapter checks the exact canonical Ed25519 DER SPKI header (44 bytes overall; 12-byte prefix, OID 1.3.101.112, absent algorithm parameters, zero unused bits), then passes raw 32-byte key to CryptoKit. Candidate source only; no Swift result claimed. A separate native caller can pass R16/R17 fixture bytes and the public key/signature.

## Continuity

Use these real fixtures to extend the independent verifier and adapter; do not change the existing owner storage, GitHub read-only runner or production IRIS schema. The snapshot task key remains null because no authoritative contract is established. R19 research: lab key-role/rotation/freshness fixture; malformed SPKI, stale declared digest, and distinction between cryptographic verification and trust; separate Swift/PG CI candidates while retaining the verified Node/Python commands. Do not rerun already-proven cases merely to report them again; build on them.

## Primary sources

- [RFC 9530 §6.3/6.5 and B.4/B.5](https://www.rfc-editor.org/rfc/rfc9530.html#appendix-B.4)
- [RFC 9421](https://www.rfc-editor.org/rfc/rfc9421.html)
- [RFC 8410](https://www.rfc-editor.org/rfc/rfc8410.html)
- [DSSE protocol](https://github.com/secure-systems-lab/dsse/blob/master/protocol.md)
- [Apple CryptoKit Curve25519.Signing.PublicKey](https://developer.apple.com/documentation/cryptokit/curve25519/signing/publickey)
