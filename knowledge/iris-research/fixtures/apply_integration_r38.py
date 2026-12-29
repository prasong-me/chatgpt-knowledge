"""Build a pin-checked IRIS source overlay in a new local directory, no network."""
import argparse, hashlib, json, shutil, subprocess
from pathlib import Path

SOURCES={
 ".github/workflows/autonomous-worker.yml":"d78534a214cc8b9f59ccd088c2f4f2ab94d68ecb2ffa82bcd36046a3e6c4d86b",
 ".github/workflows/pages.yml":"1a419fae098dfe44657f21a69aad069c1853b1075c87ac5c4e29747eea090cf7",
 "continuity_kernel/runtime/actions_adapter.py":"dfa091483388e5e0793c81863f538e3d14a783eb2d4e46dbb75a9a3b91f8b320",
 "iris_core_runtime/supabase_http.py":"cda700d15b66ada25200d835e83d7bcc3dcb7fe234ed46e1319368476c3c8a3c",
 "supabase/functions/iris-runtime-gateway/index.ts":"8acef175ba717a5f8284fff879525a047a1c7063110d7f55805fbdd2652fce22",
 "web/index.html":"4713cdfb5d5bd23e10ac015abc3b8202eb1713edb946bc7e285d75c47fee260e",
}
PATCHES=[
 ("gateway-exact-projection-r29.patch","62ec202f15b6664312b0826b0654a62f2f4c260c53f7b55d36d7d8e3a48bcd81"),
 ("supabase-http-exact-r30.patch","b3ca68663f571bedf474b93404ceed6a5326d4b7a24e32ebaf9aa264faf19906"),
 ("actions-selected-paths-r35.patch","24b483c5d4abfe119084034aeb8b12fc9afeea00bfa2358c8fcf8d1ee7dbcb94"),
 ("actions-owner-metadata-r37.patch","98e391c077bdea0ef0f17b399629098dddf9605a1f9e37ca2cabb202ffee1d78"),
 ("pages-continuation-client-r37.patch","8f6c182bfb6ffb8f08289416932030c112e22d8b388d27c85e9994ae57799fb6"),
]
EXPECTED={
 ".github/workflows/autonomous-worker.yml":"8ad8fec735c2d37ec8b9c880bd07fab11b64a4cd6a0df5aa504be2a2760eb3ab",
 ".github/workflows/pages.yml":SOURCES[".github/workflows/pages.yml"],
 "continuity_kernel/runtime/actions_adapter.py":"d9729d53f7d7b26ce556a8a395ee099d24bd5071fbb45376d24ec3d6256f22c1",
 "iris_core_runtime/supabase_http.py":"cf87e534b9ba5a3757e29d47a7361815113087530d0fbfb1c0999ae810b74d11",
 "supabase/functions/iris-runtime-gateway/index.ts":"0e7b1d8978cd4ce2e2c8598f0b03b59f697e43aff2b80668b90e1e2f57fc41a1",
 "web/index.html":"33765972598db9bb4b7248c101b2b68cbf062f4e74cd4e4f09b91fd68c947a79",
 "web/lab/continuation-r36.html":"5a4e49a4da795d9249d40d6c8e695d89df3aee47148e637ab180eebfb9e723e4"
}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(ok,msg):
 if not ok: raise ValueError(msg)
def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument("source",type=Path);a.add_argument("fixtures",type=Path);a.add_argument("output",type=Path);p=a.parse_args()
 source,fixtures,out=(x.resolve() for x in (p.source,p.fixtures,p.output))
 need(not out.exists(),"output must be a new directory")
 need(out!=source and source not in out.parents,"output must be outside original checkout")
 need(not (source/"web/lab/continuation-r36.html").exists(),"destination already exists in source")
 for name,d in SOURCES.items(): need(sha(source/name)==d,"source pin mismatch: "+name)
 for name,d in PATCHES:need(sha(fixtures/name)==d,"patch pin mismatch: "+name)
 out.mkdir(parents=True)
 for name in SOURCES:
  target=out/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source/name,target)
 ordered=[]
 for name,d in PATCHES:
  r=subprocess.run(["patch","-p1","--batch","--forward","--fuzz=0","--no-backup-if-mismatch","-i",str(fixtures/name)],cwd=out,text=True,capture_output=True)
  need(r.returncode==0 and "offset" not in r.stdout.lower() and "fuzz" not in r.stdout.lower(),"patch failed: "+name+" "+r.stdout+r.stderr)
  ordered.append({"patch":name,"sha256":d,"output":r.stdout.strip().splitlines()})
 files={str(f.relative_to(out)):sha(f) for f in out.rglob("*") if f.is_file()}
 need(files==EXPECTED,"overlay output does not match all known candidate byte hashes")
 need(all(sha(source/name)==d for name,d in SOURCES.items()),"source unexpectedly changed")
 print(json.dumps({"classification":"PUBLIC_LAB_ONLY","source_sha256":SOURCES,"ordered_patches":ordered,"candidate_sha256":files,"source_unchanged":True,"pages_workflow_unchanged":files[".github/workflows/pages.yml"]==SOURCES[".github/workflows/pages.yml"],"composition":"five patches applied exactly with no fuzz/offset; six output files added/changed plus one unchanged control anchor","full_repo_build_or_ci":False,"production_modified":False,"workflow_dispatched":False},indent=2,sort_keys=True))
if __name__=="__main__":main()
