"""Map a separate observation to the existing CK VerificationResult interface.
No checkpoint changes, no execution of the previous action.
"""
import hashlib,json,sys
from pathlib import Path
src,observation,owner,output=map(Path,sys.argv[1:5])
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(observation)=="14ca16c5aca6e701fd64a4a9565cd579fdd530caf9457e49bf829ba16acb50b9"
assert sha(owner)=="8eb41b4efb2d1365786481ad53c93816ddbe4c1a290eb0809559064f341883e0"
for p,d in {"continuity_kernel/contracts.py":"e896d145d62bd786b753120f2343e031f0dc0421aa27c76e922c6ce0f9da0e76","continuity_kernel/layers/assurance.py":"b30514c0bf0586ee4507d9ffac0c6638e0a7d0eb7ed94fe2cd6c0bfbbbfa8bcd"}.items():
    assert sha(src/p)==d
# Import the actual contract class and assurance function via exact AST of
# the EvidenceGovernance class only (all unrelated layer imports unnecessary).
import ast
assert (src/"continuity_kernel/__init__.py").read_bytes()==b""
sys.path.insert(0,str(src))
from continuity_kernel.contracts import ActionResult,VerificationResult
tree=ast.parse((src/"continuity_kernel/layers/assurance.py").read_text())
ns={"ActionResult":ActionResult,"VerificationResult":VerificationResult}
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=="EvidenceGovernance"],type_ignores=[]),"<pinned EvidenceGovernance>","exec"),ns)
o=json.loads(observation.read_bytes())
rows=[json.loads(line) for line in owner.read_text().splitlines()]
r=rows[o["receipt_reference"]["sequence"]-1]
assert r["entry_hash"]==o["receipt_reference"]["entry_hash"]
a=ActionResult(**r["checkpoint"]["action_result"])
v=VerificationResult(**o["verification_result_candidate"])
outcome,issues=ns["EvidenceGovernance"]().completion_status(a,v,o["observed_checks"])
assert outcome==r["checkpoint"]["status"]=="EXECUTED_UNVERIFIED"
assert sha(owner)==o["owner_file_sha256"]
result={"classification":"PUBLIC_LAB_ONLY","observation_sha256":sha(observation),"original_recorded_status":r["checkpoint"]["status"],"candidate_contract_status":v.status,"verified":v.verified,"independent":v.independent,"actual_existing_completion_status":outcome,"issues":issues,"owner_unchanged":True,"checkpoint_rewritten":False}
with output.open("x",encoding="utf-8") as f: f.write(json.dumps(result,sort_keys=True,indent=2)+"\n")
