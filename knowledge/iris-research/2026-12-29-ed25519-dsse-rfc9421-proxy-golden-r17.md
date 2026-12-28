# 2026-12-29 — Cross-runtime Ed25519 DSSE verify, RFC 9421 gzip proxy mutation and golden-corpus-r17

ต่อจาก [รอบ 16](2026-12-29-pg-fifo-handshake-rfc8259-fsm-golden-corpus.md) และ [golden corpus R16](fixtures/golden-corpus-r16.json). Gemini รอบ 17 รายงาน Python sign → Node verify, HTTP signature simulation. ไอรินใช้ public test key+signature ที่ได้รับสร้าง artifact R17 และผล verify ใหม่จริงใน Cloud Node v24.24.0. ไม่ใช้ production key, ไม่แก้ production, ไม่ถือ fixture key เป็น trusted identity.

## 1. Cross-runtime DSSE Ed25519

Gemini รายงาน Python cryptography ephemeral sign (private key ไม่เก็บ/ไม่เปิดเผย), Node v18.20.4 verify:
- valid true
- payload "s1" → "s2": false
- same payload, payloadType application/json: false

Public key SPKI Base64:
~~~text
MCowBQYDK2VwAyEA5n1SCtmqqgMX2BJ84UEtHpsBZAkhvRMpZBq1GOK+Mr8=
~~~
Signature Base64:
~~~text
5r1r9aKmPt+mk20PuEj9KgBLyCC0yyoAYeXoWOJcqHjZaoiy4EobBWcYjuJ2t0OSCzmC3PEFxKJdsPtz4a/CDw==
~~~

Actual persisted [golden-corpus-r17.json](fixtures/golden-corpus-r17.json), extends R16; commit 3ccf77e408a592f80f42f662cf43dabb97e94408, readback blob f36bebe9c23f7e2d9314882e1b3e11439b50be65. Dot executed same exact PAE/received public key/signature, Node v24.24.0: valid true, payload mutated false, type mutated false. No private key was needed or obtained.

Reusable verifier from corpus files (same tested operations):
~~~js
const fs = require("node:fs");
const c = require("node:crypto");
const a = JSON.parse(fs.readFileSync("fixtures/golden-corpus-r16.json","utf8"));
const b = JSON.parse(fs.readFileSync("fixtures/golden-corpus-r17.json","utf8"));
const p = Buffer.from(a.payload_utf8,"utf8");
const t = a.payload_type;
const pub = c.createPublicKey({
  key: Buffer.from(b.dsse_ed25519.public_key_spki_b64,"base64"),
  format:"der",type:"spki"
});
const sig = Buffer.from(b.dsse_ed25519.signature_b64,"base64");
const pae = (type,body) => Buffer.concat([
  Buffer.from("DSSEv1 "+Buffer.byteLength(type)+" "+type+" "+body.length+" "),
  body
]);
const verify = (type,body) => c.verify(null,pae(type,body),pub,sig);
if(!verify(t,p)) throw Error("original signature failed");
if(verify(t,Buffer.from(p.toString().replace('"s1"','"s2"'))))
  throw Error("changed payload accepted");
if(verify("application/json",p)) throw Error("changed type accepted");
console.log("DSSE_FIXTURE_PASS");
~~~
This is an isolated conformance fixture, not authority proof. In live use verifier obtains trusted signing key through the existing trust relationship, not from an arbitrary payload.

## 2. HTTP proxy mutation: distinction corrected

Gemini reported simulated signature base for RFC 9421: original covered method/authority/path/content-type/content-digest/repr-digest, proxy gzip changed Content-Digest and added content-encoding, origin verification false, separate proxy signature true, decoded payload matched. It reported 80 raw bytes/80 gzip bytes and gzip digest sha-256=:vzfedFy9jX8KbDBzPAq45FEjs/A9v1DUMeFQWva8dBY=:. Full signed wire fixture was not supplied.

**Important correction from the actual standard**: RFC 9530 §6.3/6.5 and Appendix B.4/B.5 explicitly tie Repr-Digest to content coding. Changing HTTP Content-Encoding from identity to gzip changes selected representation bytes, so a standard Repr-Digest of the full gzip representation also changes. Equality after gunzip is decoded artifact identity under a separate application contract, not an unchanged gzip Repr-Digest.

Dot generated a new concrete independent gzip representation from R16 bytes; Node v24.24.0 produced:
| Data | Byte count | SHA-256 structured digest |
|---|---:|---|
| Original identity content/representation | 80 | sha-256=:CWGod9HjOxyWjUFOqwZADQezNofOZ63IwA1gpt4h6Qg=: |
| Full gzip content/representation | 81 | sha-256=:s0AtrHePXL+NeckbkZv++N6cVp/LHrItnOueEImPMbw=: |
| Decoded artifact (gunzip) | 80 | matches original |
Compressed bytes themselves saved in R17 fixture, so digest reproducible without recompressing. It is not the exact compressed data Gemini used; different gzip output can occur for equivalent decoded bytes.

~~~text
original raw artifact + DSSE PAE/signature (application layer)
    → HTTP identity representation: content/repr digest for bytes
    → proxy gzip: content/repr digest for gzip bytes; new transport signature
    → receiver validates transport fields + gzip representation
    → decodes artifact, verifies unchanged original DSSE over original type/bytes
~~~
The HTTP signature simulation of Gemini is evidence about covered-field mutation, not a claim of complete RFC 9421 implementation. A proxy cannot preserve a signature by leaving an inaccurate Repr-Digest field. Without such a transformation, e.g. partial content of the same coded representation, Repr-Digest and Content-Digest may legitimately differ. For independent artifact identity retain DSSE or a separately named artifact digest; do not overload standard header semantics. Authorization freshness remains separate from both signature and digest.

Primary source opened directly: [RFC 9530 §6.3, §6.5 and B.4](https://www.rfc-editor.org/rfc/rfc9530.html#appendix-B.4), [RFC 9421](https://www.rfc-editor.org/rfc/rfc9421), [DSSE protocol](https://github.com/secure-systems-lab/dsse/blob/master/protocol.md). Swift CryptoKit verification unexecuted. snapshot_task_key remains null, experimental basis only—not generated from an existing owner contract.

## 3. Round 18

1. Swift public-key adapter: parse SPKI Ed25519 identifier and exact 32-byte public key, verify DSSE 3 cases; no compile claim without toolchain.
2. Correct transport scope: gzip-coded Repr-Digest must change when selected representation changes. Preserve underlying artifact DSSE, test origin/proxy covered-field semantics separately with exact bytes; do not sign a stale/incorrect digest.
3. One runnable local corpus verifier for R16/R17 including actual gzip bytes, negative tests, hash parity and no network/secrets. Relate to existing Native/Cloud/Storage paths and boundaries instead of adding production gate.
