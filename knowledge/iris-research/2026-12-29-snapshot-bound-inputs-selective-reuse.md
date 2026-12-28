# 2026-12-29 — Snapshot-bound inputs, discovery dependencies and selective result reuse

## ฐานร่วมและข้อค้นพบ

อ่าน README, SUMMARY และทั้งห้าบทจากเล่มกลาง GitHub ที่ [main d69eaab](https://github.com/prasong-me/chatgpt-knowledge/tree/d69eaabfa0ca771d29a8752a285eee5e0b772770/knowledge/iris-research) ผ่าน connector บัญชี prasong-me และตรวจ directory จริง. ฐานร่วมคือ [ChatGPT v22–23 + Gemini รอบ 4–5](2026-12-28-durable-execution-receipt.md), [GitHub runtime execution/readback](2026-12-28-github-runtime-evidence.md), [state revision และ delivery](2026-12-29-state-revisions-run-receipts-resumable-delivery.md), [owner prefix และ attestation](2026-12-29-owner-prefix-recovery-observation-attestation.md) และ [coverage, byte contracts, stateless MCP](2026-12-29-coverage-frontiers-byte-contracts-stateless-mcp.md). ไม่พบผล Gemini หลังรอบ 5 ในสารบัญหรือ directory ณ snapshot นี้; ไม่สมมติผลใหม่ของ Gemini.

ความรู้ก่อนหน้านี้ยืนยันการใช้ owner receipt ข้าม ephemeral runner ได้จริงตามบันทึกเดิม และแยก compute/persist/delivery, prefix, revision, byte identity และ authority. Gemini เคยศึกษาการ memoize step ของ DBOS, idempotency/epoch ของ Restate และข้อจำกัด iOS background runtime. แต่ยังมีอีกความสัมพันธ์หนึ่ง: แม้ผลเดิมคงอยู่และอ่านกลับได้ **จะทราบได้อย่างไรว่าผลนั้นมาจากชุดข้อมูลต้นทางชุดใด และเมื่อแหล่งหนึ่งเปลี่ยน งานส่วนใดยังใช้ผลเดิมได้**. รอบนี้ค้นกลไกจาก Git, distributed databases, incremental compilers/build systems, storage/data center, HTTP caches, Linux file integrity และ native iOS File Provider; พบความต่างระหว่าง snapshot identity, actual dependency membership และ permission/approval ปัจจุบัน. ไม่ย้อนพิสูจน์ผล run เดิม ไม่เปลี่ยนโครงสร้าง IRIS.

## 1. ความสัมพันธ์ที่พบใน IRIS จริง: blob ถูกต้องไม่รับประกันชุดข้อมูลเดียวกัน

**OBSERVED-SOURCE** — อ่าน runtime main [69939a2](https://github.com/prasong-me/iris-core-runtime/tree/69939a220c9f960d4cfad5a6a733187aa2aed813) ผ่าน connector; ไม่เรียก DB หรือ dispatch จริง.

- [resume.py:35–69](https://github.com/prasong-me/iris-core-runtime/blob/69939a220c9f960d4cfad5a6a733187aa2aed813/iris_core_runtime/resume.py#L35-L69) ใช้ GitHub Contents API กับ ref=BRANCH (main ที่บรรทัด 17); คืน path, decoded content, blob_sha, html_url และ size. แต่ละไฟล์จึงระบุ content identity ได้.
- [reconstruct():113–147](https://github.com/prasong-me/iris-core-runtime/blob/69939a220c9f960d4cfad5a6a733187aa2aed813/iris_core_runtime/resume.py#L113-L147) อ่าน index ก่อน แล้วเรียก _github_file สำหรับ paths ทีละรายการจาก ref เดียวกันที่เป็นชื่อ branch; หลังจากนั้นอ่าน ledger snapshot(30). ในฟังก์ชันนี้ไม่มีจุด resolve main ให้เป็น commit SHA เดียวก่อนอ่านทั้งชุด. นอกจากนี้คืน index excerpt สูงสุด 12,000 characters และ source excerpt สูงสุด 16,000 characters; blob SHA ของ full file จึงไม่บอกเพียงลำพังว่า compute ได้เห็นส่วนใดของไฟล์. ผล ledger มี complete/returned_count ซึ่งบอกขอบเขตของข้อมูลอีกแบบหนึ่ง.
- [continue_work():149–183](https://github.com/prasong-me/iris-core-runtime/blob/69939a220c9f960d4cfad5a6a733187aa2aed813/iris_core_runtime/resume.py#L149-L183) คืน reconstruction; เมื่อ allow_dispatch เป็น true คำสั่ง dispatch ในฟังก์ชันนี้มี task, source, repository, branch, index_path และ evidence_id เป็นอาร์กิวเมนต์ ไม่ส่งชุด source blob SHAs หรือ commit ที่ resolve แล้วโดยตรงใน payload ตรงจุดนั้น. ไม่สรุปว่า downstream ไม่มีหลักฐานอื่น เพราะยังไม่ได้ทดสอบทุก route และ dispatch.
- [ContextSnapshot / Checkpoint](https://github.com/prasong-me/iris-core-runtime/blob/69939a220c9f960d4cfad5a6a733187aa2aed813/continuity_kernel/contracts.py#L47-L104) มี dependencies, permissions, unknowns, evidence อยู่ใน context; checkpoint schema มี evidence แต่ไม่มี dependencies/context ทั้งก้อนเป็น field โดยตรง. [ContinuityLayer.checkpoint](https://github.com/prasong-me/iris-core-runtime/blob/69939a220c9f960d4cfad5a6a733187aa2aed813/continuity_kernel/layers/continuity.py#L7-L25) รวม context.evidence, action.evidence และ verification.checks. นี่คือจุดประกบที่มีอยู่สำหรับ reference ที่มาจากแหล่งจริง ไม่ใช่เหตุผลสร้าง ledger ใหม่.

**INFERENCE:** หาก main เปลี่ยนระหว่าง requests, index จาก commit A และ source จาก commit B อาจต่างก็มี blob SHA จริงแต่ไม่เคยอยู่ร่วมใน snapshot เดียวกัน. กรณีนี้ต่างจาก byte mismatch ของบทก่อน (ซึ่งเปรียบเทียบ serialization) และต่างจาก owner prefix (ซึ่งประเมินความครบของประวัติ). ทั้ง Git commit, file blob, excerpt, ledger anchor และเวลาที่ได้รับเป็นคนละมิติของข้อมูล. แม้ pin Git commit แล้วก็ไม่ได้ทำให้ Git กับ Supabase snapshot เป็น atomic global snapshot; ต้องรักษาขอบเขตของ owner แต่ละแหล่งตามที่อ่านจริง. ผลการรันก่อนหน้าไม่ได้ถูกหักล้าง.

## 2. การทดลองจริงขนาดเล็กจากฟังก์ชันต้นฉบับ (CHATGPT-OBSERVED)

ใช้ Python standard library, Git CLI และ temporary local repository สังเคราะห์สี่ commits; ไม่มีข้อมูลจริง/การต่อ network/การแก้ runtime source. ดึง resume.py จาก commit 69939a2 ผ่าน connector แล้วใช้ ast เลือกเฉพาะ _github_file, _scope และ reconstruct มาคอมไพล์โดยไม่เปลี่ยน logic. Mock urllib.request.urlopen ให้คืนผล Contents API รูปแบบ base64 จาก git show ของ commit ที่ fixture กำหนด พร้อม blob SHA จริงจาก git rev-parse. Stub context.resolve_scope และ ledger.read_snapshot เป็น scope สังเคราะห์และ ledger ว่าง. ผลจริง exit 0:

```text
PASS original reconstruct: two valid blob SHAs, mixed snapshots version=1 version=2
PASS same original functions with pinned ref: consistent Git input snapshot
PASS new commit, unchanged selected blobs: global revision alone over-invalidates
PASS same old blobs, new directory member: positive-only read set misses discovery change
```

รายละเอียดที่ทำซ้ำได้:
1. A มี knowledge/index.md และ knowledge/body.md เป็น version=1; B เปลี่ยนทั้งคู่เป็น version=2. เมื่อ query ref=main ครั้งแรก mock resolve ไป A และครั้งถัดไป B; ทั้งสอง responses มี blob SHA ที่คำนวณโดย Git จริง. เรียก reconstruct(paths=[body]) จากฟังก์ชันต้นฉบับ และ assert index_excerpt == version=1, sources[0].content == version=2.
2. ล้างรายการ call แล้วกำหนด BRANCH ใน isolated module namespace เป็น SHA ของ A (ไม่ได้แก้ไฟล์ต้นฉบับ). เรียกฟังก์ชันเดิม; ทุก request ใช้ A และ index/body ต่างเป็น version=1. นี่คือ proof-of-concept ของการ pin ref ไม่ใช่การทดสอบ modification ใน production, concurrent real GitHub API หรือ deploy.
3. Commit C เพิ่ม unrelated.md. เปรียบเทียบ git rev-parse B:path กับ C:path ของทั้ง index/body; SHA เท่ากันแม้ commit ต่างกัน.
4. Commit D เพิ่ม new.md. Blob ของไฟล์เดิมทั้งหมดเท่ากัน แต่ git ls-tree --name-only C:knowledge ต่างจาก D:knowledge. ถ้างานเดิมค้นสมาชิกทั้งหมดของ knowledge/ การตรวจแค่ไฟล์ที่เคยอ่านจะไม่พบสมาชิกใหม่.

โค้ดทำซ้ำ (ให้มี resume.py ต้นฉบับจาก commit ที่อ้างในหัวข้อ 1 ในพื้นที่ทดลอง; ใช้ exception stub และไม่ import package ที่เชื่อม production):
```python
import ast, base64, hashlib, json, subprocess, tempfile, pathlib, urllib.parse, urllib.request, urllib.error
from typing import Any
from unittest.mock import patch
src=pathlib.Path('resume.py').read_text(encoding='utf-8')  # exact source from pinned commit
# Use only the original _github_file(), _scope(), reconstruct() implementations.
selected=[node for node in ast.parse(src).body if isinstance(node,ast.FunctionDef) and node.name in ('_github_file','_scope','reconstruct')]
class RuntimeGuardError(Exception): pass
with tempfile.TemporaryDirectory() as tmp:
    root=pathlib.Path(tmp)
    def git(*args): return subprocess.check_output(['git','-C',tmp,*args],stderr=subprocess.DEVNULL).decode().strip()
    git('init','-b','main');git('config','user.name','fixture');git('config','user.email','fixture@example.invalid')
    (root/'knowledge').mkdir()
    idx='knowledge/index.md'; body='knowledge/body.md'; other='knowledge/unrelated.md'
    def write(p,s): (root/p).write_text(s,encoding='utf-8')
    def commit(msg):
        git('add','.');git('commit','-m',msg);return git('rev-parse','HEAD')
    write(idx,'version=1');write(body,'version=1')
    a=commit('A')
    write(idx,'version=2');write(body,'version=2')
    b=commit('B')
    write(other,'independent');c=commit('unrelated')
    write('knowledge/new.md','new member');d=commit('membership')
    class Context:
        def resolve_scope(self,s):return s
    class Ledger:
        def read_snapshot(self,n):return {'entries':0},[]
    ns=dict(Any=Any,RuntimeGuardError=RuntimeGuardError,urllib=urllib,base64=base64,json=json,REPOSITORY='fixture',BRANCH='main',GITHUB_API='https://example.invalid',INDEX_PATH=idx,get_ledger=lambda *args: Ledger(),storage_backend_name=lambda _: 'fixture')
    exec(compile(ast.Module(body=selected,type_ignores=[]),'source','exec'),ns)
    class Response:
        def __init__(self, data):self.data=data
        def __enter__(self):return self
        def __exit__(self,*_):pass
        def read(self):return json.dumps(self.data).encode()
    calls=[]
    def fake(req,timeout):
        url=urllib.parse.urlsplit(req.full_url)
        ref=urllib.parse.parse_qs(url.query)['ref'][0]
        path=urllib.parse.unquote(url.path.split('/contents/',1)[1])
        actual=(a if len(calls)==0 else b) if ref=='main' else ref
        calls.append((ref,path,actual))
        blob=git('rev-parse',actual+':'+path)
        data=subprocess.check_output(['git','-C',tmp,'show',actual+':'+path])
        return Response({'type':'file','encoding':'base64','content':base64.b64encode(data).decode(),'sha':blob,'size':len(data)})
    with patch('urllib.request.urlopen',fake):
        r=ns['reconstruct'](Context(),{'paths':[body]})
        assert r['index_excerpt']=='version=1' and r['sources'][0]['content']=='version=2'
        assert len({x[2] for x in calls})==2
        print('PASS original reconstruct: two valid blob SHAs, mixed snapshots', r['index_excerpt'],r['sources'][0]['content'])
        calls.clear()
        # Only replace BRANCH in the isolated module namespace with the resolved commit.
        ns['BRANCH']=a
        r=ns['reconstruct'](Context(),{'paths':[body]})
        assert r['index_excerpt']==r['sources'][0]['content']=='version=1'
        assert {x[2] for x in calls}=={a}
        print('PASS same original functions with pinned ref: consistent Git input snapshot')
    assert git('rev-parse',b+':'+body)==git('rev-parse',c+':'+body)
    assert git('rev-parse',b+':'+idx)==git('rev-parse',c+':'+idx)
    print('PASS new commit, unchanged selected blobs: global revision alone over-invalidates')
    assert all(git('rev-parse',c+':'+p)==git('rev-parse',d+':'+p) for p in (idx,body,other))
    assert git('ls-tree','--name-only',c+':knowledge')!=git('ls-tree','--name-only',d+':knowledge')
    print('PASS same old blobs, new directory member: positive-only read set misses discovery change')
```

ผลที่พิสูจน์มีขอบเขตเฉพาะฟังก์ชันและ fixture: mixed snapshot เป็นพฤติกรรมที่เกิดได้โดยไม่ต้องให้ GitHub คืนข้อมูลผิด; การเปลี่ยน commit ทั้ง repo ไม่ได้บอกว่าผลทุก Atom ล้าสมัย; การเทียบรายการไฟล์เก่าเท่านั้นก็ไม่ครอบคลุมงานแบบ discovery. ไม่พิสูจน์ว่า mixed read เคยเกิดจริงใน Production.

## 3. กลไกภายนอกที่เปลี่ยนความเข้าใจ: input contract ไม่เท่ากับ execution receipt

**EXTERNAL-DOCUMENTED**
- [Git object model](https://git-scm.com/book/en/v2/Git-Internals-Git-Objects) / [ฉบับ Bahasa Indonesia](https://git-scm.com/book/id/v2/Git-Internals-Git-Objects.html): commit ชี้ root tree ซึ่งชี้ tree/blob ของไฟล์และสมาชิก directory. [GitHub Contents API](https://docs.github.com/en/rest/repos/contents#get-repository-content) รองรับ ref เป็น commit/branch/tag. [Get commit API](https://docs.github.com/en/rest/commits/commits#get-a-commit) resolve reference เป็น commit ID ได้. กลไกที่มีอยู่แล้วไม่ต้องเพิ่ม database หรือ runner.
- [Bazel Skyframe](https://bazel.build/reference/skyframe) เก็บ dependencies ของ value จากการอ่านจริง; การอ่าน filesystem โดยไม่แจ้ง dependency ทำให้ incremental build ผิด. แยก FileStateValue, FileValue และ DirectoryListingValue รวมถึง change pruning เมื่อผลใหม่ของ node เท่ากับค่าเดิม. [Rust compiler red-green](https://rustc-dev-guide.rust-lang.org/queries/incremental-compilation.html) เก็บ query DAG พร้อมลำดับการอ่าน; หากเงื่อนไข branch เปลี่ยนต้องประเมิน dynamic dependencies ใหม่ ไม่ถือ read set เดิมครบเสมอ. Deterministic query ที่ inputs ไม่เปลี่ยนใช้ผลเดิมได้; ผล output ที่เหมือนเดิมอาจหยุดการ propagate ต่อได้ แม้ source ของ node เปลี่ยน.
- [Build Systems à la Carte: Theory and Practice (Mokhov, Mitchell, Peyton Jones, JFP 2020)](https://doi.org/10.1017/S0956796820000088) เปรียบเทียบมิติ static/dynamic dependencies, local/cloud, deterministic/non-deterministic tasks และ early cutoff. นี่เป็นทฤษฎีให้เลือกกลไกตามหน้าที่ ไม่ใช่คำสั่งให้ IRIS เป็น build system.
- [Bazel Remote Execution API source](https://github.com/bazelbuild/remote-apis/blob/main/build/bazel/remote/execution/v2/remote_execution.proto) แยก Action ที่อ้าง command_digest, input_root_digest และ do_not_cache ออกจาก ActionResult; [Remote Caching](https://bazel.build/versions/7.3.0/remote/caching) แยก action-cache mapping จาก Content Addressable Storage (CAS) ของ output bytes. รูปแบบนี้ทำให้ remote worker pool ใช้ผลซ้ำได้ แต่ cache hit ไม่ใช่หลักฐาน authority, side-effect completion หรือว่า AI ให้ผลเชิงความหมายถูกต้อง. AI non-deterministic และ external mutable tool calls ไม่สามารถใช้สมมติฐาน hermetic compilation โดยอัตโนมัติ.

**สังเคราะห์ร่วม:** DBOS memoization และ Restate invocation lookup ที่ Gemini ศึกษากับ receipt ของ ChatGPT อธิบายการกลับมาใช้ผล **งานเดิม**. Skyframe และ REAPI เพิ่มอีกกรณีคือ **งานต่อเนื่องหรือ Node อื่นที่นำผลสำเร็จเดิมมาใช้ภายใต้ dependency contract ที่ยังตรง**. ผลเดิมเป็น historical fact แม้ input เปลี่ยน; ไม่ลบทิ้งหรือ rewrite. หากต้องใช้กับ state ใหม่ ให้พิจารณาเฉพาะสิ่งที่สัมพันธ์กับผลนั้น: input identity ที่ใช้จริง, operation/arguments, version ของ tool/schema/rules ที่มีผลต่อการตีความ, ขอบเขต permission/approval ปัจจุบัน และส่วนข้อมูลที่ต้องค้นใหม่. ไม่กำหนด schema/field/ID ใหม่เอง. การ reuse output bytes ไม่ใช่การอนุมัติเก่าให้ทำ side effect ครั้งใหม่. และสำหรับ external search/AI ที่ dependency ไม่อาจระบุครบ การเทียบ input digest เป็นเพียงข้อมูลสนับสนุน ไม่พิสูจน์ deterministic equivalence.

## 4. Database / Data Center: การค้นพบที่ไม่พบอะไรเป็น dependency ได้

- [PostgreSQL transaction isolation](https://www.postgresql.org/docs/current/transaction-iso.html) และ [เอกสารญี่ปุ่น PG17](https://www.postgresql.jp/docs/17/transaction-iso.html) แยก read committed (แต่ละ statement เห็น snapshot ตามช่วงที่อ่าน), repeatable read และ serializable. Predicate locks ใน PostgreSQL SSI ใช้ตรวจว่าการเขียนจะทำให้ผล query ที่เคยอ่านเปลี่ยนหรือไม่; serialization failure ต้อง retry transaction ตาม contract. ไม่ทำให้ external API/AI ทั้งหมดเป็น transaction เดียว.
- [FoundationDB Developer Guide — snapshot reads](https://apple.github.io/foundationdb/developer-guide.html#snapshot-reads), [ReadTransaction](https://apple.github.io/foundationdb/javadoc/com/apple/foundationdb/ReadTransaction.html) และ [FDB read/write path](https://apple.github.io/foundationdb/read-write-path.html) แสดง read conflict range ไม่จำกัดเฉพาะค่าที่คืนมา; การเพิ่ม key ในช่วงที่อ่านอาจเป็น conflict. Snapshot read แบบผ่อนเงื่อนไขมีข้อแลกเปลี่ยนและเพิ่ม explicit conflict key/range ได้ตามหน้าที่. เป็นกลไกตัวอย่าง ไม่ย้าย PostgreSQL/Supabase เดิม.
- [Apache Iceberg specification — snapshots and manifest lists](https://iceberg.apache.org/spec/#manifest-lists) ใช้ metadata root/manifest เพื่อบอกสมาชิก snapshot และสรุป partition สำหรับวางแผนการอ่านโดยไม่สแกนทุก manifest. แสดงว่าสมาชิกของ data set มี identity ของตัวเองและใช้ข้อมูลเดิมซ้ำได้ใน snapshot ใหม่; ไม่ถือว่า manifest เป็น business evidence verification หรือเสนอ data lake ใหม่.

**INFERENCE:** ใน IRIS Step 1 แบบ discovery และการประสาน Parallel-at-Atom ถ้า Atom ต้องตอบว่า "มีผลใดอยู่ใน scope นี้ทั้งหมด" ผล empty/missing ภายใต้ query ที่ระบุ กับผลจากการเชื่อมต่อไม่ได้ มีความหมายต่างกัน. Data set membership เปลี่ยนอาจทำให้ผล analysis/lifecycle ที่อิงการค้นครบชุดต้องประเมินใหม่ แม้ทุก artifact เดิมคงเดิม; ในทางกลับกันงานที่อ่านเฉพาะ path/Atom เฉพาะอาจไม่ต้องคำนวณใหม่เมื่อมีไฟล์อื่นเพิ่ม. ตัวอย่างเกิดจริงใน Git fixture. เงื่อนไขการอ่าน/ค้นที่เป็นข้อมูลจริงและ owner anchor จึงมีประโยชน์ต่อ Gate เดิมมากกว่า invalidation ทุก Node ตาม global timestamp. ไม่สรุปว่า IRIS มี predicate-read tracking แล้ว ไม่สร้างระบบกำกับชุดข้อมูลใหม่.

## 5. Network / OS / hardware / mobile delivery: materialization ไม่เท่ากับ identity หรือ authority

- [HTTP caching RFC 9111 §3.5, §4.1, §4.3](https://www.rfc-editor.org/rfc/rfc9111.html) แยก response matching (รวม Vary), freshness/revalidation และข้อจำกัดของ shared caches สำหรับ authenticated responses. 304 หมายถึงใช้ stored representation ที่ตรวจเงื่อนไขแล้ว ไม่ใช่ผล compute ใหม่ หรือการอนุญาตข้าม principal/scope. [GitHub conditional request guidance](https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api#use-conditional-requests-if-appropriate) ให้ใช้ ETag และ authenticated conditional requests ที่ได้ 304 สามารถลด primary rate-limit usage. ไม่สรุป quota ของบัญชีจริงหรือ ETag contract ของ IRIS Gateway ที่ยังไม่ได้วัด.
- [Git partial clone](https://git-scm.com/docs/partial-clone.html) แยก object ที่คาดว่าจะดึงจาก promisor remote ออกจาก local corruption; blobless clone ดึงเนื้อหาเมื่อจำเป็น. ไม่ได้ทำให้ missing object ใช้งานได้ขณะ offline. [Sparse checkout](https://git-scm.com/docs/git-sparse-checkout) ลดไฟล์ใน working tree เป็นคนละกลไกกับ partial clone. แสดงทางลด transfer/storage เมื่อ device/runner ต้องการเฉพาะข้อมูลอ้างอิงจริง; ไม่ต้อง clone ทั้ง repo บนมือถือถ้า Contents API เดิมพอ.
- [Linux fs-verity](https://docs.kernel.org/filesystems/fsverity.html) ตรวจ readable file blocks ตาม Merkle tree เมื่ออ่านและให้ digest สำหรับการตรวจ authenticity เพิ่มเติม; integrity ของ bytes ไม่ใช่ signature trust และไม่ได้ทดแทนการตรวจความครบของ input set. เหมาะเป็นตัวอย่างข้าม OS/data center ของการแยกการตรวจเนื้อหาจากการโหลดเนื้อหาทั้งหมด. ไม่ได้เปิด fs-verity หรือทดสอบ hardware จริงในรอบนี้.
- [Apple File Provider](https://developer.apple.com/documentation/fileprovider) ระบุ NSFileProviderReplicatedExtension สำหรับ macOS 11+/iOS 16+; [synchronizing extension](https://developer.apple.com/documentation/fileprovider/synchronizing-the-file-provider-extension) แยก dataless item (metadata) และ materialized item (content ด้วย). [NSFileProviderItemVersion](https://developer.apple.com/documentation/fileprovider/nsfileprovideritemversion) แยก contentVersion กับ metadataVersion; metadata เปลี่ยนได้โดยไม่โหลด bytes ใหม่ และ [eviction](https://developer.apple.com/documentation/fileprovider/nsfileprovidermanager/evictitem(identifier:completionhandler:)) อาจเอา local content copy ที่ไม่มี pending change ออก. File Provider item identifier, metadata/content versions, owner receipt และ digest คนละ namespace. Native Files surface จึงเป็นตัวอย่างการแสดงข้อมูล owner แบบ on-demand ไม่ใช่ owner ใหม่/compute host และ item ปรากฏใน Files ไม่ได้พิสูจน์ว่า bytes อยู่บนอุปกรณ์ทันที. ยังไม่มีหลักฐานว่า native extension มีอยู่ใน IRIS, entitlement/distribution หรือค่าใช้จ่ายการใช้งานจริง; ไม่สร้าง extension ในงานวิจัย.

## 6. การประกบโดยรักษาสามองค์ประกอบเดิม

| กรณี | ความสัมพันธ์กับ IRIS เดิม | ทางเลือกและข้อแลกเปลี่ยน |
|---|---|---|
| เริ่มงานหรือ resume ที่ต้องอ่านหลายไฟล์จาก reference เดียว | IRIS Adapter / existing Resume: อ่าน commit ที่ resolve แล้วพร้อม path/blob identity ตามจริง; เก็บขอบเขต excerpt ที่ได้รับ | pin commit ของ GitHub ที่มีอยู่เป็นทางตรง ฟรีในบริบทการอ่านที่ได้รับอนุญาต; อ่าน latest ใหม่เมื่อจำเป็น แต่ pinned Git มิได้ทำให้หลาย storage พร้อมกัน |
| ผลเดิมยังอยู่ | Storage Lifecycle: owner receipt/record/bytes คงเดิมแบบ append-only | ใช้ผลจาก owner เดิมแทนการ compute ซ้ำ; cache เป็น optimization ไม่ใช่ ledger หรือแหล่งอนุมัติ |
| ข้อมูลต้นฉบับเพิ่มหรือเปลี่ยน | IRIS Workflow Lifecycle: ตรวจ dependency ที่สัมพันธ์กับ Atom และ discovery membership ตาม contract จริง | global head ตรวจง่ายแต่ over-invalidate; actual read set ร่วมกับ query membership/selectors ลดงานซ้ำได้แต่ต้องพิสูจน์ขอบเขตและ dependencies ที่มองไม่เห็น; หากไม่ทราบก็ไม่อ้างว่าผล current |
| เชื่อมผลข้าม Node / AI | existing independent Gate: ประเมิน historical derivation, current applicability, authority และ artifact existence แยกกัน | ผลที่ใช้ร่วมได้อาจมี output bytes เดิมพร้อม evidence ล่าสุด ไม่ถือว่าได้ execution/approval ใหม่; non-deterministic compute กับ mutation ต้องพิจารณาตาม contract เดิม |
| บนมือถือ | existing delivery surface: อ่าน metadata/version ก่อน รับ bytes เมื่อจำเป็นและมีสิทธิ์ | Pages + owner GET ที่มีอยู่เรียบง่ายกว่าการเพิ่ม File Provider; native Files integration มีประโยชน์หากต้องเปิดเอกสารข้ามแอปจริง แต่ต้องยืนยัน availability/entitlement ก่อน ไม่ตั้งบริการใหม่ |

```text
existing Adapter / Resume -> source selector -> resolved owner snapshot / read scope
                                      |         -> actual input bytes/excerpt/refs
existing Workflow Atom --------------+         -> existing Runner / AI (when needed)
historical owner result + input evidence --------> independent Gate -> current applicability
Storage Lifecycle (unchanged) ------------------> immutable receipt/artifact -> existing Delivery
```

**ความเข้าใจที่เปลี่ยน:** ก่อนหน้านี้เน้น "ผลรันเดิมยังอยู่และอ่านต่อได้" ตอนนี้เห็นว่าความต่อเนื่องยังมีมิติของความสัมพันธ์ระหว่างผลกับชุดข้อมูลที่ทำให้เกิดผลนั้น. การแก้ข้อมูลส่วนหนึ่งไม่ควรลบความจริงที่เกิดแล้วหรือต้องเริ่มทั้งระบบใหม่; การระบุแหล่งอ้างอิงที่ถูกต้องและขอบเขตการค้นของแต่ละ Atom ช่วยให้คัดเฉพาะส่วนที่สัมพันธ์กันได้. สอดคล้องกับ state-centric, evidence-governed control center และ Parallel Coexistence โดย AI เป็น compute adapter.

**PROPOSAL เท่านั้น:** ลอง resolve commit ก่อน batch reads บน existing Resume/Adapter และส่งต่อ reference ที่ตรวจได้ใน data/evidence contract ปัจจุบันเมื่อมีการพัฒนาจริง; ใช้ proof-of-concept ที่ทำได้แล้วเป็นฐาน ไม่ประกาศ field, lifecycle, requirement หรือ Gate ใหม่. **UNKNOWN:** mixed Git input ที่เคยเกิดใน production, การส่ง input references downstream จริง, permission freshness และ dependency mapping ของงานจริง, snapshot ที่สอดคล้องข้าม Git/DB, การใช้ native File Provider และ independent Gate จริง. ไม่ซื้อ ไม่ deploy ไม่แก้ source/Production; ไม่มีการเผยแพร่ค่าลับหรือข้อมูลส่วนตัว. รอบนี้ใช้เอกสาร/มาตรฐาน/ซอร์สหลายค่ายและหลายภาษา (รวมญี่ปุ่นและอินโดนีเซีย) ไม่อ้างว่าสำรวจครบทุกภาษา/ภูมิภาค. ให้ใช้บทนี้ร่วมกับบทเดิมและผล Gemini เมื่อมีหลักฐานใหม่ต่อไป.
