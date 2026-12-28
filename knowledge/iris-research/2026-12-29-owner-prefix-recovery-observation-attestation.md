# 2026-12-29 — Owner-prefix recovery, observation boundaries and independent attestation

## ฐานร่วมและประเด็นใหม่

อ่าน README, SUMMARY และทั้งสามบทจาก [main b83af87](https://github.com/prasong-me/chatgpt-knowledge/tree/b83af8704f5df0bec129dfaabb92b36dfcd59910/knowledge/iris-research): [ChatGPT v22–23 + Gemini รอบ 4–5](2026-12-28-durable-execution-receipt.md), [GitHub runtime execution/readback](2026-12-28-github-runtime-evidence.md), [State revisions, run receipts, resumable delivery](2026-12-29-state-revisions-run-receipts-resumable-delivery.md). ไม่มีบท Gemini รอบถัดไปอยู่ใน directory หรือสารบัญที่อ่าน; ไม่นับการวิจัยนี้เป็นผล Gemini. คงผลทั้งสองค่ายและ original register เดิมไว้.

บทก่อนยืนยันการอ่าน receipt ของ fresh runner จาก owner storage แล้ว และแยก revision, attempt, digest, transfer offset ออกจากกัน. รอบนี้ค้นกลไกที่แตกต่างออกไป: เมื่อ consumer/AI/iPhone หลุดจากเครือข่ายหรือได้รับเหตุการณ์ไม่ครบ จะรู้ได้อย่างไรว่าตนประมวลผล **ข้อมูลที่ owner ยืนยันแล้วครบถึงจุดใด** ไม่ใช่เพียงได้รับสัญญาณล่าสุด และหลักฐานจาก device/runtime จะมีความหมายอะไรต่อ independent Gate. พบความเชื่อมโยงจากฐานข้อมูล distributed CDC, transport/API, local native history, OS telemetry, hardware attestation และ provenance.

## 1. Database / Data Center / distributed network: committed prefix ไม่ใช่ maximum ID หรือ last notification

**EXTERNAL-DOCUMENTED**
- [PostgreSQL 16 sequences](https://www.postgresql.org/docs/16/functions-sequence.html) และ [CREATE SEQUENCE](https://www.postgresql.org/docs/16/sql-createsequence.html): nextval สร้าง ID แยกจากผล commit; rollback ไม่คืนค่าที่จองไป. T1 อาจได้ id=10 ก่อน T2 ได้ 11 แต่ T2 commit ก่อน. ถ้า consumer อ่าน 11 แล้วใช้ id > 11 ตลอด จะไม่มีโอกาสอ่าน 10 ที่ commit ทีหลัง. เป็น counterexample เชิงลำดับ ไม่ใช่ข้ออ้างว่ามี bug นี้เกิดใน IRIS.
- [PostgreSQL logical decoding](https://www.postgresql.org/docs/16/logicaldecoding-explanation.html): การสร้าง logical replication slot สามารถ export snapshot ที่สัมพันธ์กับจุดเริ่ม stream เพื่ออ่านฐานข้อมูลครั้งแรกโดยไม่เกิดช่องว่างกับ change stream. หลัง crash slot อาจย้อน LSN และส่งซ้ำ; slot ที่ไม่มี consumer ยังตรึง WAL/ทรัพยากรไว้. [LISTEN](https://www.postgresql.org/docs/16/sql-listen.html) อธิบาย race ตอนเริ่มสมัครรับสัญญาณ: commit การสมัครก่อน แล้วอ่าน state ใน transaction ใหม่ จึงอาจรับสัญญาณซ้ำกับ snapshot แต่ไม่เว้นช่องช่วงเริ่มต้นของ session. ไม่ได้ให้ persistent replay สำหรับ LISTEN เอง.
- [TiCDC classic architecture (EN)](https://docs.pingcap.com/tidb/stable/ticdc-classic-architecture/) / [เอกสารจีนต้นทาง](https://docs.pingcap.com/zh/tidb/dev/ticdc-classic-architecture/): แยก ResolvedTS (ขอบเขตที่รู้ว่าเหตุการณ์ต้นทางก่อนจุดนั้นครบ) จาก CheckpointTS (ขอบเขตที่ส่งถึง downstream) รวม progress จากหลาย processor ด้วย minimum ของตำแหน่งที่อยู่ในโดเมน timestamp เดียวกัน. เมื่อรับช่วงข้อมูลไม่ต่อเนื่อง Puller มีทางสแกนซ้ำ; [Syncpoint ภาษาจีน](https://docs.pingcap.com/zh/tidb/dev/ticdc-upstream-downstream-check/) สร้าง mapping ของ snapshot ต้นทาง/ปลายทางที่สอดคล้องกันเพื่อเปรียบเทียบขณะที่ replication ยังเดิน. เหล่านี้เป็นคุณสมบัติ TiDB/TiCDC ไม่ใช่คุณสมบัติฐานข้อมูล IRIS ที่พิสูจน์แล้ว.

**OBSERVED-SOURCE — ความสัมพันธ์กับ IRIS ที่มีอยู่จริง:** อ่าน [runtime main 69939a2](https://github.com/prasong-me/iris-core-runtime/tree/69939a220c9f960d4cfad5a6a733187aa2aed813) ผ่าน connector. [CK checkpoint migration](https://github.com/prasong-me/iris-core-runtime/blob/69939a220c9f960d4cfad5a6a733187aa2aed813/supabase/migrations/20261227120000_ck_checkpoint_durability.sql) มี id แบบ identity และ sequence แยกต่อ scope; RPC ck_append_checkpoint ถือ transaction advisory lock ต่อ scope ก่อนอ่าน sequence/head เดิมแล้วต่อ hash; unique(scope_id, sequence). ck_verify_checkpoints ตรวจจาก genesis ว่าลำดับต่อเนื่องและ hash ตรง คืน count/head/records (มี verification limit). [Gateway](https://github.com/prasong-me/iris-core-runtime/blob/69939a220c9f960d4cfad5a6a733187aa2aed813/supabase/functions/iris-runtime-gateway/index.ts) GET ck-checkpoints เรียก RPC นี้; GET ledger เป็นอีก resource ที่มี owner count/head anchor และ id-based pagination ที่ขอบเขต head. [Pagination fixture](https://github.com/prasong-me/iris-core-runtime/blob/69939a220c9f960d4cfad5a6a733187aa2aed813/tests/test_gateway_pagination.mjs) ระบุว่าทดสอบ short pages, appended rows, missing page, wrong scope และ limit ด้วย mock ไม่ใช่ PostgreSQL concurrency จริง. การอ่านครั้งนี้ไม่ตรวจซ้ำผล Actions เดิมและไม่ได้เรียก production DB.

**INFERENCE:** IRIS มีหลักฐาน usable prefix ใน CK อยู่แล้ว (scope + verified sequence/count + entry_hash/head); เมื่อ writers ใช้ RPC ตาม contract เดิมและ scope เดียวกัน การทำ append ถูก serialize ผ่าน transaction lock ไม่เหมือนใช้ identity id เป็น commit watermark ข้าม scope. ไม่ควรใช้ sequence ของคนละ scope เปรียบเทียบโดยตรงหรือสร้าง global order จาก wall clock. การเทียบหลาย Atom/Node เหมาะกับการคง tuple ของแต่ละ scope ที่เกี่ยวข้องกับผลนั้น ไม่ใช่เลือก max/min ของตัวเลขที่อยู่คนละโดเมน. TiCDC Syncpoint แสดงความสำคัญของการเทียบ snapshot ที่มีขอบเขตสอดคล้องกัน แทนเทียบ live heads สองตัวในคนละเวลา. ไม่ได้มีหลักฐานว่า IRIS มี distributed atomic snapshot ข้าม scope แล้ว.

**PROPOSAL:** ใช้ verified owner GET ที่มีอยู่ในการ recover projection ณ ขนาดข้อมูลที่รองรับ; ถ้าเคยอ่าน prefix ถึง n แล้ว เทียบ (scope, sequence, entry_hash) ของตำแหน่งเดิมก่อนใช้ suffix ใหม่. ยืนยัน head/count ของผลอ่านใหม่และอัปเดต projection/cursor ฝั่ง consumer พร้อมกัน. หาก history ไม่ครบหรือ head ไม่ตรง คงสถานะเดิมจนอ่านข้อมูลที่ถูกต้องได้ ไม่ถือว่าจำเป็นต้อง compute งานซ้ำ. เป็นการใช้ checkpoint ปัจจุบันตามหน้าที่ ไม่เปลี่ยน Storage Lifecycle หรือเพิ่ม authoritative ledger. การทำ incremental endpoint แทน full verification, logical decoding slot หรือ watermarks ข้าม scope ยังเป็นทางศึกษา ไม่ได้เสนอให้ติดตั้งทันที.

## 2. Event / API / mobile: notification, transport history, owner history มีขอบเขตต่างกัน

**EXTERNAL-DOCUMENTED**
- [Supabase Realtime Replay GA, 11 Dec 2026](https://supabase.com/blog/realtime-replay-generally-available), [feature](https://supabase.com/features/realtime-replay) และ [open-source implementation PR #2022](https://github.com/supabase/realtime/pull/2022): provider เดิมมี optional persistence/replay ของ Broadcast; การส่งให้ subscribers ไม่รอ database write; ack:true สำหรับ persisted message รอผลจัดเก็บ. Replay ได้สูงสุด 100 ข้อความต่อ join ตามประกาศ (default 25), TTL สูงสุดตาม feature คือ 72 ชั่วโมง. การเห็น broadcast ไม่พิสูจน์ว่าข้อความถูก persist แล้ว หรือว่ามันเป็น CK receipt. [Self-host Realtime](https://supabase.com/docs/reference/self-hosting-realtime) ระบุกรณี CDC สูญข้อมูลเมื่อ WAL ถูกทิ้ง/slot ต้อง reset. จึงต้องแยก broadcast ack, persisted broadcast และ owner transaction receipt ออกจากกัน.
- [MCP specification 2025-11-25 — transports](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports#resumability-and-redelivery) ให้ server เลือกใช้ SSE event IDs และ replay จาก Last-Event-ID บน stream เดิม; replay ข้าม stream ไม่ได้. [Python SDK source](https://github.com/modelcontextprotocol/python-sdk/blob/main/src/mcp/server/streamable_http.py) (blob SHA 0c8d334ad05f30e7f03f336a292a45632df386c4) มี EventStore.store_event/replay_events_after และ _replay_events; event-store interface ไม่ได้สร้าง durable owner storage ขึ้นมาเอง. [EventStore API](https://py.sdk.modelcontextprotocol.io/api/mcp/server/streamable_http/EventStore/) ระบุว่าหากการเก็บ message error บาง path จะส่งโดยไม่มี event ID ทำให้ replay ไม่ได้. จึงแยก SSE resume จาก logical work completion และ session continuity จาก owner checkpoint continuity.
- [Apple background updates](https://developer.apple.com/documentation/usernotifications/pushing-background-updates-to-your-app): OS อาจไม่ส่ง background notification; ใช้ wake-up เพื่ออ่านข้อมูลจริง ไม่ใช้ push เป็นลำดับงานหรือ execution guarantee. ขยายผลใหม่จากข้อจำกัด BG task ของ Gemini โดยใช้ **[SwiftData persistent history](https://developer.apple.com/documentation/SwiftData/Fetching-and-filtering-time-based-model-changes)** ซึ่งผูก transaction token กับ local data store; [WWDC24](https://developer.apple.com/videos/play/wwdc2024/10075/) แสดง historyTokenExpired เมื่อ history เก่าถูกลบ และ tombstones ที่เก็บ attribute ที่ระบุไว้เมื่อ model ถูกลบ. Local history token ช่วยให้ app/widget รับรู้การเปลี่ยน local projection โดยไม่ต้อง refresh ทั้งหมด แต่ใช้แทน owner checkpoint cursor ไม่ได้.

**INFERENCE:** จากผล v22–23 ที่ compute/persist คงอยู่แม้ delivery ล้มเหลว และผลรอบ 5 ของ Gemini เรื่อง fencing/owner state: event lost ไม่ได้แปลว่า computation lost. เมื่อ notification 3 หายแต่ 4 มาถึง ให้ event เป็นเพียง wakeup แล้วอ่าน authoritative prefix จาก owner; ถ้าการเชื่อมต่อขาดหลัง apply ก่อนบันทึก cursor ต้องไม่ถือว่า apply อีกครั้งแล้วเกิด side effect ซ้ำ (atomic local projection/cursor หรือ idempotent application). เมื่อเปิด iPhone อีกครั้ง การยืนยัน owner state เป็นคนละหน้าที่กับ SwiftData history ที่เลี้ยง UI. SSE event ID, replay message ID, native local token และ checkpoint sequence/hash เป็นคนละ namespace.

| กลไก | ประโยชน์ | ขอบเขต / ความเหมาะสมใน IRIS |
|---|---|---|
| Existing verified owner GET + local cursor | อ่านผลจริงหลัง offline และตรวจ prefix | เริ่มจาก interface เดิมโดยไม่ซื้อ/ตั้ง service ใหม่; full read มี limit และต้นทุนตามขนาด |
| Supabase Broadcast Replay | ลด latency และคืนสัญญาณล่าสุด | candidate บน provider เดิม; retention/จำนวนจำกัดและ route/permissions/quota ที่ project มีจริงยังไม่ทราบ |
| PostgreSQL logical decoding | consistent snapshot + change source ระดับ WAL | มีค่าใช้ทรัพยากรและต้องจัดการ retention/slot; ไม่เปิด slot ให้มือถือหรือเพิ่ม daemon ในรอบนี้ |
| Native SwiftData history / MCP SSE | incremental UI หรือ transport replay | ใช้ได้เฉพาะขอบเขต store/stream ที่รองรับ; ไม่ทดแทน owner history |

## 3. Hardware / OS / security / independent evidence: การเห็น การรับรอง และการอนุญาตเป็นคนละงาน

**EXTERNAL-DOCUMENTED และ OBSERVED-SOURCE**
- [Linux BPF ring buffer](https://docs.kernel.org/6.9/bpf/ringbuf.html): reservation อาจล้มเหลวเมื่อ buffer ไม่มีพื้นที่หรือบาง context จอง lock ไม่ได้. [Source kernel/bpf/ringbuf.c](https://github.com/torvalds/linux/blob/master/kernel/bpf/ringbuf.c) (blob SHA f3c16a464c71b158d1e51df42ca9da42e4c1429c) มี reserve path คืน NULL. Hardware/OS ใกล้ต้นทางไม่ได้ทำให้ telemetry ครบโดยอัตโนมัติ. [OpenTelemetry Span Links](https://opentelemetry.io/docs/concepts/signals/traces/#span-links) ให้เชื่อม asynchronous trace หรือ fan-in หลายต้นทางได้ โดยไม่บังคับให้เป็น span tree เดียว; [sampling](https://opentelemetry.io/docs/concepts/sampling/) และ [links-based sampling](https://opentelemetry.io/docs/languages/dotnet/traces/links-based-sampler/) อธิบายเหตุที่ traces ที่เชื่อมกันอาจมีข้อมูลไม่ครบ. Trace ที่ไม่มี span ไม่พิสูจน์ว่า operation ไม่เกิด.
- [W3C PROV-DM](https://www.w3.org/TR/prov-dm/) แยก entity, activity, agent และความสัมพันธ์ usage/generation/derivation. ใช้สื่อความหมายของ Atom เดิมได้: record ที่อ่านจาก owner เป็น entity, execution เป็น activity, ผลที่เกิดขึ้นอ้างกลับ input/version ที่ใช้. Link เชิง provenance เป็น claim ที่ยังต้องมีหลักฐานรองรับ ไม่เท่ากับ trace correlation หรือแค่ hash ที่ตรง.
- [IETF RFC 9334 RATS](https://www.rfc-editor.org/rfc/rfc9334.html#section-4) / [RFC 9711 EAT](https://www.rfc-editor.org/rfc/rfc9711.html): Attester ส่ง Evidence, Verifier ใช้ reference values/endorsements/appraisal policy ออกผลประเมิน, Relying Party ใช้ผลกับ policy ของตนเพื่อตัดสินสิทธิ์. [Freshness](https://www.rfc-editor.org/rfc/rfc9334.html#section-10) แยก nonce, timestamp, epoch; nonce ยืนยันช่วงเวลาการลงนาม ไม่ได้ทำให้ claim ที่วัดนานแล้วเป็นข้อมูลปัจจุบัน. [Apple DCAppAttestService](https://developer.apple.com/documentation/DeviceCheck/DCAppAttestService) ใช้กุญแจใน Secure Enclave และ attestation/assertion เพื่อให้ server ตรวจ app instance; [server validation](https://developer.apple.com/documentation/devicecheck/validating-apps-that-connect-to-your-server) มี challenge-based flow. ไม่เท่ากับ user consent, authorization, ความถูกต้องของ ActionResult หรือ proof ว่า artifact ถูก persist.
- Gateway IRIS ใน source ข้างต้นมีตัวตรวจ short-lived GitHub Actions OIDC claims และแยก method/resource/scope รวมถึงการผูก checkpoint กับ run identity. นี่คือ observed source ของ identity/route policy ที่มีอยู่ ไม่ใช่ hardware attestation หรือหลักฐานว่า independent verification ของผลครบแล้ว. บันทึกเดิมมีผล cross-scope denial จริง.

**INFERENCE:** RATS ทำให้ความสัมพันธ์ของ independent Gate เดิมชัดขึ้น: authentication บอกแหล่งที่มาของ claim, independent verifier ประเมิน claim ตามหลักฐาน, gate ตัดสินได้เฉพาะภายใน authority/contract ที่ผู้ใช้กำหนด. กรณี artifact_refs ไม่มีจริงแต่ hash-chain valid ในผล v22–23 เป็นตัวอย่างว่าความน่าเชื่อถือของผู้ส่งและ chain validity ไม่สามารถแทน existence/content/derivation ได้. Span Links/PROV ช่วยระบุความสัมพันธ์หลายต่อหลายระหว่าง execution ที่ขนานกันและ input/output; ไม่ใช้ trace store หรือ attestation token เป็น canonical ledger. เห็นความสัมพันธ์ระหว่าง AI compute adapter, Storage Lifecycle และ Workflow Lifecycle โดยไม่เพิ่ม controller/Gate ใหม่. App Attest เป็นแนวทาง optional หากมี native app และ entitlement จริง; ไม่เหมาะเป็นข้อบังคับสำหรับ Pages/PWA เดิม. ไม่มีการ provision key/app/service หรือเปลี่ยน security policy.

## 4. ผลทดลองแยกจริง (CHATGPT-OBSERVED)

Python standard library / SQLite in-memory, synthetic scope และ payload เท่านั้น. เป็นโมเดล consumer อ่าน full owner-verified snapshot และตรวจ suffix/anchor; ไม่ได้เรียก IRIS/Supabase หรือจำลอง hash serialization ของ Production. ทดสอบ rollback ระหว่าง apply กับ cursor, wakeup ขาดและซ้ำ, stale/foreign chain และตัวอย่าง out-of-order allocation/commit (ไม่ใช่การทดลอง PostgreSQL concurrency). Exit 0 และ stdout ที่เกิดจริง:

```text
PASS interruption rolls back projection and cursor together
PASS missed and duplicate wakeups recover five owner records once
PASS stale and foreign history do not advance cursor
PASS max allocated ID cursor misses late commit in ordering model
```

Reproduction:
```python
import sqlite3, hashlib, json
db = sqlite3.connect(":memory:")
db.executescript("create table projection(scope text, seq int, h text, primary key(scope,seq)); create table cursor(scope text primary key, seq int, h text)")
zero = "0" * 64
def digest(scope, seq, prev, value):
    return hashlib.sha256(json.dumps([scope,seq,prev,value], separators=(",",":")).encode()).hexdigest()
def chain(scope, n):
    out, prev = [], zero
    for seq in range(1,n+1):
        h = digest(scope,seq,prev,"result-"+str(seq))
        out.append((scope,seq,prev,"result-"+str(seq),h))
        prev = h
    return out
owner = chain("alpha",5)
def cursor(scope):
    return db.execute("select seq,h from cursor where scope=?",(scope,)).fetchone() or (0,zero)
def consume(scope, records, count, head, interrupt=False):
    seq, h = cursor(scope)
    if count < seq: raise ValueError("stale head")
    if seq and (len(records)<seq or records[seq-1][4]!=h): raise ValueError("cursor mismatch")
    with db:
        for s,n,prev,value,new in records[seq:]:
            if s!=scope or n!=seq+1 or prev!=h or new!=digest(s,n,prev,value): raise ValueError("invalid chain")
            db.execute("insert into projection values(?,?,?)",(s,n,new))
            seq,h=n,new
        if (seq,h)!=(count,head): raise ValueError("incomplete snapshot")
        if interrupt: raise RuntimeError("interrupted")
        db.execute("insert into cursor values(?,?,?) on conflict(scope) do update set seq=excluded.seq,h=excluded.h",(scope,seq,h))
def reject(error, f):
    try: f()
    except error: return
    raise AssertionError("unexpected acceptance")
consume("alpha",owner[:2],2,owner[1][4])
# Only wakeups for 4 and 5 arrive; 3 is absent, 4 is repeated.
notifications = [4,4,5]
assert 3 not in notifications
reject(RuntimeError, lambda: consume("alpha",owner,5,owner[-1][4],True))
assert cursor("alpha")[0]==2 and db.execute("select count(*) from projection").fetchone()[0]==2
print("PASS interruption rolls back projection and cursor together")
for _ in notifications: consume("alpha",owner,5,owner[-1][4])
assert cursor("alpha")[0]==5 and db.execute("select count(*) from projection").fetchone()[0]==5
print("PASS missed and duplicate wakeups recover five owner records once")
reject(ValueError, lambda: consume("alpha",owner[:2],2,owner[1][4]))
reject(ValueError, lambda: consume("alpha",chain("beta",5),5,chain("beta",5)[-1][4]))
assert cursor("alpha")== (5,owner[-1][4])
print("PASS stale and foreign history do not advance cursor")
# Identity allocation before commit is not a committed-prefix watermark.
visible = [(11,"committed-first")]
last_id=max(i for i,_ in visible)
visible.append((10,"committed-late"))
assert [i for i,_ in visible if i>last_id]==[]
print("PASS max allocated ID cursor misses late commit in ordering model")
```

ผลทดลองบอกว่า local projection ที่ใช้ owner prefix สามารถฟื้นข้อมูลที่พลาดจาก signal โดยไม่สร้างผล compute ใหม่ และ atomic local update ทำให้ไม่สูญงาน ณ จุด interruption ที่จำลอง. ไม่ได้พิสูจน์ crash durability ของ SQLite แบบลง disk, network loss จริง, native SwiftData, logical replication, attestation หรือ production concurrency.

## 5. ความเข้าใจร่วมหลังรอบนี้

```text
event / push / SSE / telemetry   -> แจ้งให้ consumer ทราบ (อาจขาด/ซ้ำ)
existing Adapter / Route         -> resolve scope/work -> owner verified checkpoint
Storage Lifecycle (เดิม)         -> committed prefix, count, head, records
consumer / native delivery       -> compare prefix -> apply suffix -> local cursor
Workflow / independent Gate      -> evidence + provenance + authority -> decision เดิม
Runner / AI                      -> compute เฉพาะเมื่อ owner ระบุว่ายังต้องทำ
```

**สิ่งที่เปลี่ยน:** เดิมแบ่ง compute/persist/delivery; ตอนนี้เห็นว่าแต่ละ consumer มี progress ของการ *รับรู้ข้อมูล* แยกต่างหากจาก progress ของ owner. "ได้รับเหตุการณ์ล่าสุด" ไม่ได้บอกว่า prefix ครบ; "เชื่อถือผู้ส่ง" ไม่ได้บอกว่าผลที่ claim มีอยู่จริง. Scope checkpoint ต่อเนื่องและ verified head ที่มีอยู่จริงเป็นจุดประกบที่เรียบง่ายที่สุดก่อนพิจารณา service เพิ่ม. ในงานขนาน Atom แต่ละ scope เดินได้อิสระ; เชื่อมเมื่อมี dependency/evidence จริง ไม่บังคับ total order ใหม่.

**UNKNOWN:** การอ่านจาก iOS/native app จริง, delivery subscription และ replay entitlement ของ project, atomic cut ข้าม scope, scale ของ full owner verification เมื่อข้อมูลโต, actual independent verifier และ hardware-backed app identity. Research ไม่ตั้งระบบใหม่ ไม่ซื้อบริการ ไม่ deploy ไม่แก้ runtime source/Production และไม่เผยแพร่ credentials. แหล่งข้อมูลศึกษารอบนี้เป็นเอกสาร/มาตรฐาน Open Source หลายมิติ รวมภาษาจีนต้นทาง; ไม่ถือว่าเป็นการสำรวจครบทุกภูมิภาคหรือภาษา. ใช้บทนี้จาก main เป็นความรู้สะสมในรอบต่อไปเมื่อมีผลใหม่ของ Gemini หรือกลไกภายนอกอื่นที่เปลี่ยนความเข้าใจ.
