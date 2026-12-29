import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
import {webcrypto,createHash} from "node:crypto";
const root = new URL("./",import.meta.url);
const read = name => fs.readFileSync(new URL(name,root));
const html = read(process.argv[2] || "continuation-client-r36.html").toString();
const script = html.match(/<script type="module">([\s\S]*?)<\/script>/)[1];
const input = read("selected-source-continuation-r33.json");
const expected = read("iris-derived-continuation-r33.json");
const sha = b=>createHash("sha256").update(b).digest("hex");
const digest=sha(input);
const deferred=()=>{let resolve,reject;const promise=new Promise((r,j)=>{resolve=r;reject=j});return{promise,resolve,reject}};
const arrayBuffer=()=>input.buffer.slice(input.byteOffset,input.byteOffset+input.byteLength);
function setup({pauseDigest=false}={}){
 const nodes = Object.fromEntries(["file","digest","run","status","save"].map(id=>[id,{disabled:id==="save",textContent:"",files:[],value:""}]));
 let saved=null, reads=0, hashCalls=0, blobs=new Map();
 let wait=deferred(), started=deferred();
 const file=(opts={})=>({size:input.length,...opts,arrayBuffer:()=>{reads++;return opts.arrayBuffer?opts.arrayBuffer():Promise.resolve(arrayBuffer())}});
 nodes.file.files=[file()];nodes.digest.value=digest;
 const ctx=vm.createContext({Uint8Array,TextEncoder,TextDecoder,Blob,URL:{
  createObjectURL(b){blobs.set("blob:test",b);return "blob:test"},revokeObjectURL(u){blobs.delete(u)}
 },setTimeout:()=>0,crypto:{subtle:{async digest(...args){hashCalls++;if(pauseDigest&&hashCalls===1){started.resolve();await wait.promise}return webcrypto.subtle.digest(...args)}}},document:{
  getElementById:id=>nodes[id],createElement:()=>({click(){saved=blobs.get(this.href)}})
 }});
 vm.runInContext(script,ctx,{filename:"embedded-client.js"});
 return{nodes,file,get reads(){return reads},setDigest(v){nodes.digest.value=v;nodes.digest.oninput?.()},setFile(f){nodes.file.files=[f];nodes.file.onchange?.()},run:()=>nodes.run.onclick(),save:async()=>{saved=null;nodes.save.onclick();return saved?Buffer.from(await saved.arrayBuffer()):null},wait,started};
}
const results=[];
async function test(name,fn){try{await fn();results.push({name,pass:true})}catch(e){results.push({name,pass:false,error:e.message})}}
await test("unchanged transform and exact saved bytes",async()=>{const h=setup();await h.run();assert.equal(h.nodes.save.disabled,false);assert.deepEqual(await h.save(),expected);assert.match(h.nodes.status.textContent,new RegExp(sha(expected)))});
await test("digest change clears stale save",async()=>{const h=setup();await h.run();h.setDigest("0".repeat(64));assert.equal(h.nodes.save.disabled,true);assert.equal(await h.save(),null)});
await test("file change clears stale save",async()=>{const h=setup();await h.run();h.setFile(h.file());assert.equal(h.nodes.save.disabled,true);assert.equal(await h.save(),null)});
await test("wrong digest never exports",async()=>{const h=setup();h.setDigest("0".repeat(64));await h.run();assert.match(h.nodes.status.textContent,/INPUT_DIGEST_MISMATCH/);assert.equal(await h.save(),null)});
await test("stale file read cannot revive output",async()=>{const h=setup(),d=deferred();h.setFile(h.file({arrayBuffer:()=>d.promise}));let run=h.run();h.setFile(h.file());d.resolve(arrayBuffer());await run;assert.equal(await h.save(),null);assert.equal(h.nodes.save.disabled,true)});
await test("stale transform cannot overwrite new input",async()=>{const h=setup({pauseDigest:true});let run=h.run();await h.started.promise;h.setDigest("0".repeat(64));h.wait.resolve();await run;assert.equal(await h.save(),null);assert.equal(h.nodes.save.disabled,true)});
await test("newer run wins against delayed error",async()=>{const h=setup(),d=deferred();h.setFile(h.file({arrayBuffer:()=>d.promise}));let old=h.run();h.setFile(h.file());await h.run();d.reject(Error("OLD_READ_FAILURE"));await old;assert.deepEqual(await h.save(),expected);assert.match(h.nodes.status.textContent,new RegExp(sha(expected)))});
await test("oversize rejected before read",async()=>{const h=setup();h.setFile(h.file({size:2*1024*1024+1}));await h.run();assert.equal(h.reads,0);assert.match(h.nodes.status.textContent,/FILE_TOO_LARGE/);assert.equal(await h.save(),null)});
const result={classification:"PUBLIC_LAB_ONLY",execution:"Node VM actual embedded HTML script; DOM/File/URL stubs, actual WebCrypto and Blob",html_sha256:sha(Buffer.from(html)),input_sha256:digest,expected_output_sha256:sha(expected),output_bytes:expected.length,actual_browser_tested:false,results,pass:results.filter(r=>r.pass).length,total:results.length};
console.log(JSON.stringify(result,null,2));
if(result.pass!==result.total)process.exitCode=1;
