// Test the actual original handler with candidate diff applied; all I/O stubs are local.
import fs from 'node:fs';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
import os from 'node:os';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
const [sourceFile,fixtureFile]=process.argv.slice(2);
const digest=b=>crypto.createHash('sha256').update(b).digest('hex');
const input=fs.readFileSync(fixtureFile);
assert.equal(digest(input),'3a3cd302c38ff3a21dfc354cc55fa008296287512922da990664627395d02c25');
const scope='github-actions-runtime';
const fixture=input.toString().trimEnd().split('\n').map((s,i)=>({...JSON.parse(s),id:i+1,scope_id:scope}));
let rows=fixture,dropLast=false,reads=0,handler;
const admin={
  rpc:async(name)=>{assert.equal(name,'iris_validate_runtime_token');return {data:true,error:null}},
  from(name){assert.equal(name,'iris_evidence_ledger');reads++;
    let filters=[],ascending=true,max=Infinity, count=false;
    const q={select(_,opts){count=opts?.count==='exact';return q},eq(k,v){filters.push(r=>r[k]===v);return q},
      gt(k,v){filters.push(r=>r[k]>v);return q},lte(k,v){filters.push(r=>r[k]<=v);return q},
      order(k,o){ascending=o.ascending;return q},
      limit(n){max=n;return q},
      then(resolve){let selected=rows.filter(r=>filters.every(f=>f(r))).sort((a,b)=>ascending?a.id-b.id:b.id-a.id);
        const n=selected.length;if(!count&&dropLast)selected=selected.slice(0,-1);
        resolve({data:selected.slice(0,max),count:count?n:null,error:null});}};
    return q;
  }
};
const claims={aud:'iris-runtime-gateway:github-actions:1492983992',repository:'prasong-me/iris-core-runtime',repository_id:'1492983992',repository_owner_id:'331343162',actor_id:'331343162',ref:'refs/heads/main',workflow_ref:'prasong-me/iris-core-runtime/.github/workflows/autonomous-worker.yml@refs/heads/main',runner_environment:'github-hosted',event_name:'workflow_dispatch',run_id:'123',sha:'a'.repeat(40)};
// Only remove external imports for this test; supply explicit external dependencies. No actual JWT verification.
globalThis.__irisLab={createClient:()=>admin,createRemoteJWKSet:()=>null,jwtVerify:async(token)=>{if(token!=='lab-oidc')throw Error('reject');return {payload:claims}}};
globalThis.Deno={env:{get:()=>''},serve:fn=>{handler=fn}};
const src=fs.readFileSync(sourceFile,'utf8').replace(/^import .*;\r?\n/gm,'');
const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'iris-r29-handler-'));
const p=path.join(tmp,'loaded.ts');
fs.writeFileSync(p,'const {createClient,createRemoteJWKSet,jwtVerify}=globalThis.__irisLab;\n'+src);
await import(pathToFileURL(p));
const cases=[];
let exactReadback=null;
async function request(label,query,header,expected,callback,selectedScope=scope,method='GET'){
 const prior=reads;
 const response=await handler(new Request('https://example.invalid/iris-runtime-gateway/ledger/'+selectedScope+query,{method,headers:header}));
 const value=await response.json();assert.equal(response.status,expected,label);
 callback(value,reads-prior);cases.push({label,status:response.status,owner_read_queries:reads-prior});
}
const oidc={'x-iris-actions-oidc':'lab-oidc'},legacy={'x-iris-runtime-token':'lab-only'};
await request('legacy_window','?limit=100',legacy,200,(v)=>{assert.equal(v.returned_count,100);assert.equal(v.complete,false);assert(!v.entries.some(r=>r.payload.evidence_id==='x'))});
await request('legacy_exact_denied','?evidence_id=x',legacy,403,(_,n)=>assert.equal(n,0));
await request('no_identity','?evidence_id=x',{},401,(_,n)=>assert.equal(n,0));
await request('foreign_scope','?evidence_id=x',oidc,403,(_,n)=>assert.equal(n,0),'default');
await request('duplicate_param','?evidence_id=x&evidence_id=y',oidc,400,(_,n)=>assert.equal(n,0));
await request('blank_param','?evidence_id=',oidc,400,(_,n)=>assert.equal(n,0));
await request('exact_old','?evidence_id=x',oidc,200,(v)=>{assert.equal(v.lookup.entry.entry_hash,'40cf40c97f3178c9bf7fc34e4f5026f275ae8a7c5c5421a62e6d24ab0fd930a1');assert.equal(v.verification.entries,101);assert.equal(v.lookup.derived_delivery,null);exactReadback=v});
await request('missing','?evidence_id=missing',oidc,200,(v)=>assert.equal(v.lookup.status,'NOT_FOUND_IN_VERIFIED_SNAPSHOT'));
dropLast=true;
await request('incomplete_chain','?evidence_id=x',oidc,500,(v)=>assert.match(v.error,/LEDGER_OWNER_COVERAGE_INCOMPLETE/));
dropLast=false;
await request('actions_post_still_denied','',oidc,403,(_,n)=>assert.equal(n,0),scope,'POST');
console.log(JSON.stringify({schema:'iris.research.gateway-patch-run/v1',classification:'PUBLIC_LAB_ONLY',actual_handler_source_sha256:digest(fs.readFileSync(sourceFile)),fixture_sha256:digest(input),fixture_scope_mapping:'synthetic github-actions-runtime',external_auth:'STUBBED_JWT_VERIFY_ONLY',external_db:'STUBBED_POSTGREST',cases,exact_readback:exactReadback,published_to_production:false},null,2));
