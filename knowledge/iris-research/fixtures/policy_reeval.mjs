// Public research only. Prior evidence must be externally pinned; no owner authority.
import crypto from "node:crypto";
import {lookupKeyTrust} from "./key_trust_policy.mjs";
const sha=b=>crypto.createHash("sha256").update(b).digest("hex");
const isHex=s=>typeof s==="string"&&/^[a-f0-9]{64}$/.test(s);
export function reevaluatePolicy({priorReceiptBytes,priorBindingBytes,expectedBindingSha,newPolicyBytes,attemptId,atIso}) {
  if(!isHex(expectedBindingSha)||sha(priorBindingBytes)!==expectedBindingSha) throw Error("UNPINNED_BINDING");
  const binding=JSON.parse(priorBindingBytes), prior=JSON.parse(priorReceiptBytes);
  if(binding.classification!=="PUBLIC_LAB_ONLY"||prior.classification!=="PUBLIC_LAB_ONLY"||
     prior.signature_valid!==true||prior.owner_authority!==null||binding.prior_receipt_sha256!==sha(priorReceiptBytes)||
     binding.artifact_sha256!==prior.derived_artifact?.artifact_sha256||binding.pae_sha256!==prior.derived_artifact?.pae_sha256)
    throw Error("PRIOR_BINDING_MISMATCH");
  if(typeof attemptId!=="string"||!attemptId.length)throw Error("ATTEMPT_ID_REQUIRED");
  const context={keyid:binding.keyid,role:binding.role,scope:binding.scope,spkiB64:binding.public_key_spki_b64,atIso};
  const auth=lookupKeyTrust(newPolicyBytes,context);
  const body={schema:"iris.research.policy-reevaluation/v1",classification:"PUBLIC_LAB_ONLY",
    attempt_id:attemptId,evaluated_at:atIso,
    was_derived_from:{prior_receipt_sha256:sha(priorReceiptBytes),binding_sha256:expectedBindingSha},
    reused_artifact:{artifact_sha256:binding.artifact_sha256,pae_sha256:binding.pae_sha256,
      source_wire_digest:prior.representation.source_wire_digest,redecoded_wire:false,signature_reverified:false},
    policy_pin:{sha256:sha(newPolicyBytes),policy_version:auth.policy_version??null},
    key_eval:{keyid:binding.keyid,role:binding.role,scope:binding.scope,...auth},prior_signature_valid:true,
    owner_authority:null,http_signature_valid:null,snapshot_task_key:null,
    outcome:auth.trusted===true?"LAB_POLICY_MATCH":"SIGNATURE_VALID_POLICY_REJECTED"};
  // Fixed-field JSON for this fixture only. Full hash, not a production evidence ID/canonical contract.
  return {...body,observation_id:"lab-reeval:"+sha(Buffer.from(JSON.stringify(body)))};
}
