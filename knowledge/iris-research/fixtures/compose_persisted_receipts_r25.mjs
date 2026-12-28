// Research-only composition. Pins are independently copied from persisted R16-R24
// GitBook artifacts; not a new owner trust policy. No upstream compute invocation.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
export const PINS={
  "golden-corpus-r16.json":"a9691907cb0b5fc58507c2ab990b5fccc7a341deb593d8e12c41cc9b0a8fddeb",
  "golden-corpus-r17.json":"cd5a00f47626669197c092513f345a6695c697f924f1a17c0b3f21bc7144b03b",
  "transport-receipt-r19.json":"75bb2da2dfb2779417cc9f2b4f2431c1bce5187daf9083aea23d81609408df46",
  "policy-reeval-r20.json":"841c9a82a389d13e0a9a6cdd1634a5b6834037d2e004d17d95b71c30ca1482af",
  "ledger-append-r21.json":"9d19478b1e1f1239c199a066174c09d6196f03ba8a06b7853dac48f032aa795a",
  "paged-frontier-r24.json":"5fa64bceac79de3b52cb729ded89375100c7380665af22303bbceab204707415",
  "effect-reservation-r24.json":"a5cfb1459e5a1eefa1ab1905e087d9aaa226c5b675207acfb2c4983a7ad36721",
  "IrisGzipReceipt.swift":"6a2ec4153503207ebe1c9c6ecca42d5ed1707cd76dbef8bc0525796f4494c41d",
  "iris_gzip_strict.c":"7db4626d02b7d215c8e091589fa4ec6b55105d193171e18211eabc854902dd8a",
  "iris_gzip_strict.h":"dfb6035c48d70293bd42da0b7fcf39df4632ab52714db1b695f36ae9721c874b"
};
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
export function loadPinned(dir,read=n=>fs.readFileSync(path.join(dir,n))){
  const files={};
  for(const [n,pin] of Object.entries(PINS)){
    const b=read(n);
    if(sha(b)!==pin)throw new Error('PIN_MISMATCH:'+n);
    files[n]=n.endsWith('.json')?JSON.parse(b):null;
  }
  return files;
}
export function compose(f){
  const r16=f["golden-corpus-r16.json"],r17=f["golden-corpus-r17.json"];
  const tr=f["transport-receipt-r19.json"],pol=f["policy-reeval-r20.json"];
  const ld=f["ledger-append-r21.json"],front=f["paged-frontier-r24.json"],eff=f["effect-reservation-r24.json"];
  assert.equal(tr.schema,"iris.research.transport-receipt/v1");
  assert.equal(tr.owner_authority,null);
  assert.equal(tr.snapshot_task_key,null);
  assert.equal(tr.signature_valid,true);
  assert.equal(tr.representation.source_wire_digest,r17.http_representation.gzip_repr_and_content_digest);
  assert.equal(tr.derived_artifact.pae_sha256,r16.pae_sha256);
  assert.equal(tr.derived_artifact.artifact_digest,r17.http_representation.decoded_artifact_digest);
  for(const obs of pol.observations){
    assert.equal(obs.was_derived_from.prior_receipt_sha256,PINS["transport-receipt-r19.json"]);
    assert.equal(obs.reused_artifact.artifact_sha256,tr.derived_artifact.artifact_sha256);
    assert.equal(obs.reused_artifact.pae_sha256,tr.derived_artifact.pae_sha256);
    assert.equal(obs.reused_artifact.redecoded_wire,false);
    assert.equal(obs.reused_artifact.signature_reverified,false);
    assert.equal(obs.owner_authority,null);
  }
  const observations=pol.observations.map(o=>({id:o.observation_id,scope:o.key_eval.scope,policy:o.policy_pin,outcome:o.outcome}));
  const {local_append:append,local_retry:retry,old_id_outside_window:old}=ld.cases;
  assert.equal(append.entry_hash,retry.entry_hash);
  assert.equal(append.scope_id,retry.scope_id);
  assert.equal(retry.outcome,"IDEMPOTENT_REUSED");
  assert.equal(front.cases.final_equals_full_manifest,true);
  assert.equal(eff.cases.expired_in_doubt,"OWNER_RECONCILE");
  // Distinct channels: lab observational outputs do not confer owner authority or relate different scopes.
  const next=[
    {stream:"transport_policy_lab",scope:"s1",input:PINS["policy-reeval-r20.json"],
      outcome:observations.at(-1).outcome,next:"RETAIN_OBSERVATIONS_CONSUME_WITH_POLICY_ID"},
    {stream:"append_fixture",scope:retry.scope_id,input:PINS["ledger-append-r21.json"],
      outcome:retry.outcome,next:"REUSE_PRIOR_RECEIPT",entry_hash:retry.entry_hash},
    {stream:"append_fixture_old_id",scope:old.scope_id,input:PINS["ledger-append-r21.json"],
      outcome:old.outcome,next:"LOOKUP_EXISTING_OWNER_ENTRY",effect_authorized:false},
    {stream:"frontier_lab",scope:"lab",input:PINS["paged-frontier-r24.json"],
      outcome:"COMPLETE_FIXTURE",next:"REUSE_DERIVED_MANIFEST",manifest_pin:front.final_lab_manifest_pin},
    {stream:"reservation_lab",scope:"lab",input:PINS["effect-reservation-r24.json"],
      outcome:eff.cases.expired_in_doubt,next:"OWNER_RECONCILE",effect_authorized:false},
    {stream:"apple_parity",scope:null,input:PINS["golden-corpus-r17.json"],
      outcome:"UNEXECUTED",next:"APPLE_PARITY_HANDOFF"}
  ];
  const apple={
    status:"UNEXECUTED",inputs:Object.fromEntries(["IrisGzipReceipt.swift","iris_gzip_strict.c","iris_gzip_strict.h","golden-corpus-r17.json"].map(n=>[n,PINS[n]])),
    command:"cc -std=c11 -O2 -c iris_gzip_strict.c -o iris_gzip_strict.o && xcrun swiftc -D IRIS_CLI -import-objc-header iris_gzip_strict.h IrisGzipReceipt.swift iris_gzip_strict.o -lz -o IrisGzipReceipt && ./IrisGzipReceipt golden-corpus-r17.json",
    expected:{schema:"iris.transport-receipt/v1",source_wire_bytes:tr.representation.wire_bytes,source_wire_digest:tr.representation.source_wire_digest,decoded_bytes:tr.derived_artifact.bytes,decoded_artifact_sha256:tr.derived_artifact.artifact_sha256,derived_pae_sha256:tr.derived_artifact.pae_sha256,dsse_signature_valid:true,owner_authority:null,http_signature_valid:null}
  };
  return {schema:"iris.research.composed-handoff/v1",classification:"PUBLIC_LAB_ONLY",source_pins:PINS,
    recomputed_upstream_crypto_or_gzip:false,owner_authority:null,snapshot_task_key:null,
    observations,independent_next:next,apple_parity_handoff:apple};
}
const dir=process.argv[2]??path.dirname(new URL(import.meta.url).pathname);
const actual=loadPinned(dir),out=compose(actual);
// One-byte drift in previously persisted source must not silently become a new input.
assert.throws(()=>loadPinned(dir,n=>n==="transport-receipt-r19.json"?Buffer.concat([fs.readFileSync(path.join(dir,n)),Buffer.from(" ")]):fs.readFileSync(path.join(dir,n))),/PIN_MISMATCH/);
assert.deepEqual(compose(actual),out);
assert.equal(out.independent_next[1].next,"REUSE_PRIOR_RECEIPT");
assert.equal(out.independent_next[2].effect_authorized,false);
assert.equal(out.independent_next[4].effect_authorized,false);
console.log(JSON.stringify(out,null,2));
