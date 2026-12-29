"""Apply three source-pinned, disjoint public candidate overlays offline."""
import argparse
import hashlib
import json
import py_compile
import shutil
import subprocess
from pathlib import Path

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def require(condition, message):
    if not condition:
        raise ValueError(message)

def apply_patch(root, patch):
    result = subprocess.run(
        ["patch", "-p1", "--batch", "--forward", "--fuzz=0",
         "--no-backup-if-mismatch", "-i", str(patch)],
        cwd=root, capture_output=True, text=True,
    )
    require(result.returncode == 0 and "offset" not in result.stdout.lower()
            and "fuzz" not in result.stdout.lower(), result.stdout + result.stderr)
    return result.stdout.strip().splitlines()

def hashes(root):
    return {str(p.relative_to(root)): sha(p) for p in root.rglob("*") if p.is_file()}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("fixtures", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    source, fixtures, output = [p.resolve() for p in (args.source, args.fixtures, args.output)]
    require(not output.exists() and output != source and source not in output.parents,
            "output must be new and outside source")
    manifest = json.loads((fixtures / "combined-overlay-pins-r50.json").read_text())
    originals = manifest["source_sha256"]
    expected = manifest["candidate_sha256"]
    ordered = ["iris-integrated-overlay-r38.patch", "local-agent-output-r45.patch",
               "worker-fit-r49.patch"]
    require(all(sha(source / name) == digest for name, digest in originals.items()), "source pin mismatch")
    require(all(not (source / name).exists() for name in expected.keys() - originals.keys()), "new path already exists")
    for name in ordered:
        require(sha(fixtures / name) == manifest["patches"][name], "component patch pin mismatch")
    combined = b"".join((fixtures / name).read_bytes() for name in ordered)
    require(sha(fixtures / "iris-combined-overlay-r50.patch") == hashlib.sha256(combined).hexdigest(),
            "combined patch mismatch")
    output.mkdir()
    sequential = output / "sequential"
    for name in originals:
        p = sequential / name
        p.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / name, p)
    applied = output / "combined"
    shutil.copytree(sequential, applied)
    individual = {name: apply_patch(sequential, fixtures / name) for name in ordered}
    merged = apply_patch(applied, fixtures / "iris-combined-overlay-r50.patch")
    require(hashes(sequential) == expected == hashes(applied), "candidate output mismatch")
    require(all(sha(source / name) == digest for name, digest in originals.items()), "original modified")
    compiled = []
    for name, digest in expected.items():
        if name.endswith(".py") and originals.get(name) != digest:
            target = output / "compiled" / (name.replace("/", "_") + "c")
            target.parent.mkdir(exist_ok=True)
            py_compile.compile(str(applied / name), cfile=str(target), doraise=True)
            compiled.append(name)
    print(json.dumps({"classification": "PUBLIC_LAB_ONLY", "component_patches": individual,
        "combined_apply": merged, "combined_patch_sha256": hashlib.sha256(combined).hexdigest(),
        "candidate_sha256": expected, "source_sha256": originals,
        "sequential_and_combined_exact": True, "original_unchanged": True,
        "pages_workflow_unchanged": expected[".github/workflows/pages.yml"] == originals[".github/workflows/pages.yml"],
        "compiled": sorted(compiled), "prior_tests_repeated": False, "full_ci": False,
        "production_modified": False, "workflow_dispatched": False}, indent=2, sort_keys=True))

if __name__ == "__main__":
    main()
