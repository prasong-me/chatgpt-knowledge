"""Reproducible local application of pinned gateway and caller patches.
Inputs: source checkout (original), flat fixture directory, output temp directory.
Does not deploy, start a server, fetch network data or modify the original.
"""
from pathlib import Path
import hashlib,json,shutil,subprocess,sys,tempfile
src,fixtures=map(Path,sys.argv[1:3])
pins={
"supabase/functions/iris-runtime-gateway/index.ts":"8acef175ba717a5f8284fff879525a047a1c7063110d7f55805fbdd2652fce22",
"iris_core_runtime/supabase_http.py":"cda700d15b66ada25200d835e83d7bcc3dcb7fe234ed46e1319368476c3c8a3c",
"iris_core_runtime/errors.py":"facd00c00dfffdcce53ab965f179ff01f7ee03cf5fd12b5db5f9737dbfc9a896"}
fp={
"gateway-exact-projection-r29.patch":"62ec202f15b6664312b0826b0654a62f2f4c260c53f7b55d36d7d8e3a48bcd81",
"supabase-http-exact-r30.patch":"b3ca68663f571bedf474b93404ceed6a5326d4b7a24e32ebaf9aa264faf19906",
"gateway-patch-run-r29.json":"a98b7d3e48fb777976310db0250f4dc4545de98590783d6fae249f00f493afb5",
"test_caller_r30.py":"14ccf3c733bcf37f989bd107dd3924c29925fd10276e787e9e65ee42deddfe19"}
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
for table,base in [(pins,src),(fp,fixtures)]:
 for f,h in table.items():
  if digest(base/f)!=h: raise ValueError("PIN_MISMATCH:"+f)
with tempfile.TemporaryDirectory(prefix="iris-r30-bundle-") as d:
 dest=Path(d)
 for f in pins:
  (dest/f).parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src/f,dest/f)
 # Isolate the caller from unrelated runtime imports; not a full package build.
 (dest/"iris_core_runtime/__init__.py").write_text("")
 for name in ["gateway-exact-projection-r29.patch","supabase-http-exact-r30.patch"]:
  with open(fixtures/name,"rb") as content: subprocess.run(["patch","-p1"],cwd=dest,stdin=content,stdout=subprocess.PIPE,check=True)
 subprocess.run([sys.executable,"-m","compileall","-q",str(dest/"iris_core_runtime")],check=True)
 result=subprocess.run([sys.executable,str(fixtures/"test_caller_r30.py"),str(fixtures/"gateway-patch-run-r29.json")],env={"PYTHONPATH":str(dest)},capture_output=True,check=True)
 expected=json.loads(result.stdout)
 assert expected["post_calls"]==0 and len(expected["cases"])==8
 output={"classification":"PUBLIC_LAB_ONLY","source_pins":pins,"fixture_pins":fp,"applied_sha256":{f:digest(dest/f) for f in pins},"original_unchanged":all(digest(src/f)==h for f,h in pins.items()),"compiled":True,"isolated_module_only":True,"caller_result_sha256":hashlib.sha256(result.stdout).hexdigest(),"gateway_result_reused":fp["gateway-patch-run-r29.json"],"production_modified":False}
 print(json.dumps(output,indent=2,sort_keys=True))
