"""Prepare an entire pinned public source snapshot with R55, without deployment."""
import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path, PurePosixPath

COMMIT="69939a220c9f960d4cfad5a6a733187aa2aed813"
MANIFEST_SHA="149030d15bb989a175e15e64d76d1441758770cf3ddab8ee659ce03752ea898c"
PATCH_SHA="1ce601405c261e35d2c0f17e57d2bdfe588e8c2f1663694801bd4ded77ef4095"

def require(ok,message):
    if not ok:raise ValueError(message)
def sha(data):return hashlib.sha256(data).hexdigest()
def git(source,*args):
    return subprocess.run(["git","-C",str(source),*args],check=True,capture_output=True).stdout
def tree(source):
    resolved=git(source,"rev-parse","--verify",COMMIT+"^{commit}").decode().strip()
    require(resolved==COMMIT,"commit unavailable or mismatch")
    raw=git(source,"ls-tree","-rz","--full-tree",COMMIT)
    entries=[]
    for item in raw.split(b"\0"):
        if not item:continue
        header,path=item.split(b"\t",1)
        mode,kind,blob=header.decode("ascii").split(" ")
        name=path.decode("utf-8",errors="strict")
        parts=PurePosixPath(name).parts
        require(parts and not PurePosixPath(name).is_absolute()
                and all(p not in ("","..",".git") for p in parts)
                and str(PurePosixPath(name))==name,"unsafe tracked path")
        require(kind=="blob" and mode in ("100644","100755"),"unsupported tracked file type")
        entries.append((name,mode,blob))
    require(len(entries)==len({e[0] for e in entries}),"duplicate tracked path")
    return entries

def snapshot(root):
    values={}
    for p in root.rglob("*"):
        if p.is_symlink():raise ValueError("unexpected symlink")
        if p.is_file():
            name=p.relative_to(root).as_posix()
            mode="100755" if p.stat().st_mode & 0o111 else "100644"
            values[name]={"sha256":sha(p.read_bytes()),"mode":mode}
    return values

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path,help="existing local Git clone containing exact public commit")
    parser.add_argument("manifest",type=Path)
    parser.add_argument("patch",type=Path)
    parser.add_argument("output",type=Path,help="new full source directory (not a Git repository)")
    args=parser.parse_args()
    source,manifest,patch,out=[x.resolve() for x in (args.source,args.manifest,args.patch,args.output)]
    require(not out.exists() and out!=source and source not in out.parents,"new output outside clone required")
    mbytes=manifest.read_bytes();pbytes=patch.read_bytes()
    require(sha(mbytes)==MANIFEST_SHA and sha(pbytes)==PATCH_SHA,"artifact pin mismatch")
    m=json.loads(mbytes)
    require(m["integrated_patch_sha256"]==PATCH_SHA,"manifest patch mismatch")
    originals=m["source_sha256"];expected=m["candidate_sha256"]
    entries=tree(source)
    names={n for n,_,_ in entries}
    require(originals.keys()<=names and not (expected.keys()-originals.keys()) & names,"original/addition path mismatch")
    # Validate all affected original blobs against existing pins before preparing the copy.
    by_path={n:(mode,blob) for n,mode,blob in entries}
    require(all(sha(git(source,"cat-file","blob",by_path[n][1]))==d for n,d in originals.items()),"original source drift")
    out.mkdir(parents=True)
    # Export exact tracked blob bytes and executable bits. No checkout, filters,
    # untracked files, .git metadata, credential discovery, installs or network.
    before={}
    for name,mode,blob in entries:
        target=out/name;target.parent.mkdir(parents=True,exist_ok=True)
        data=git(source,"cat-file","blob",blob)
        target.write_bytes(data);target.chmod(0o755 if mode=="100755" else 0o644)
        before[name]={"sha256":sha(data),"mode":mode}
    require(snapshot(out)==before,"source export mismatch")
    result=subprocess.run(["patch","-p1","--batch","--forward","--fuzz=0","--no-backup-if-mismatch",
                           "-i",str(patch)],cwd=out,capture_output=True,text=True)
    require(result.returncode==0 and "fuzz" not in result.stdout.lower() and "offset" not in result.stdout.lower(),
            result.stdout+result.stderr)
    after=snapshot(out)
    untouched={n for n in before if n not in expected}
    changed={n for n in originals if originals[n]!=expected[n]}
    added=set(expected)-set(originals)
    unchanged_anchors=set(originals)-changed
    require(after.keys()==before.keys()|added,"candidate tree membership mismatch")
    require(all(after[n]==before[n] for n in untouched|unchanged_anchors),"untouched file/mode mismatch")
    require(all(after[n]["sha256"]==d for n,d in expected.items()),"candidate byte mismatch")
    require(all(after[n]["mode"]==before[n]["mode"] for n in before),"original file mode mismatch")
    require(all(after[n]["mode"]=="100644" for n in added),"new file mode mismatch")
    # Read-only exact commit object remains the source; never checkout or edit it.
    require(tree(source)==entries,"source tree changed")
    result_map={
        "classification":"COMPLETE_PUBLIC_TRACKED_SOURCE_CANDIDATE_NOT_DEPLOYED",
        "base_commit":COMMIT,"source_files":len(before),"candidate_files":len(after),
        "modified":len(changed),"added":len(added),"unchanged":len(untouched|unchanged_anchors),
        "source_hashes":before,"candidate_hashes":after,
        "changed_paths":sorted(changed),"added_paths":sorted(added),
        "original_commit_unchanged":True,"all_candidate_pins_match":True,
        "no_git_metadata_or_untracked_export":True,"prior_tests_repeated":False,
        "production_modified":False,"workflow_dispatched":False,"dependency_install":False,
    }
    print(json.dumps(result_map,indent=2,sort_keys=True))

if __name__=="__main__":main()
