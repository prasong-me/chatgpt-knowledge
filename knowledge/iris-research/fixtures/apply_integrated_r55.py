"""Reproduce the four source overlays in an isolated directory, no network."""
import argparse
import hashlib
import json
import py_compile
import shutil
import subprocess
from pathlib import Path

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(condition,message):
    if not condition:raise ValueError(message)
def hashes(root):
    return {str(p.relative_to(root)):sha(p) for p in root.rglob("*") if p.is_file()}
def apply(root,patch):
    result=subprocess.run(["patch","-p1","--batch","--forward","--fuzz=0",
        "--no-backup-if-mismatch","-i",str(patch)],cwd=root,capture_output=True,text=True)
    require(result.returncode==0 and "offset" not in result.stdout.lower() and "fuzz" not in result.stdout.lower(),
            result.stdout+result.stderr)
    return result.stdout.splitlines()

def flattened(original,final,originals,expected):
    body=b""
    for name,d in sorted(expected.items()):
        if originals.get(name)==d:continue
        old=original/name if name in originals else Path("/dev/null")
        label="a/"+name if name in originals else "/dev/null"
        diff=subprocess.run(["diff","-u","--label",label,"--label","b/"+name,str(old),str(final/name)],
                           capture_output=True)
        require(diff.returncode==1, "diff failed: "+name)
        body+=diff.stdout
    return body

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path);parser.add_argument("fixtures",type=Path);parser.add_argument("output",type=Path)
    args=parser.parse_args()
    source,fixtures,out=[p.resolve() for p in (args.source,args.fixtures,args.output)]
    require(not out.exists() and out!=source and source not in out.parents,"output must be new and outside source")
    manifest=json.loads((fixtures/"integration-pins-r55.json").read_text())
    originals=manifest["source_sha256"];expected=manifest["candidate_sha256"]
    require(all(sha(source/name)==d for name,d in originals.items()),"source pin mismatch")
    require(all(not (source/name).exists() for name in expected.keys()-originals.keys()),"addition path conflict")
    require(all(sha(fixtures/s["name"])==s["sha256"] for s in manifest["stages"]),"component patch mismatch")
    out.mkdir();before=out/"original";seq=out/"sequential";one=out/"integrated"
    for name in originals:
        target=before/name;target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source/name,target)
    shutil.copytree(before,seq);shutil.copytree(before,one)
    applied=[]
    for stage in manifest["stages"]:
        result=apply(seq,fixtures/stage["name"])
        require(hashes(seq)==stage["output_sha256"],"stage byte mismatch: "+stage["name"])
        applied.append({"patch":stage["name"],"sha256":stage["sha256"],"paths":result})
    require(hashes(seq)==expected,"final staged bytes mismatch")
    combined=flattened(before,seq,originals,expected)
    flat=fixtures/"iris-integrated-r55.patch"
    require(combined==flat.read_bytes(),"flattened patch differs from published patch")
    if "integrated_patch_sha256" in manifest:
        require(sha(flat)==manifest["integrated_patch_sha256"],"flattened patch pin mismatch")
    one_paths=apply(one,flat)
    require(hashes(one)==expected,"single-patch candidate byte mismatch")
    require(all(sha(source/name)==d for name,d in originals.items()),"source mutated")
    compiled=[]
    for name,d in expected.items():
        if name.endswith(".py") and originals.get(name)!=d:
            c=out/"compiled"/(name.replace("/","_")+"c")
            c.parent.mkdir(exist_ok=True)
            py_compile.compile(str(one/name),cfile=str(c),doraise=True)
            compiled.append(name)
    print(json.dumps({"classification":"PUBLIC_LAB_ONLY","ordered_stage_application":applied,
        "single_patch_paths":one_paths,"integrated_patch_sha256":sha(flat),
        "candidate_sha256":expected,"source_sha256":originals,
        "both_overlays_match_all_expected_bytes":True,"originals_unchanged":True,
        "changed":sum(name in originals and originals[name]!=d for name,d in expected.items()),
        "added":len(expected.keys()-originals.keys()),"unchanged":sum(originals.get(n)==d for n,d in expected.items()),
        "compiled":sorted(compiled),"prior_fixture_tests_repeated":False,"production_modified":False,
        "workflow_dispatched":False,"full_ci":False},indent=2,sort_keys=True))

if __name__=="__main__":main()
