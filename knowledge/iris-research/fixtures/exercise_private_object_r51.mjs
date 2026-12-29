import assert from "node:assert/strict";
import {retainPrivateOutput,recoverPrivateOutput} from "./private_object_retention_r51.mjs";
// Synthetic client spy matching SDK method/return shapes; NOT a real Storage service.
const scope="lab", run="openai-run-"+"a".repeat(32), bucket="example-private", max=512;
const objects=new Map(), calls=[];
let publicBucket=false, unavailable=false, lose=false, rejectRead=false;
const storage={
 async getBucket(id) { calls.push("bucket"); return unavailable?{error:{}}:{data:{id,public:publicBucket}}; },
 from(id) { assert.equal(id,bucket); return {
  async upload(path,b,options) { calls.push("upload"); assert.equal(options.upsert,false);
   if(objects.has(path)) return {error:{statusCode:"409"}};
   objects.set(path,new Blob([b])); if(lose) throw Error("simulated lost reply");
   return {data:{path}}; },
  async download(path) { calls.push("download"); return rejectRead||!objects.has(path)?{error:{}}:{data:objects.get(path)}; }
 }; }
};
const text="\uFEFFไทย😀\n";
const cases=[];
const check=async(name,f)=>{await f();cases.push(name)};
let receipt;
await check("create, readback, exact UTF8 metadata",async()=>{
 const r=await retainPrivateOutput(storage,bucket,scope,run,text,max);
 assert.equal(r.status,"RETAINED");assert.equal(r.metadata.output_chars,Array.from(text).length);
 assert.equal(r.uploadAcknowledged,true);receipt={scope_id:scope,event_type:"openai_agent_run_completed",
 payload:{...r.metadata,evidence_id:run,status:"model_completed"}};
});
await check("existing same bytes after duplicate create",async()=>{
 const r=await retainPrivateOutput(storage,bucket,scope,run,text,max);
 assert.equal(r.status,"RETAINED");assert.equal(r.uploadAcknowledged,false);
});
await check("same run different bytes cannot replace prior bytes",async()=>{
 const r=await retainPrivateOutput(storage,bucket,scope,run,"different",max);assert.equal(r.status,"CONFLICT");
 assert.equal((await recoverPrivateOutput(storage,bucket,scope,receipt,max)).text,text);
});
await check("lost upload acknowledgment reconciles without second upload",async()=>{
 lose=true;const before=calls.filter(c=>c==="upload").length;
 const r=await retainPrivateOutput(storage,bucket,scope,"openai-run-"+"b".repeat(32),text,max);
 assert.equal(r.status,"RETAINED");assert.equal(r.uploadAcknowledged,false);
 assert.equal(calls.filter(c=>c==="upload").length,before+1);lose=false;
});
await check("unavailable readback yields unresolved not completed",async()=>{
 rejectRead=true;const r=await retainPrivateOutput(storage,bucket,scope,run,text,max);
 assert.equal(r.status,"UNRESOLVED");assert(!("metadata" in r));rejectRead=false;
});
await check("wrong scope, absent completion and public/unbound bucket rejected before upload",async()=>{
 await assert.rejects(recoverPrivateOutput(storage,bucket,"other",receipt,max));
 await assert.rejects(recoverPrivateOutput(storage,bucket,scope,null,max));
 publicBucket=true;const count=calls.filter(c=>c==="upload").length;
 await assert.rejects(retainPrivateOutput(storage,bucket,scope,run,text,max));publicBucket=false;unavailable=true;
 await assert.rejects(retainPrivateOutput(storage,bucket,scope,run,text,max));unavailable=false;
 assert.equal(calls.filter(c=>c==="upload").length,count);
});
await check("corrupted bytes not returned",async()=>{
 const path=receipt.payload.output_artifact.name;objects.set(path,new Blob(["altered"]));
 const r=await recoverPrivateOutput(storage,bucket,scope,receipt,max);assert.equal(r.status,"CONFLICT");assert(!("text" in r));
});
console.log(JSON.stringify({classification:"SYNTHETIC_SDK_CONTRACT_ONLY",passed:cases.length,cases,
 real_storage:false,production_modified:false,completion_appended:false,model_invoked:false},null,2));
