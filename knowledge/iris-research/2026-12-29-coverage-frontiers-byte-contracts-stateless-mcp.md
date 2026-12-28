# 2026-12-29 — Coverage frontiers, cross-runtime byte contracts and stateless MCP

## ฐานร่วมและขอบเขตการค้นพบ

อ่าน README, SUMMARY และทั้งสามบทจาก main ที่ [b83af87](https://github.com/prasong-me/chatgpt-knowledge/commit/b83af8704f5df0bec129dfaabb92b36dfcd59910) ก่อนค้นคว้า: [ChatGPT v22–23 และ Gemini รอบ 4–5](2026-12-28-durable-execution-receipt.md), [ผลรันจริงและ fresh-runner readback](2026-12-28-github-runtime-evidence.md), [revision/dispatch receipt/resumable delivery](2026-12-29-state-revisions-run-receipts-resumable-delivery.md). ระหว่างบันทึก main เปลี่ยนเป็น [44095ae](https://github.com/prasong-me/chatgpt-knowledge/commit/44095ae3834d82cb786fa469b972a2c8ece56468) เพราะบท [Owner-prefix recovery, observation boundaries and independent attestation](2026-12-29-owner-prefix-recovery-observation-attestation.md) ถูกเพิ่มพร้อมกัน. อ่านบทใหม่แล้วและรักษาทุกบรรทัดใน SUMMARY ล่าสุด. บทนั้นศึกษาขอบเขต owner prefix, PostgreSQL sequence/CDC, TiCDC, Realtime, MCP 2025-11-25, SwiftData, RATS และผลทดลอง consumer recovery แล้ว จึงไม่เขียนความรู้เหล่านั้นซ้ำ. ไม่พบหลักฐาน Gemini หลังรอบ 5 ในเล่มที่อ่านล่าสุด; ไม่สมมติผลรอบถัดไป.

ผลทั้งสองค่ายและบทล่าสุดชี้ให้แยก compute, persistence, delivery, consumer progress และ evidence. รอบนี้ค้นข้ามเอกสาร/ซอร์สของ distributed state, language/crypto, native OS, storage hardware และ API/MCP จากหลายแหล่งรวมภาษาจีน. ข้อค้นพบที่ยังเพิ่มจากบทที่เขียนพร้อมกันคือ **implementation ของ frontier เมื่อเปลี่ยนช่วง partition, cross-runtime byte incompatibility ที่ทดลองจากฟังก์ชัน IRIS จริง, การเปลี่ยนแปลงของ MCP revision 2026-07-28 และระดับการเข้าถึง/durability ของ local storage.** ประกบกับสามองค์ประกอบเดิม (Storage Lifecycle, IRIS Workflow Lifecycle, IRIS Adapter) โดยไม่สร้างองค์ประกอบใหม่หรือแก้ Production.

## 1. Distributed Data Network: จาก owner prefix สู่ coverage ของงานที่ขนานและเปลี่ยน partition

**หลักฐานใหม่จากซอร์ส:** ต่อจากความรู้ ResolvedTS/CheckpointTS ที่บทพร้อมกันอธิบายแล้ว [ซอร์ส TiFlow ที่ 4e37e157a4f8](https://github.com/pingcap/tiflow/blob/4e37e157a4f8/cdc/puller/frontier/frontier.go) แสดงว่า spanFrontier ใช้ skip list ร่วมกับ min heap: Frontier() อ่านค่าต่ำสุดของ spans ที่ติดตาม และ Forward() ปรับช่วงที่ map เมื่อ region split หรือ merge. แสดงว่าก่อนรวม frontier ต้องรู้ขอบเขต partition ที่กำลังครอบคลุม ไม่ได้เก็บตัวเลขสูงสุดเพียงค่าเดียว. [TiKV safe-ts ภาษาจีน](https://docs.pingcap.com/zh/tidb/stable/troubleshoot-stale-read/) เพิ่มความแตกต่างระหว่าง resolved-ts ของ leader กับ safe-ts ของ replica peer ที่ apply แล้ว; ที่อ่าน replica ได้ไม่จำเป็นต้องเท่ากับ upstream ล่าสุด. [CockroachDB changefeed messages](https://docs.cockroachlabs.com/docs/v25.4/changefeed-messages) ให้ resolved timestamp ต่อ sink partition และลำดับแรกต่อ key แต่ไม่รับประกันลำดับข้าม key; หลาย update ใน transaction อาจเหลือเพียง row version สุดท้าย. ไม่ถือ CDC ของ row เป็น business evidence ทุกเหตุการณ์.

**อนุมานที่ประกบ IRIS:** บทพร้อมกันอธิบาย scoped CK sequence/hash และ owner anchor ของ existing Gateway แล้ว. คำถามเพิ่มสำหรับ Parallel-at-Atom คือ หากขอบเขตงานที่ต้องประกอบเปลี่ยน (เช่น dependency set คนละ revision หรือ partition แตก/รวม) frontier ของชุดเดิมจะเป็นหลักฐานของชุดใหม่ไม่ได้โดยอัตโนมัติ. TiFlow แสดงกลไก track ช่วงที่เป็นสมาชิกจริงของ frontier; นำความเข้าใจนี้มาประเมิน coverage ของ dependency set ที่ owner อ้างอิงจริง. คนละ scope อาจมีโดเมน ID/sequence ต่างกัน จึงไม่คำนวณ min แบบ TiCDC ตรง ๆ หากไม่มีลำดับร่วมที่พิสูจน์แล้ว. คงผลที่ยืนยันแล้วของแต่ละ Atom แยกกัน (parallel coexistence), ประเมินเฉพาะ dependency ที่สัมพันธ์กับผลนั้น. การทดลองด้านล่างแสดงช่องว่างของหลาย scope ควบคู่กัน; ไม่ใช่การประกาศ field ใหม่หรือข้อกำหนดให้ติดตั้ง TiDB/CockroachDB, เปลี่ยน storage หรือสร้าง Gate ใหม่.

## 2. Evidence / API / language / CPU representation: bytes ไม่เท่ากับ JSON object

**หลักฐานซอร์ส IRIS ที่อ่านจริง ณ commit 69939a2**
- [iris_core_runtime/evidence.py:9–12](https://github.com/prasong-me/iris-core-runtime/blob/69939a220c9f960d4cfad5a6a733187aa2aed813/iris_core_runtime/evidence.py#L9-L12) ใช้ Python json.dumps(sort_keys=True, ensure_ascii=False, separators=(',',':')) ก่อน SHA-256.
- [iris_core_runtime/storage.py:59–92](https://github.com/prasong-me/iris-core-runtime/blob/69939a220c9f960d4cfad5a6a733187aa2aed813/iris_core_runtime/storage.py#L59-L92) คำนวณ evidence hash ด้วย canonical_json ก่อน insert payload เป็น JSONB. Gateway [stable()/sha256() บรรทัด 12–21](https://github.com/prasong-me/iris-core-runtime/blob/69939a220c9f960d4cfad5a6a733187aa2aed813/supabase/functions/iris-runtime-gateway/index.ts#L12-L21) สร้าง bytes จาก JavaScript JSON.stringify และการ sort key ของ JS; verifyLedger เรียกตัวนี้. 
- **แยก ledger กับ CK checkpoint:** [continuity_kernel/storage.py:56–76](https://github.com/prasong-me/iris-core-runtime/blob/69939a220c9f960d4cfad5a6a733187aa2aed813/continuity_kernel/storage.py#L56-L76) อธิบายโดยตรงว่า CK verification ใช้ canonicalization ภายใน PostgreSQL และ Python ตรวจ sequence/linkage/envelope แทนการ serialize JSONB numbers ซ้ำ. ดังนั้นข้อค้นพบต่อไปนี้เจาะ cross-runtime representation ของ evidence ledger ไม่กล่าวหา CK checkpoint chain ว่าล้มเหลว.

**CHATGPT-OBSERVED — ทดลองแยกจากซอร์สจริง**
ใช้ Python 3.12.16 และ Node 24.24.0 ในพื้นที่ชั่วคราว; ดึงเฉพาะฟังก์ชัน canonical_json จากบรรทัด 9–11 และ stable จากบรรทัด 12–17 ของไฟล์ที่อ้างด้านบนผ่าน connector. ใช้ Node stripTypeScriptTypes กับฟังก์ชัน TypeScript โดยไม่แก้เงื่อนไขในฟังก์ชัน. ส่ง json.dumps ของ fixture เดียวกันเข้า JSON.parse ฝั่ง Node และเทียบ bytes กับ SHA-256 ฝั่ง Python. ผลจริง exit 0:

| Fixture | Python bytes (ส่วนที่ต่าง) | TypeScript/Node bytes (ส่วนที่ต่าง) | SHA-256 ตรงกัน |
|---|---|---|---|
| ordinary_integer_thai: {"n":1,"message":"ไทย"} | {"message":"ไทย","n":1} | เหมือนกัน | YES |
| integral_float | {"n":1.0} | {"n":1} | NO |
| negative_zero | {"n":-0.0} | {"n":0} | NO |
| small_exponent | {"n":1e-07} | {"n":1e-7} | NO |
| unicode_key_order (U+E000 และ U+10000) | U+E000 ก่อน U+10000 | U+10000 ก่อน U+E000 | NO |
| large_integer | {"n":9007199254740993} | {"n":9007199254740992} | NO |

ตัวอย่างทำซ้ำโดยอ่านฟังก์ชันต้นฉบับตาม commit ข้างต้น ไม่ต้องเชื่อม DB:
```python
# py = evidence.py lines 9–11; ts = gateway index.ts lines 12–17
import json, hashlib, subprocess
from typing import Any
exec(py)
js = (
    "import {stripTypeScriptTypes} from 'node:module'; "
    "import fs from 'node:fs'; "
    "const stable=new Function(stripTypeScriptTypes("
    + json.dumps(ts)
    + ")+'; return stable')(); "
    "process.stdout.write(stable(JSON.parse(fs.readFileSync(0,'utf8'))));"
)
cases = [{"n":1,"message":"ไทย"}, {"n":1.0}, {"n":-0.0},
         {"n":1e-7}, {"\ue000":1,"\U00010000":2},
         {"n":9007199254740993}]
for obj in cases:
    a = canonical_json(obj)
    b = subprocess.run(["node","--input-type=module","-e",js],
        input=json.dumps(obj,ensure_ascii=False).encode(),
        capture_output=True,check=True).stdout
    print(a == b, hashlib.sha256(a).hexdigest() == hashlib.sha256(b).hexdigest())
```

นี่พิสูจน์ว่า implementation ทั้งสองไม่ได้ให้ byte representation เดียวกันสำหรับข้อมูลทุกชนิด ไม่ได้พิสูจน์ว่าข้อมูลจริงมีค่าเหล่านี้หรือเคยเกิด production error และไม่ได้ทดสอบเส้นทาง JSONB roundtrip. ไม่เปลี่ยนผลรันจริงที่ receipt/action digest เคยตรงกัน. จำนวนเต็มเกิน safe integer แสดงการสูญเสียความแม่นยำจริงจากการ parse ใน JS fixture ไม่ใช่เพียงรูปแบบตัวอักษร.

**กลไกภายนอกที่อธิบายและเปรียบเทียบ**
- [RFC 8785 JCS §3 และ Appendix B](https://www.rfc-editor.org/rfc/rfc8785.html#section-3): canonical form ระบุข้อตกลงของ number (IEEE 754/ECMAScript), property order ตาม UTF-16 code units, UTF-8 bytes, invalid Unicode และ I-JSON input. ค่า precision ที่ไม่สามารถรักษาได้ด้วย double มีทางเลือก encode เป็น string ตาม schema ที่ตกลง. เพียง sort key + ตัดช่องว่างไม่ทำให้สองภาษา interoperable โดยอัตโนมัติ. ไม่อ้างว่า stable() ปัจจุบันผ่าน JCS conformance ทุกกรณี.
- [DSSE protocol/source](https://github.com/secure-systems-lab/dsse/blob/master/protocol.md) และ [envelope definition](https://github.com/secure-systems-lab/dsse/blob/master/envelope.proto): อีกทางเลือกคือรับรอง bytes ต้นฉบับและชนิด payload ร่วมกัน แทน independent reserialization. เป็น complement ของ in-toto Statement ที่ Gemini เคยศึกษา ไม่ใช่ assertion ว่ามี signature authority หรือแหล่งข้อมูลถูกต้องจริง. 
- [RFC 9162 §2.1.3–4](https://www.rfc-editor.org/rfc/rfc9162.html#section-2.1.4): Merkle inclusion/consistency proofs เป็นตัวอย่างการพิสูจน์ membership และ append-only relationship ระหว่าง tree heads. ไม่พิสูจน์ความจริงของ payload หรือความครบของงานนอกขอบเขต log; ไม่เสนอเปลี่ยน hash chain เดิมเป็น Merkle tree.

**ข้อเสนอที่ประกบได้โดยไม่เปลี่ยนต้นฉบับ:** รักษา digest และวิธีอ่านหลักฐานเดิม; การตรวจข้าม Python/TypeScript/Swift ต้องระบุว่า verify bytes ที่ owner ออกให้ หรือ verify canonical representation ที่ทั้งสองฝ่ายใช้สัญญาเดียวกัน. JCS เป็นตัวเลือกสำหรับ contract ที่ต้องแลก JSON เชิงความหมายหลายภาษา ส่วน typed original bytes เหมาะกับกรณี evidence ต้องรักษา serialization ต้นฉบับ. ประโยชน์ต่างกันและควรพิจารณาจากข้อมูลจริงที่รองรับ. ไม่ rehash historical evidence, ไม่เปลี่ยน ID, ไม่กำหนด format/version ใหม่ใน Production; การสร้าง test vectors แบบ isolated เป็นการศึกษาที่ทำได้โดยไม่เสียค่าใช้จ่าย. การยืนยัน authority, artifact bytes และ coverage ยังเป็นงานของ independent Gate ตามโครงสร้างเดิม ไม่ใช่ผลจาก hash ตรงกันอย่างเดียว.

## 3. API/MCP และ event transport: protocol รุ่นใหม่เปลี่ยนขอบเขตความรับผิดชอบ

**หลักฐานใหม่ที่เปลี่ยนความเข้าใจจากบทพร้อมกัน:** บทนั้นอ่าน MCP 2025-11-25 ซึ่งมี optional SSE replay. [MCP specification 2026-07-28 changelog](https://modelcontextprotocol.io/specification/2026-07-28/changelog) ระบุการยกเลิก protocol-level session ใน Streamable HTTP และใช้ explicit server-minted handles หากต้องมี cross-call state; รุ่นนี้เลิก SSE stream resumability/Last-Event-ID และย้าย Tasks ไปเป็น extension โดยมี polling ผ่าน tasks/get. [Subscriptions](https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/subscriptions) กำหนด subscription stream กับ acknowledgment; [Python SDK subscriptions](https://py.sdk.modelcontextprotocol.io/v2/api/mcp/client/subscriptions/) ระบุไม่มี replay หรือ automatic re-listen และผู้ใช้ต้อง refetch หลังเปิด subscription ใหม่. นี่เป็นพฤติกรรมตาม revision ที่ระบุ ไม่ใช่หลักฐานว่า connector หรือ IRIS MCP ปัจจุบันใช้ revision นี้.

**ความเข้าใจที่เพิ่ม:** ก่อนหน้านี้ Gemini พบว่าการมี runtime ค้าง, background execution หรือ private networking ไม่ได้ทำให้ owner state ยั่งยืนเอง; ChatGPT มีหลักฐาน fresh runner readback. MCP revision นี้แสดงแนวทางที่สอดคล้องในระดับ protocol ว่า client/compute เปลี่ยนได้ โดยงานที่ต้องอ่านต่ออ้าง handle ใน application contract. Notification หรือ subscription ID มีหน้าที่ส่งสัญญาณ/ผูก stream ไม่ใช่ receipt ของผล, ไม่ใช่ state owner. การปิด stream ไม่ได้บอกว่า side effect ที่ commit ไปก่อนหน้านั้นไม่มีอยู่; สำรวจผลจาก owner ผ่าน existing Adapter/Route/Resume ก่อนตอบคำถามเรื่อง retry. ไม่อ้างว่าการย้าย revision หรือ tasks extension จำเป็นต่อ IRIS. ใช้ผลจริงของ owner ก่อนพิจารณาสร้าง endpoint ใด.

## 4. Native iOS / OS / hardware durability — เพิ่มจาก SwiftData history ของบทพร้อมกัน

- [Apple Core Data Persistent History](https://developer.apple.com/documentation/coredata/consuming-relevant-store-changes) แยก notification ที่ปลุกให้ UI สนใจการเปลี่ยนแปลงจากประวัติ transaction ใน local store; [NSPersistentHistoryToken](https://developer.apple.com/documentation/coredata/nspersistenthistorytoken) เก็บ bookmark ข้ามการเปิด app. [Query Generations](https://developer.apple.com/documentation/coredata/accessing-data-when-the-store-changes) ใช้ WAL เพื่อให้ view อ่าน snapshot คงที่จนเลือก advance generation. สิ่งเหล่านี้เป็น local projection/cache mechanism ไม่ใช่ source of truth ของ IRIS และ token ในเครื่องไม่ใช่หลักฐาน owner ล่าสุด. History ที่ purge ไปแล้วต้องพิจารณาฐานอ่านใหม่ ไม่ถือว่าข้อมูลไม่เปลี่ยน.
- [Apple FileProtectionType](https://developer.apple.com/documentation/foundation/fileprotectiontype/completeuntilfirstuserauthentication) แสดงว่าการเข้าถึง bytes ที่อยู่บน disk มีเงื่อนไข lock/boot; unavailable ไม่ได้หมายความว่า record ไม่เคย persist. ไม่ลดระดับ protection เพื่อให้ background task ทำงาน.
- [SQLite WAL §2.3](https://www.sqlite.org/wal.html#performance_considerations) ระบุความต่างระหว่าง FULL ที่ sync WAL เมื่อ commit กับ NORMAL ที่อาจสูญ durability หลัง power loss; การอ่านกลับที่สำเร็จใน process ปกติหรือข้าม process ไม่เท่ากับ power-cut test. กลไก storage OS/hardware, availability และ proof of application persistence ต้องแยกกัน. SQLite WAL เป็นกลไกของ physical database ไม่ใช่ append-only business evidence ledger ถาวร. ไม่มีการทดสอบ power cut, APFS หรือเครื่อง iOS ในรอบนี้.

**ข้อเสนอเชื่อมของเดิม:** บนมือถือ หากใช้ native projection ในอนาคต iOS APIs ที่มีอยู่ช่วยลดการอ่านซ้ำและแยก snapshot ของ UI จาก owner; หากเป็น static Pages/console เดิม direct readback แบบ bounded ของ Gateway มีข้อได้เปรียบว่าไม่ต้องตั้ง CDC cluster, background server หรือบริการเสียเงิน. Push/change notification เป็น optimization ตามความเหมาะสมเท่านั้น ไม่ใช่ requirement. Free tier quota, permitted routes และ native app ที่ deploy จริงยังไม่ได้ตรวจในรอบนี้ เพราะไม่มีการติดตั้ง/สมัครบริการ.

## 5. การทดลอง coverage แบบแยก (CHATGPT-OBSERVED)

Fixture บริสุทธิ์: owner ประกาศ head ต่อ scope A=3, B=2, C=1; ส่งข้อมูลแบบขนานและผิดลำดับโดยจงใจ. ไม่ใช้ production sequence, ไม่อ้างว่า IRIS ทุก ledger มี contiguous id (evidence ledger gateway ใช้ count/id/head ของ scope, CK checkpoint มี sequence ของตน). จำลองเฉพาะ logical contiguous stream ที่กำหนดไว้ใน fixture. กรณีแรก A เห็น 1 และ 3, B เห็น 2 สองครั้ง, C เห็น 1: max A ถึง head แต่ coverage A=1, B=0, C=1. หลังเติม A2/B1 พร้อม duplicate B2 และ foreign scope หนึ่งรายการ coverage ครบ 3/2/1. ผล stdout จริงใน run เดียวกับการทดสอบ bytes:
```text
PASS max received matches head but coverage incomplete {'A': 1, 'B': 0, 'C': 1}
PASS independent gaps filled; duplicate/foreign event cannot add coverage {'A': 3, 'B': 2, 'C': 1}
```
โค้ด fixture ที่รัน:
```python
expected={"A":3,"B":2,"C":1}
seen={k:set() for k in expected}
def accept(scope, seq):
    if scope in expected and 1 <= seq <= expected[scope]:
        seen[scope].add(seq)
def prefix(scope):
    end=0
    while end+1 in seen[scope]:
        end+=1
    return end
def done():
    return all(prefix(s)==head for s,head in expected.items())
for p in [("A",1),("A",3),("B",2),("B",2),("C",1)]:
    accept(*p)
assert max(seen["A"])==3 and prefix("A")==1 and prefix("B")==0 and not done()
for p in [("A",2),("B",1),("B",2),("foreign",1)]:
    accept(*p)
assert done() and set(seen)==set(expected)
```
ตัวอย่างนี้ตรวจเฉพาะ coverage ของ sequence ตาม fixture ไม่ใช่ proof ของ cryptographic integrity, expected dependency correctness หรือ distributed concurrency. เป็นการสาธิตว่าการประสาน Atom อิสระไม่จำเป็นต้องบังคับ execute ทีละ Node; ประเมินความครบของ dependency จากผลที่รับและอ้างอิงได้จริงแยกจาก execution order.

## 6. การประกบกับส่วนเดิมและผลต่อการตัดสินใจ

| ส่วนเดิม / ช่วงข้อมูล | ความรู้ใหม่และผลที่มี |
|---|---|
| Storage Lifecycle / canonical owner | Existing scoped readback anchor แยก snapshot ที่ต้องตรวจจาก latest, ส่วน physical durability และ file accessibility มีเงื่อนไขต่างกัน. รักษา append-only และ owner เดิม. |
| IRIS Workflow Lifecycle / Parallel-at-Atom | การรวมผลตาม dependency coverage แยกจากความคืบหน้าของแต่ละ Node; frontier อย่างง่ายเหมาะเฉพาะลำดับร่วมที่พิสูจน์แล้ว. |
| Existing independent Gate | ต้องเข้าใจว่า byte identity, artifact existence, coverage และ authority เป็นข้ออ้างคนละชนิด. การทดลองพบ cross-language serialization mismatch จริง แต่ยังไม่ทราบ production impact. |
| IRIS Adapter / API/MCP | Explicit application handle/receipt, refetch หลัง reconnect; protocol/session/notification ไม่เก็บสถานะหลักแทน owner. |
| Existing delivery / iOS surface | UI projection อาจอยู่คนละ generation; ใช้ owner anchor/readback ตามข้อมูลที่ได้รับจริง, APP availability ไม่ใช่ proof of absence. |

การเปรียบเทียบกลไก: การอ่านผ่าน Gateway ที่มีอยู่เหมาะกับ on-demand และ iOS ที่หลุดการเชื่อมต่อได้ โดยไม่ต้องติดตั้ง stream infrastructure; changefeed/watermark เหมาะกับ high-throughput replication เมื่อมีหลักฐานความต้องการ และมีภาระ retained WAL/sink/permissions; typed bytes รักษาต้นฉบับ ส่วน canonical JSON มีประโยชน์เมื่อหลาย runtime ต้องคำนวณความหมายเดียวกัน. ทั้งหมดเป็น PROPOSAL ตามหน้าที่และสัญญาข้อมูล ไม่ใช่การอนุมัติเพิ่มองค์ประกอบ/ข้อจำกัดใหม่.

**UNKNOWN:** การเกิด serialization mismatch ในข้อมูลจริงและ JSONB roundtrip, dependency membership/coverage ของงานจริงหลาย scope, contract ของ MCP revision ที่ deploy, ความทนทานต่อไฟดับของอุปกรณ์จริง, native iOS actual readback และ verification ที่เป็นอิสระจริง. ไม่ซื้อ ไม่ deploy ไม่แก้ source/Production ไม่ย้าย owner และไม่เผยแพร่ค่าลับ. ผลทดลองเป็น fixture ในพื้นที่แยกเท่านั้น. รอบถัดไปอ่านหน้านี้ร่วมกับผล Gemini เมื่อมีหลักฐานใหม่; เปิดค้นกลไกอื่นจากภายนอกโดยไม่วนพิสูจน์ประเด็นที่มีหลักฐานแล้ว.
