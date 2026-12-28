#!/usr/bin/env node
// Offline public research verifier. Ephemeral transport keys are lab-only.
import fs from "node:fs";
import path from "node:path";
import zlib from "node:zlib";
import crypto from "node:crypto";
import assert from "node:assert/strict";
import { fileURLToPath } from "node:url";

const rfc9530 = (buf) => "sha-256=:" + crypto.createHash("sha256").update(buf).digest("base64") + ":";
const dssePae = (ptype, body) => {
  const t = Buffer.from(ptype, "utf8");
  return Buffer.concat([Buffer.from("DSSEv1 " + t.length + " "), t, Buffer.from(" " + body.length + " "), body]);
};
const sigBase = (fields, vals, params) =>
  Buffer.from([...fields.map((f) => '"' + f + '": ' + vals[f]), '"@signature-params": ' + params].join("\n"), "utf8");
const dir = process.argv[2] ?? path.dirname(fileURLToPath(import.meta.url));
const r16 = JSON.parse(fs.readFileSync(path.join(dir, "golden-corpus-r16.json"), "utf8"));
const r17 = JSON.parse(fs.readFileSync(path.join(dir, "golden-corpus-r17.json"), "utf8"));
const raw = Buffer.from(r16.payload_utf8, "utf8");
assert.equal(raw.byteLength, r16.payload_length);
assert.equal(rfc9530(raw), r16.repr_digest);
const hr = r17.http_representation;
const gz = Buffer.from(hr.gzip_representation_b64, "base64");
assert.equal(gz.byteLength, hr.gzip_bytes);
const gzDigest = rfc9530(gz);
assert.equal(gzDigest, hr.gzip_repr_and_content_digest);
assert.notEqual(gzDigest, hr.origin_repr_and_content_digest);
const decoded = zlib.gunzipSync(gz);
assert.deepEqual(decoded, raw);
assert.equal(rfc9530(decoded), hr.decoded_artifact_digest);
const pub = crypto.createPublicKey({key:Buffer.from(r17.dsse_ed25519.public_key_spki_b64,"base64"),format:"der",type:"spki"});
const sig = Buffer.from(r17.dsse_ed25519.signature_b64,"base64");
const pt = r17.dsse_ed25519.payload_type;
const pae = dssePae(pt, decoded);
assert.equal(pae.length, r16.pae_length);
assert.equal(crypto.createHash("sha256").update(pae).digest("hex"), r16.pae_sha256);
const dsseValid = crypto.verify(null, pae, pub, sig);
const dssePayloadMut = crypto.verify(null, dssePae(pt, Buffer.from(decoded.toString("utf8").replace("s1","s2"))),pub,sig);
const dsseTypeMut = crypto.verify(null, dssePae("application/json",decoded),pub,sig);
assert.equal(dsseValid,true);
assert.equal(dssePayloadMut,false);
assert.equal(dsseTypeMut,false);
// RFC 9421 signature-base example on synthetic full representations, not live HTTP.
const originKeys = crypto.generateKeyPairSync("ed25519");
const proxyKeys = crypto.generateKeyPairSync("ed25519");
const originFields = ["@method","@authority","@path","content-type","content-digest","repr-digest"];
const params = (fields, created, keyid) => "(" + fields.map(f=>'"'+f+'"').join(" ") + ');alg="ed25519";created='+created+';keyid="'+keyid+'"';
const originParams = params(originFields,1766951000,"origin-lab");
const originMsg = {"@method":"POST","@authority":"lab.example","@path":"/mcp",
  "content-type":"application/json","content-digest":hr.origin_repr_and_content_digest,
  "repr-digest":hr.origin_repr_and_content_digest};
const originSig=crypto.sign(null,sigBase(originFields,originMsg,originParams),originKeys.privateKey);
const originVerify=crypto.verify(null,sigBase(originFields,originMsg,originParams),originKeys.publicKey,originSig);
const gzipWireMsg={...originMsg,"content-encoding":"gzip","content-digest":gzDigest,"repr-digest":gzDigest};
const originVerifyOnGzip=crypto.verify(null,sigBase(originFields,gzipWireMsg,originParams),originKeys.publicKey,originSig);
const proxyFields=["@method","@authority","@path","content-type","content-encoding","content-digest","repr-digest"];
const proxyParams=params(proxyFields,1766951001,"proxy-lab");
const proxySig=crypto.sign(null,sigBase(proxyFields,gzipWireMsg,proxyParams),proxyKeys.privateKey);
const proxyVerifyOnGzip=crypto.verify(null,sigBase(proxyFields,gzipWireMsg,proxyParams),proxyKeys.publicKey,proxySig);
assert.equal(originVerify,true);
assert.equal(originVerifyOnGzip,false);
assert.equal(proxyVerifyOnGzip,true);
assert.equal(r16.snapshot_task_key,null);
assert.equal(r17.snapshot_task_key.value,null);
console.log(JSON.stringify({verifier:"verify_corpus.mjs",gzip_bytes:gz.byteLength,gzip_digest:gzDigest,
  origin_verify_on_identity:originVerify,origin_verify_on_gzip_coded_repr:originVerifyOnGzip,
  proxy_verify_on_gzip_coded_repr:proxyVerifyOnGzip,dsse_valid_after_gunzip:dsseValid,
  dsse_payload_mutated:dssePayloadMut,dsse_type_mutated:dsseTypeMut,snapshot_task_key:null,status:"PASS"}));
