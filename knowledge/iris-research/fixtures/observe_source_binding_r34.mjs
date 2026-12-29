// Separate Node process and independent implementation, not an independent
// organizational verifier or production authorization. No owner writes.
import {readFile,writeFile} from "node:fs/promises";
import {createHash} from "node:crypto";
const [, ,derivedPath,priorResultPath,ownerPath,indexPath,sourcePath,readbackPath,outPath]=process.argv;
const sha=b=>createHash("sha256").update(b).digest("hex");
const blob=b=>createHash("sha1").update(Buffer.from("blob "+b.length+"\0")).update(b).digest("hex");
const read=async(path,expected)=>{const b=await readFile(path);if(sha(b)!==expected)throw Error("INPUT_MISMATCH");return b;};
function canonical(v){
  if(v===null||typeof v!=="object")return JSON.stringify(v);
  if(Array.isArray(v))return "["+v.map(canonical).join(",")+"]";
  return "{"+Object.keys(v).sort().map(k=>JSON.stringify(k)+":"+canonical(v[k])).join(",")+"}";
}
// This finite fixture uses ordinary JSON integer/bool/string fields and ASCII
// object keys; this is not claimed as a universal cross-runtime canonicalizer.
const dec=b=>new TextDecoder("utf-8",{fatal:true}).decode(b);
const obj=b=>JSON.parse(dec(b));
const checks=[];
function check(name,condition,source,detail){
  if(!condition)throw Error(name);
  checks.push({class:"SOURCE_VERIFIED",source,detail,check:name,result:"MATCH"});
}
const derived=await read(derivedPath,"64c5910e8bf257cc81572fc1a3886fd0cb27611a322e2699cc8c7fb61a7625f8");
const r33=await read(priorResultPath,"a61a63bcd5f7402cf90a75ea924a26be43e5d55fcc4d2ec79788925c4ae882f2");
const owner=await read(ownerPath,"8eb41b4efb2d1365786481ad53c93816ddbe4c1a290eb0809559064f341883e0");
const index=await read(indexPath,"1e1e929baa9bdcc94826652ca362edd7545f069d1ae3dd9582a57b6964a499f7");
const selected=await read(sourcePath,"d3366dc633640e47c0167adc76758fe593cdd9e6374cfc98e6bd6bfe1489c0ea");
const obs=await read(readbackPath,"602219d091045bc008cf5016f67445fff542631a3c890ea029066b8b20b70a3f");
const d=obj(derived),r=obj(r33),o=obj(obs);
check("derived_binding",d.input_sha256===sha(r33)&&d.authority===null&&d.operation_executed===false,"R33 derived file and bounded result","derived reference matches exact prior result");
const rows=dec(owner).trimEnd().split("\n").map(JSON.parse);
let prev="0".repeat(64);
for(let i=0;i<rows.length;i++){
  const row=rows[i],core={sequence:row.sequence,created_at:row.created_at,previous_hash:row.previous_hash,checkpoint:row.checkpoint};
  if(row.sequence!==i+1||row.previous_hash!==prev||sha(canonical(core))!==row.entry_hash||row.checkpoint.scope_id!==d.receipt_reference.scope_id)throw Error("CK_CHAIN_MISMATCH");
  prev=row.entry_hash;
}
check("ck_chain",rows.length===3&&prev===d.receipt_reference.entry_hash,"exact local CK owner file","all three owner entries and hashes reconstructed independently");
const receipt=d.receipt_reference,target=rows[receipt.sequence-1],prior=rows[d.prior_receipt_reference.sequence-1],a=target.checkpoint.action_result;
check("receipt_binding",target.entry_hash===receipt.entry_hash&&target.checkpoint.work_id===receipt.work_id&&target.checkpoint.scope_id===receipt.scope_id&&prior.entry_hash===d.prior_receipt_reference.entry_hash&&prior.checkpoint.work_id===d.prior_receipt_reference.work_id&&canonical(receipt)===canonical(o.owner_readback.receipt)&&canonical(receipt)===canonical(r.new_receipt),"R33 owner and R34 owner-reference observation","work/scope/sequence/hash and prior reference match");
const actionHash=sha(canonical(a));
check("action_binding",a.status==="SUCCESS"&&a.tool_name==="resume_reconstruct"&&actionHash===d.recorded_action_sha256&&actionHash===o.owner_readback.action_sha256,"local CK owner action result","recorded action digest and tool identity match");
const indexB=blob(index),selectedB=blob(selected),data=a.data;
check("canonical_index",indexB===data.index_source.blob_sha&&data.index_excerpt===Array.from(dec(index)).slice(0,12000).join(""),"pinned Portable-Memory-Ledger index","original Git blob and exact excerpt match");
const s=data.sources[0];
check("selected_source",data.sources.length===1&&s.path===d.selected_source.path&&s.blob_sha===selectedB&&selectedB===d.selected_source.blob_sha&&s.content===Array.from(dec(selected)).slice(0,16000).join("")&&sha(Buffer.from(s.content))===o.selected_source_reference.returned_content_sha256,"pinned selected Portable-Memory-Ledger source","source identity, exact returned bytes and bounded reference match");
check("state_nonpromotion",target.checkpoint.status==="EXECUTED_UNVERIFIED"&&target.checkpoint.verification.status==="NOT_CONFIGURED"&&o.owner_authority===null&&o.owner_appended===false,"recorded CK workflow status","historical status and authority remain unchanged");
check("owner_unchanged",sha(await readFile(ownerPath))===sha(owner),"local owner file","no mutation or additional checkpoint");
const result={classification:"PUBLIC_LAB_ONLY",observation_status:"CONTENT_AND_RECEIPT_MATCHED_LOCALLY",owner_readback_sha256:sha(obs),derived_sha256:sha(derived),r33_result_sha256:sha(r33),owner_file_sha256:sha(owner),receipt_reference:receipt,action_sha256:actionHash,selected_source:{path:s.path,blob_sha:selectedB,sha256:sha(selected)},observed_checks:checks,implementation:"NODE_SEPARATE_PROCESS_NO_PYTHON_RUNTIME",owner_appended:false,production_authority:null,
verification_result_candidate:{status:"LOCAL_EVIDENCE_MATCH_NO_INDEPENDENT_AUTHORITY",verified:false,independent:false,checks,readback:{receipt_reference:receipt,action_sha256:actionHash},limitations:["Separate process and implementation, same research operator and lab scope; no independently authorized verification service or live environment. This does not revise prior CK records."]}};
await writeFile(outPath,JSON.stringify(result,null,2)+"\n",{flag:"wx"});
console.log(JSON.stringify({observation:result.observation_status,checks:checks.length,sha256:sha(await readFile(outPath)),verified:false,independent:false,owner_appended:false}));
