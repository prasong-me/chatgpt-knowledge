// Pure candidate for use after existing gateway authenticateActions and verifyLedger.
// No HTTP server, tokens, database or new route installed.
import fs from 'node:fs';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const pin='3a3cd302c38ff3a21dfc354cc55fa008296287512922da990664627395d02c25';
function project(identity,scope,evidenceId,verifiedRead){
  if (!identity || identity.kind!=='verified_scope_identity'||!identity.scopes.includes(scope)) return {status:'SCOPE_NOT_AUTHORIZED'};
  const v=verifiedRead(scope);
  if (!v.valid || v.scope!==scope || v.entries!==v.rows.length || v.complete!==true) throw new Error('INCOMPLETE_INPUT');
  const records=v.rows.filter(r=>r.payload?.evidence_id===evidenceId);
  if(records.length>1) throw new Error('DUPLICATE');
  return {status:records.length?'FOUND_IN_VERIFIED_SCOPE':'NOT_FOUND_IN_VERIFIED_SNAPSHOT',
    scope,evidence_id:evidenceId,entry:records[0]??null,verified_head:v.head,verified_count:v.entries,
    derived_delivery:null};
}
const raw=fs.readFileSync(process.argv[2]); assert.equal(hash(raw),pin);
const rows=raw.toString().trimEnd().split('\n').map(JSON.parse);
let reads=0;
const read=scope=>{reads++;assert.equal(scope,'fixture');return {valid:true,scope,rows,complete:true,entries:rows.length,head:rows.at(-1).entry_hash}};
const identity={kind:'verified_scope_identity',scopes:['fixture']};
const denied=project(null,'fixture','x',read);
assert.equal(denied.status,'SCOPE_NOT_AUTHORIZED');
assert.equal(project(identity,'other','x',read).status,'SCOPE_NOT_AUTHORIZED');assert.equal(reads,0);
const exact=project(identity,'fixture','x',read);
assert.equal(exact.entry.entry_hash,'40cf40c97f3178c9bf7fc34e4f5026f275ae8a7c5c5421a62e6d24ab0fd930a1');
assert.equal(rows.slice(-100).find(r=>r.payload.evidence_id==='x'),undefined);
const absent=project(identity,'fixture','not-present',read);assert.equal(absent.status,'NOT_FOUND_IN_VERIFIED_SNAPSHOT');
assert.throws(()=>project(identity,'fixture','x',scope=>({...read(scope),rows:rows.slice(-100),complete:false})),/INCOMPLETE/);
console.log(JSON.stringify({classification:'PUBLIC_LAB_ONLY',verified_reader:'PINNED_R26_PREVERIFIED_FIXTURE',auth:'SYNTHETIC_POST_AUTH_IDENTITY_ONLY',exact,absent,denied,no_live_rpc:true,owner_sha256:hash(raw)},null,2));
