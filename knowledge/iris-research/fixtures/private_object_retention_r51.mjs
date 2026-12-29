// Reference mechanism for the existing Supabase JS Storage client.
// No bucket creation, credential loading, HTTP route, or authorization grant.
// Call only server-side after existing authority resolves the scope and bucket.
const encoder = new TextEncoder();
const decoder = new TextDecoder("utf-8", {fatal: true, ignoreBOM: true});
const scopePattern = /^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$/;
const runPattern = /^openai-run-[0-9a-f]{32}$/;
const shaPattern = /^[0-9a-f]{64}$/;
const validScope = s => typeof s === "string" && scopePattern.test(s) && !s.includes("..");
const bytes = text => encoder.encode(text);
const sha = async b => Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", b)),
  x => x.toString(16).padStart(2, "0")).join("");
function artifact(scope, runId) {
  if (!validScope(scope) || !runPattern.test(runId)) throw new Error("INVALID_OWNER_IDENTITY");
  return {kind: "scoped_private_object", name: scope + "/agent-output/" + runId + ".utf8"};
}
async function privateStore(storage, bucketId) {
  if (typeof bucketId !== "string" || !bucketId) throw new Error("BUCKET_UNBOUND");
  const {data, error} = await storage.getBucket(bucketId);
  if (error || data?.id !== bucketId || data?.public !== false) throw new Error("PRIVATE_BUCKET_UNAVAILABLE");
  return storage.from(bucketId);
}
async function observe(store, ref, expected, maxBytes) {
  try {
    const {data, error} = await store.download(ref.name);
    if (error || !data || typeof data.arrayBuffer !== "function") return {status:"UNRESOLVED"};
    if (!Number.isSafeInteger(data.size) || data.size > maxBytes) return {status:"CONFLICT"};
    const b = new Uint8Array(await data.arrayBuffer());
    if (b.byteLength !== data.size || await sha(b) !== expected.output_sha256) return {status:"CONFLICT"};
    const text = decoder.decode(b);
    if (Array.from(text).length !== expected.output_chars) return {status:"CONFLICT"};
    return {status:"RETAINED", text};
  } catch {
    return {status:"UNRESOLVED"};
  }
}
function validLimit(n) {
  if (!Number.isSafeInteger(n) || n <= 0) throw new Error("CALLER_LIMIT_REQUIRED");
}
export async function retainPrivateOutput(storage, bucketId, scope, runId, outputText, maxBytes) {
  validLimit(maxBytes);
  const ref = artifact(scope, runId);
  if (typeof outputText !== "string") throw new Error("TEXT_REQUIRED");
  const b = bytes(outputText);
  // Match Python's strict UTF-8 output digest, including BOM and non-BMP text.
  if (decoder.decode(b) !== outputText) throw new Error("INVALID_UNICODE");
  if (b.byteLength > maxBytes) throw new Error("SOURCE_ARTIFACT_LIMIT");
  const expected = {output_artifact:ref, output_sha256:await sha(b), output_chars:Array.from(outputText).length};
  const store = await privateStore(storage, bucketId);
  // One create-only attempt; success, conflict and lost reply all use owner readback.
  // Never retry a write, replace, delete or create a bucket here.
  let uploadAcknowledged = false;
  try {
    const {data, error} = await store.upload(ref.name, b, {
      contentType:"application/octet-stream", upsert:false,
    });
    uploadAcknowledged = !error && data?.path === ref.name;
  } catch {}
  const observed = await observe(store, ref, expected, maxBytes);
  if (observed.status !== "RETAINED") return {status:observed.status, uploadAcknowledged};
  if (observed.text !== outputText) return {status:"CONFLICT", uploadAcknowledged};
  return {status: "RETAINED", uploadAcknowledged, metadata:expected};
}
// The caller MUST obtain completion from the existing verified scoped owner
// (not unchecked request input), and enforce private read authority independently.
// This helper checks association and bytes, not receipt authenticity or access rights.
export async function recoverPrivateOutput(storage, bucketId, scope, completion, maxBytes) {
  validLimit(maxBytes);
  const p = completion?.payload;
  if (completion?.scope_id !== scope || completion?.event_type !== "openai_agent_run_completed"
      || p?.status !== "model_completed" || !shaPattern.test(p?.output_sha256)
      || !Number.isSafeInteger(p?.output_chars) || p.output_chars < 0) throw new Error("COMPLETION_REQUIRED");
  const ref = artifact(scope, p.evidence_id);
  if (p.output_artifact?.kind !== ref.kind || p.output_artifact?.name !== ref.name)
    throw new Error("ARTIFACT_ASSOCIATION_MISMATCH");
  const store = await privateStore(storage, bucketId);
  return observe(store, ref, p, maxBytes);
}
