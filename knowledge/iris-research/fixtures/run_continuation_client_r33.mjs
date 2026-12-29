import {readFile,writeFile} from "node:fs/promises";
import {prepareContinuation} from "./continuation-client-r33.mjs";
const [, ,input, expectedSha, output]=process.argv;
const bytes=new Uint8Array(await readFile(input));
const r=await prepareContinuation(bytes,expectedSha);
await writeFile(output,r.bytes,{flag:"wx"});
console.log(JSON.stringify({input_sha256:expectedSha,derived_sha256:r.sha256,derived_bytes:r.bytes.byteLength,sequence:r.reference.receipt_reference.sequence,model_invoked:false,network_invoked:false}));
