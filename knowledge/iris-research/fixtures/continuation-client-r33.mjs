// Deterministic offline client capability, not an IRIS owner or authorization gate.
export async function prepareContinuation(bytes, expectedDigest) {
  if (!(bytes instanceof Uint8Array) || !/^[0-9a-f]{64}$/i.test(expectedDigest)) throw Error("INPUT_DIGEST_REQUIRED");
  const hex = b => Array.from(new Uint8Array(b), x => x.toString(16).padStart(2,"0")).join("");
  const rawHash = hex(await crypto.subtle.digest("SHA-256",bytes));
  if (rawHash !== expectedDigest.toLowerCase()) throw Error("INPUT_DIGEST_MISMATCH");
  const x=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(bytes));
  if (x.classification!=="PUBLIC_LAB_ONLY" || x.production_dispatch!==false ||
      x.next_client_candidate?.operation!=="prepare_continuation_file") throw Error("NOT_R33_LAB_HANDOFF");
  const rec=x.new_receipt, prior=x.prior_receipt, ref=x.bounded_read_owner;
  if (!rec || !prior || !ref || rec.sequence!==prior.sequence+1 ||
      JSON.stringify(rec)!==JSON.stringify(ref.receipt) || ref.action_status!=="SUCCESS" ||
      x.handoff_status!=="OWNER_RECORD_MATCHED" || !/^[0-9a-f]{64}$/.test(ref.action_sha256))
    throw Error("HANDOFF_REFERENCE_MISMATCH");
  // Reference only; an actual service must independently resolve the receipt.
  const continuation={schema:"iris-derived-client-continuation-r33",classification:"PUBLIC_LAB_ONLY",
    input_sha256:rawHash,receipt_reference:rec,prior_receipt_reference:prior,
    recorded_action_sha256:ref.action_sha256,recorded_workflow_status:x.workflow_status,
    independent_verifier:x.independent_verifier,selected_source:{path:x.retrieved_source.path,blob_sha:x.retrieved_source.blob_sha,sha256:x.retrieved_source.sha256},
    authority:null,operation_executed:false,network_invoked:false,model_invoked:false,
    next_recipient:"existing-owner-backed-runtime",next_action:"resolve_receipt_and_authorized_route"};
  const text=JSON.stringify(continuation,null,2)+"\n";
  const outHash=hex(await crypto.subtle.digest("SHA-256",new TextEncoder().encode(text)));
  return {bytes:new TextEncoder().encode(text),sha256:outHash,reference:continuation};
}
