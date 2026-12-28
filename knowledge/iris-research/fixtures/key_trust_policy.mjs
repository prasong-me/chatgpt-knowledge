// Public lab policy, not an owner authorization or production trust root.
import { createHash } from "node:crypto";
const hash = b => createHash("sha256").update(b).digest("hex");
const time = t => typeof t === "string" && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/.test(t) &&
  Number.isFinite(Date.parse(t)) && new Date(t).toISOString() === t.replace("Z",".000Z") ? Date.parse(t) : NaN;
export function lookupKeyTrust(policyBytes, {keyid, role, scope, atIso, spkiB64, alg="ed25519"}) {
  if (!policyBytes) return {known:false,trusted:null,reason:"no_policy_supplied"};
  const policy_digest=hash(policyBytes);
  let policy;
  try { policy=JSON.parse(policyBytes.toString("utf8")); } catch { return {known:false,trusted:null,reason:"invalid_policy",policy_digest}; }
  const base={known:true,trusted:false,policy_version:policy?.policy_version??null,policy_digest};
  const deny = reason => ({...base,reason});
  if (policy?.classification!=="PUBLIC_LAB_ONLY" || !Array.isArray(policy.keys)) return deny("invalid_policy");
  if (![keyid,role,scope,spkiB64].every(x=>typeof x==="string"&&x.length)) return deny("incomplete_context");
  const at=time(atIso);
  if (!Number.isFinite(at)) return deny("invalid_timestamp");
  const found=policy.keys.filter(k=>k.keyid===keyid && k.role===role && k.scope===scope);
  if (found.length!==1) return deny(found.length>1?"ambiguous_policy_entry":"key_role_scope_not_found");
  const k=found[0];
  if (k.alg!==alg || k.public_key_spki_b64!==spkiB64) return deny("key_material_or_algorithm_mismatch");
  const from=time(k.valid_from), until=time(k.valid_until), revoked=k.revoked_at===null?Infinity:time(k.revoked_at);
  if (!Number.isFinite(from)||!Number.isFinite(until)||from>=until||Number.isNaN(revoked)) return deny("invalid_policy_interval");
  if (at>=revoked) return deny("revoked");
  if (at<from) return deny("not_yet_valid");
  if (at>=until) return deny("expired");
  return {...base,trusted:true,reason:"lab_policy_match",keyid,role,scope,atIso};
}
