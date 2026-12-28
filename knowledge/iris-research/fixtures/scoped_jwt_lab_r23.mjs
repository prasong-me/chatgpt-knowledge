// Isolated credential-profile experiment. No real keys, no networking, no
// deployment. Compact JSON roundtrip is a fixture-specific wire profile,
// not a general JWT parser. Production should use a maintained JOSE library.
import {generateKeyPairSync,sign,verify} from "node:crypto";
import assert from "node:assert/strict";
const {publicKey,privateKey}=generateKeyPairSync("ed25519");
const profile={iss:"https://issuer.example.invalid",aud:"urn:iris:lab:scoped",
    typ:"iris-scoped+jwt",alg:"Ed25519"};
const now=1_800_000_000;
const policy=new Map([["lab-key",{key:publicKey,sub:"lab-compute",scope:"lab-a",
 role:"reader-ck",routes:["GET:ledger","GET:ck-checkpoints","POST:ck-checkpoints"],ckTools:["iris_state"]}]]);
const b64=v=>Buffer.from(v).toString("base64url");
const decode=s=>{
 if(!/^[A-Za-z0-9_-]+$/.test(s))throw Error("ENCODING");
 const b=Buffer.from(s,"base64url");
 if(b64(b)!==s)throw Error("ENCODING");return b;
};
const object=s=>{
 const text=new TextDecoder("utf-8",{fatal:true}).decode(decode(s));
 const obj=JSON.parse(text);
 // Deliberately require exact compact JSON as produced by this experiment.
 if(!obj||Array.isArray(obj)||typeof obj!=="object"||JSON.stringify(obj)!==text)throw Error("JSON_PROFILE");
 return obj;
};
const header={alg:profile.alg,typ:profile.typ,kid:"lab-key"};
const claims={iss:profile.iss,aud:profile.aud,sub:"lab-compute",scope_id:"lab-a",role:"reader-ck",
 jti:"lab-001",iat:now-10,nbf:now-10,exp:now+60,routes:["GET:ledger","POST:ck-checkpoints"],
 ck_tools:["iris_state"],work_id:"lab-run-1"};
function issue(c=claims,h=header,key=privateKey){
 let a=b64(JSON.stringify(h)),b=b64(JSON.stringify(c));
 return a+"."+b+"."+b64(sign(null,Buffer.from(a+"."+b),key));
}
function verifyJwt(token,t=now){
 try{
  if(typeof token!=="string"||token.length>16384)throw Error("TOKEN_SIZE");
  let p=token.split(".");if(p.length!==3)throw Error("MALFORMED");
  let h=object(p[0]),c=object(p[1]);
  if(h.alg!==profile.alg||h.typ!==profile.typ||Object.keys(h).sort().join(",")!=="alg,kid,typ")throw Error("HEADER_POLICY");
  let k=policy.get(h.kid);if(k?.key.asymmetricKeyType!=="ed25519")throw Error("KEY");
  let s=decode(p[2]);if(s.length!==64||!verify(null,Buffer.from(p[0]+"."+p[1]),k.key,s))throw Error("SIGNATURE");
  if(c.iss!==profile.iss||c.aud!==profile.aud||c.sub!==k.sub)throw Error("IDENTITY");
  if(![t,c.iat,c.nbf,c.exp].every(Number.isSafeInteger)||!(c.iat<=t&&c.nbf<=t&&t<c.exp&&c.exp-c.iat<=300))throw Error("TIME");
  if(typeof c.jti!=="string"||!c.jti||c.scope_id!==k.scope||c.role!==k.role)throw Error("PRINCIPAL_SCOPE_ROLE");
  return {verified:true,c,k};
 }catch(e){return {verified:false,reason:e.message}}
}
function authorize(v,req){
 if(!v.verified)return "VERIFY:"+v.reason;
 let {c,k}=v,r=req.method+":"+req.resource;
 if(!req.exactPath||req.scope!==c.scope_id||!Array.isArray(c.routes)||!c.routes.includes(r)||!k.routes.includes(r))return "ROUTE_DENIED";
 if(r==="POST:ck-checkpoints"){
  let ck=req.checkpoint,t=ck?.action_result?.tool_name;
  if(!Array.isArray(c.ck_tools)||!c.ck_tools.includes(t)||!k.ckTools.includes(t)||
     ck?.scope_id!==c.scope_id||ck?.work_id!==c.work_id||ck?.target!=="iris-tool:"+t)return "CK_BINDING_DENIED";
  return "CK_RECONCILE_PRIOR";
 }
 return "SCOPED_READ";
}
const get={method:"GET",resource:"ledger",scope:"lab-a",exactPath:true};
const ck={scope_id:"lab-a",work_id:"lab-run-1",action_result:{tool_name:"iris_state"},target:"iris-tool:iris_state"};
const post={...get,method:"POST",resource:"ck-checkpoints",checkpoint:ck};
const other=generateKeyPairSync("ed25519").privateKey;
const tests=[
 ["valid",issue(),get,"SCOPED_READ"],
 ["ck",issue(),post,"CK_RECONCILE_PRIOR"],
 ["ck_wrong_work",issue(),{...post,checkpoint:{...ck,work_id:"wrong"}},"CK_BINDING_DENIED"],
 ["wrong_scope",issue(),{...get,scope:"lab-b"},"ROUTE_DENIED"],
 ["wrong_route",issue({...claims,routes:["POST:ledger"]}),{...get,method:"POST"},"ROUTE_DENIED"],
 ["wrong_subject",issue({...claims,sub:"other"}),get,"VERIFY:IDENTITY"],
 ["wrong_role",issue({...claims,role:"admin"}),get,"VERIFY:PRINCIPAL_SCOPE_ROLE"],
 ["wrong_issuer",issue({...claims,iss:"other"}),get,"VERIFY:IDENTITY"],
 ["wrong_audience",issue({...claims,aud:"other"}),get,"VERIFY:IDENTITY"],
 ["expired",issue({...claims,exp:now}),get,"VERIFY:TIME"],
 ["future",issue({...claims,nbf:now+1}),get,"VERIFY:TIME"],
 ["wrong_key",issue(claims,header,other),get,"VERIFY:SIGNATURE"],
 ["wrong_alg",issue(claims,{...header,alg:"none"}),get,"VERIFY:HEADER_POLICY"],
 ["wrong_typ",issue(claims,{...header,typ:"JWT"}),get,"VERIFY:HEADER_POLICY"],
 ["extra_header",issue(claims,{...header,jku:"https://example.invalid"}),get,"VERIFY:HEADER_POLICY"],
 ["wrong_kid",issue(claims,{...header,kid:"unknown"}),get,"VERIFY:KEY"]
];
const result={};for(const [name,token,req,expected] of tests){result[name]=authorize(verifyJwt(token),req);assert.equal(result[name],expected)}
console.log(JSON.stringify({suite:"SCOPED_JWT_LAB_R23",status:"PASS",algorithm:profile.alg,
    replay_protection:"UNIMPLEMENTED; jti presence != single use",cases:result},null,2));
