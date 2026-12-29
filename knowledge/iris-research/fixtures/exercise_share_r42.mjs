import fs from "node:fs";
import vm from "node:vm";
import {webcrypto,createHash} from "node:crypto";
import assert from "node:assert/strict";
const root=new URL("./",import.meta.url);
const html=fs.readFileSync(new URL("share-exact-r42.html",root),"utf8");
const script=html.match(/<script type="module">([\s\S]*?)<\/script>/)[1];
const a=fs.readFileSync(new URL("iris-derived-continuation-r33.json",root)),b=fs.readFileSync(new URL("independent-verifier-request-r39.json",root));
const sha=x=>createHash("sha256").update(x).digest("hex");
function setup({supported=true,cancel=false}={}){
 let calls=[],saved=[],urls=new Map(),n=0;
 const nodes=Object.fromEntries(["file","digest","prepare","share","save","status"].map(x=>[x,{files:[],value:"",disabled:["share","save"].includes(x),textContent:""}]));
 const nav={canShare:({files})=>supported&&files.length===1,share:async ({files})=>{calls.push(files[0]);if(cancel)throw Object.assign(Error("cancelled"),{name:"AbortError"});}};
 const ctx=vm.createContext({document:{getElementById:id=>nodes[id],createElement:()=>({click(){saved.push(urls.get(this.href));}})},navigator:nav,File,crypto:webcrypto,Uint8Array,Array,URL:{createObjectURL:f=>{const k="blob:"+ ++n;urls.set(k,f);return k},revokeObjectURL:k=>urls.delete(k)},setTimeout:()=>0});
 vm.runInContext(script,ctx);
 async function prepare(bytes,name,digest=sha(bytes)){
   nodes.file.files=[new File([bytes],name,{type:"application/json"})];nodes.file.onchange();
   nodes.digest.value=digest;nodes.digest.oninput();
   await nodes.prepare.onclick();
 }
 return{nodes,calls,saved,prepare,share:()=>nodes.share.onclick(),save:()=>nodes.save.onclick()};
}
const tests=[];
async function test(name,fn){try{await fn();tests.push({name,pass:true})}catch(e){tests.push({name,pass:false,error:e.message})}}
await test("R33 exact bytes in share target after user action",async()=>{const h=setup();await h.prepare(a,"iris-derived-continuation-r33.json");assert.equal(h.calls.length,0);assert.equal(h.saved.length,0);await h.share();assert.equal(h.calls.length,1);assert.deepEqual(Buffer.from(await h.calls[0].arrayBuffer()),a);assert.match(h.nodes.status.textContent,/ยังไม่ยืนยัน/);});
await test("R39 exact bytes in share target after user action",async()=>{const h=setup();await h.prepare(b,"independent-verifier-request-r39.json");assert.equal(h.calls.length,0);await h.share();assert.deepEqual(Buffer.from(await h.calls[0].arrayBuffer()),b);});
await test("unsupported Share does not auto-save; explicit save exact bytes",async()=>{const h=setup({supported:false});await h.prepare(b,"request.json");assert.equal(h.nodes.share.disabled,true);assert.equal(h.saved.length,0);h.save();assert.equal(h.saved.length,1);assert.deepEqual(Buffer.from(await h.saved[0].arrayBuffer()),b);});
await test("user cancellation never triggers save or retry",async()=>{const h=setup({cancel:true});await h.prepare(a,"result.json");await h.share();assert.equal(h.calls.length,1);assert.equal(h.saved.length,0);assert.match(h.nodes.status.textContent,/ยกเลิก/);});
await test("wrong digest cannot share or save",async()=>{const h=setup();await h.prepare(a,"result.json","0".repeat(64));assert.equal(h.nodes.share.disabled,true);assert.equal(h.nodes.save.disabled,true);await h.share();h.save();assert.equal(h.calls.length,0);assert.equal(h.saved.length,0);});
await test("input change invalidates prepared file",async()=>{const h=setup();await h.prepare(a,"result.json");h.nodes.digest.value=sha(b);h.nodes.digest.oninput();await h.share();h.save();assert.equal(h.calls.length,0);assert.equal(h.saved.length,0);});
console.log(JSON.stringify({classification:"PUBLIC_LAB_ONLY",execution:"actual standalone page script in Node VM using real File and WebCrypto; simulated DOM and share/download destination",page_sha256:sha(Buffer.from(html)),exact_r33_sha256:sha(a),exact_r39_sha256:sha(b),browser_device_tested:false,external_transfer_performed:false,results:tests,pass:tests.filter(x=>x.pass).length,total:tests.length},null,2));
if(tests.some(x=>!x.pass))process.exitCode=1;
