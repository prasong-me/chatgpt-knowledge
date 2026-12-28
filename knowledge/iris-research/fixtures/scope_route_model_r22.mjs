// Research-only decision model. Never authenticates tokens. Inputs named
// verifiedActionsIdentity/verifiedLegacy are outputs of existing server-side
// authentication; never accept them from clients. No network or credentials.
import assert from "node:assert/strict";
const scopeName="github-actions-runtime";
const tools=new Set(["iris_state","resume_reconstruct"]);
function model({method,resource,scope,exactPath=true,hasOidc=false,hasToken=false,
                verifiedActionsIdentity=null,verifiedLegacy=false,checkpoint=null}){
  if(!["GET","POST"].includes(method)) return "METHOD_NOT_ALLOWED";
  if(hasOidc&&hasToken)return "AMBIGUOUS_AUTH";
  if(!hasOidc&&!hasToken)return "AUTH_REQUIRED";
  if(hasOidc&&!verifiedActionsIdentity)return "ACTIONS_AUTH_FAILED";
  if(hasToken&&!verifiedLegacy)return "RUNTIME_AUTH_FAILED";
  if(!/^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$/.test(scope??"")||scope.includes(".."))return "INVALID_SCOPE";
  if(hasOidc){
    if(scope!==scopeName||!exactPath||!((resource==="ledger"&&method==="GET")||
       (resource==="ck-checkpoints"&&["GET","POST"].includes(method))))return "ACTIONS_ROUTE_DENIED";
    if(resource==="ck-checkpoints"&&method==="POST"){
      const tool=checkpoint?.action_result?.tool_name;
      if(checkpoint?.scope_id!==scopeName||checkpoint?.work_id!=="gha-"+verifiedActionsIdentity.run_id||
          !tools.has(tool)||checkpoint?.target!=="iris-tool:"+tool)return "CK_BINDING_DENIED";
      return "CK_BOUND_ROUTE_RECONCILE_PRIOR"; // not append authorization on its own
    }
    return "ACTIONS_SCOPED_READ";
  }
  return "LEGACY_AUTHENTICATED_SCOPE_UNBOUND_CONTINUE_EXISTING_HANDLER";
}
const base={method:"GET",resource:"ledger",scope:scopeName,hasOidc:true,verifiedActionsIdentity:{run_id:"123"}};
const ck={scope_id:scopeName,work_id:"gha-123",action_result:{tool_name:"iris_state"},target:"iris-tool:iris_state"};
const cases=[
 ["read",base,"ACTIONS_SCOPED_READ"],
 ["write_ledger",{...base,method:"POST"},"ACTIONS_ROUTE_DENIED"],
 ["wrong_scope",{...base,scope:"lab"},"ACTIONS_ROUTE_DENIED"],
 ["extra_path",{...base,exactPath:false},"ACTIONS_ROUTE_DENIED"],
 ["unverified",{...base,verifiedActionsIdentity:null},"ACTIONS_AUTH_FAILED"],
 ["ambiguous",{...base,hasToken:true},"AMBIGUOUS_AUTH"],
 ["ck_read",{...base,resource:"ck-checkpoints"},"ACTIONS_SCOPED_READ"],
 ["ck_write",{...base,resource:"ck-checkpoints",method:"POST",checkpoint:ck},"CK_BOUND_ROUTE_RECONCILE_PRIOR"],
 ["ck_wrong_run",{...base,resource:"ck-checkpoints",method:"POST",checkpoint:{...ck,work_id:"gha-999"}},"CK_BINDING_DENIED"],
 ["legacy",{...base,hasOidc:false,hasToken:true,verifiedActionsIdentity:null,verifiedLegacy:true,scope:"lab"},"LEGACY_AUTHENTICATED_SCOPE_UNBOUND_CONTINUE_EXISTING_HANDLER"],
 ["legacy_invalid",{...base,hasOidc:false,hasToken:true,verifiedLegacy:false},"RUNTIME_AUTH_FAILED"]
];
const result={};for(const [name,args,expected] of cases){result[name]=model(args);assert.equal(result[name],expected)}
console.log(JSON.stringify({suite:"R22_POST_AUTH_ROUTE_MODEL",status:"PASS",cases:result},null,2));
