// Full-body synthetic profile ONLY. DSSE proof is not an HTTP message signature.
import crypto from "node:crypto";
import zlib from "node:zlib";
import {lookupKeyTrust} from "./key_trust_policy.mjs";
const prefix=Buffer.from("302a300506032b6570032100","hex");
const hash=b=>crypto.createHash("sha256").update(b);
const hex=b=>hash(b).digest("hex");
const digest=b=>"sha-256=:"+hash(b).digest("base64")+":";
const strictB64=s=>{if(typeof s!=="string"||!s.length)throw Error("invalid_base64");const b=Buffer.from(s,"base64");if(b.toString("base64")!==s)throw Error("invalid_base64");return b;};
const pae=(type,body)=>{const t=Buffer.from(type,"utf8");return Buffer.concat([Buffer.from("DSSEv1 "+t.length+" "),t,Buffer.from(" "+body.length+" "),body]);};
export function verifyTransportToReceipt({wireBytes,contentEncoding,contentDigestHeader,reprDigestHeader,
  payloadType,signatureB64,publicKeySpkiB64,policyBytes=null,keyid=null,role=null,scope=null,atIso=null,maxDecodedBytes=1048576}) {
  const wireDigest=digest(wireBytes);
  const base={schema:"iris.research.transport-receipt/v1",classification:"PUBLIC_LAB_ONLY",
    snapshot_task_key:null,representation:{content_encoding:contentEncoding,wire_bytes:wireBytes.length,source_wire_digest:wireDigest,
      declared_content_digest:contentDigestHeader,declared_repr_digest:reprDigestHeader},
    derived_artifact:null,signature_valid:null,http_signature_valid:null,
    authority:{known:false,trusted:null,reason:"not_evaluated"},owner_authority:null};
  const reject=(reason,extra={})=>({...base,...extra,outcome:"REJECTED",reason});
  if(contentDigestHeader!==wireDigest)return reject("content_digest_mismatch");
  if(reprDigestHeader!==wireDigest)return reject("repr_digest_mismatch");
  let decoded;
  try {
    if(contentEncoding==="identity") decoded=wireBytes;
    else if(contentEncoding==="gzip") decoded=zlib.gunzipSync(wireBytes,{maxOutputLength:maxDecodedBytes});
    else return reject("unsupported_content_encoding");
    if(decoded.length>maxDecodedBytes) return reject("decoded_size_limit");
  } catch {return reject("decode_failed");}
  const p=pae(payloadType,decoded);
  const artifact={bytes:decoded.length,artifact_sha256:hex(decoded),artifact_digest:digest(decoded),payload_type:payloadType,pae_bytes:p.length,pae_sha256:hex(p)};
  let der,sig;
  try {der=strictB64(publicKeySpkiB64);sig=strictB64(signatureB64);} catch {return reject("invalid_base64",{derived_artifact:artifact});}
  if(der.length!==44)return reject("invalid_spki_length",{derived_artifact:artifact});
  if(!der.subarray(0,12).equals(prefix))return reject("invalid_ed25519_spki_prefix",{derived_artifact:artifact});
  if(sig.length!==64)return reject("invalid_signature_length",{derived_artifact:artifact});
  let ok=false;
  try {ok=crypto.verify(null,p,crypto.createPublicKey({key:der,format:"der",type:"spki"}),sig);} catch {return reject("crypto_error",{derived_artifact:artifact});}
  if(!ok)return reject("invalid_dsse_signature",{derived_artifact:artifact,signature_valid:false});
  const auth=lookupKeyTrust(policyBytes,{keyid,role,scope,atIso,spkiB64:publicKeySpkiB64});
  return {...base,derived_artifact:artifact,signature_valid:true,authority:auth,
    outcome:auth.trusted===true?"VERIFIED_LAB_POLICY_MATCH":auth.known?"SIGNATURE_VALID_UNTRUSTED":"VERIFIED_NO_AUTHORITY"};
}
