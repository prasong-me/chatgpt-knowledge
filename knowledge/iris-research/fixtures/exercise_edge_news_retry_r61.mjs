/* Actual existing Edge collector and claim-result selection functions.
Strip TS syntax, replace only runtime bootstrap/admin with synthetic RPC and
transport, not the real collector/selection. No Deno, live cron or DB. */
import assert from "node:assert/strict";
import {stripTypeScriptTypes} from "node:module";
import {readFileSync} from "node:fs";
import {webcrypto} from "node:crypto";
import vm from "node:vm";
const path=process.argv[2]+"/supabase/functions/iris-autonomous-worker/index.ts";
const whole=readFileSync(path,"utf8");
assert.match(whole,/result = await collectJobNews\(job\)/);
const prefix=whole.slice(whole.indexOf("const FEEDS ="),whole.indexOf("Deno.serve("));
const calls=[], failed=new Set(), retained=new Map();
const admin={rpc:async(name,args)=>{
 assert.equal(name,"iris_append_evidence");
 assert.equal(args.p_event_type,"news_item_collected");
 const key=JSON.stringify([args.p_scope_id,args.p_payload.evidence_id]);
 if(retained.has(key))return {data:{duplicate:true},error:null};
 retained.set(key,JSON.parse(JSON.stringify(args.p_payload)));
 return {data:{duplicate:false},error:null};
}};
let feedNames,byUrl;
const context=vm.createContext({crypto:webcrypto,TextEncoder,AbortSignal,admin,
 fetch:async(url)=>{assert(byUrl.has(url),"unexpected network URL");
 const name=byUrl.get(url);calls.push(name);
 if(failed.has(name))throw new Error("synthetic feed unavailable");
 return {ok:true,text:async()=>"<rss><channel><item><title>synthetic source "+feedNames.indexOf(name)+"</title><link>https://synthetic.invalid/item/"+feedNames.indexOf(name)+"</link></item></channel></rss>"};
 }});
vm.runInContext(stripTypeScriptTypes(prefix,{mode:"strip"}),context);
const pairs=JSON.parse(vm.runInContext("JSON.stringify(FEEDS)",context));
feedNames=pairs.map(([n])=>n);byUrl=new Map(pairs.map(([n,u])=>[u,n]));
const job={id:1,job_key:"sample-cycle",scope_id:"lab",job_type:"news_collect",payload:{max_items_per_feed:10},attempts:1,status:"running",result:{}};
async function run(job, failures){
 calls.length=0;failed.clear();for(const f of failures)failed.add(f);
 context.claim=JSON.parse(JSON.stringify(job));
 const result=JSON.parse(JSON.stringify(await vm.runInContext("collectJobNews(claim)",context)));
 return [result,[...calls]];
}
const [first,r1]=await run(job,feedNames.slice(1,3));
assert.deepEqual(r1,feedNames);assert.equal(first.new_items,3);assert.equal(first.status,"recovery_pending");
const secondJob={...job,status:"recovering",attempts:2,result:first};
const [second,r2]=await run(secondJob,[feedNames[2]]);
assert.deepEqual(r2,feedNames.slice(1,3));assert.equal(second.new_items,4);assert.equal(second.attempt_new_items,1);
assert.equal(second.reused_prior_attempt,1);
const [third,r3]=await run({...job,status:"recovering",attempts:3,result:second},[]);
assert.deepEqual(r3,[feedNames[2]]);
assert.equal(third.new_items,5);assert.equal(third.attempt_new_items,1);assert.equal(third.status,"collected");
assert.equal(retained.size,5);assert.equal(third.reused_prior_attempt,2);assert.equal(first.new_items,3);assert.equal(second.new_items,4);
assert(Object.values(third.feeds).every(n=>n===1));
const mismarked=structuredClone(first);mismarked.news_attempt.catalog[feedNames[0]]="https://synthetic.invalid/different";
const invalidFailed=structuredClone(first);invalidFailed.recovery.failed_sources=["outside-allowlist"];
function prior(j,max=10){context.claim=j;context.maximum=max;return vm.runInContext("priorNewsResult(claim, maximum)",context)}
assert.equal(prior({...secondJob,job_key:"different"}),null);
assert.equal(prior({...secondJob,attempts:3}),null);
assert.equal(prior({...secondJob,result:mismarked}),null);
assert.equal(prior({...secondJob,result:invalidFailed}),null);
assert.equal(prior(secondJob,11),null);
const [fresh,r4]=await run({...job,id:2,job_key:"new-cycle"},[]);
assert.deepEqual(r4,feedNames);assert.equal(fresh.new_items,0);assert.equal(fresh.reused_prior_attempt,null);
const [fallback,r5]=await run({...secondJob,result:mismarked},[]);
assert.deepEqual(r5,feedNames);assert.equal(fallback.reused_prior_attempt,null);
console.log(JSON.stringify({classification:"ACTUAL_EDGE_COLLECTOR_SYNTHETIC_TRANSPORT_RPC_AND_CLAIMS",
 request_counts:[r1.length,r2.length,r3.length],cumulative_items:[first.new_items,second.new_items,third.new_items],
 new_items_by_attempt:[first.attempt_new_items,second.attempt_new_items,third.attempt_new_items],
 job_statuses:[first.status,second.status,third.status],retained_evidence:retained.size,
 independent_next_cycle_requests:r4.length,unassociated_fallback_requests:r5.length,bad_associations_rejected:5,
 live_deno_runtime:false,remote_db:false,external_feed_requests:false,production:false},null,2));
