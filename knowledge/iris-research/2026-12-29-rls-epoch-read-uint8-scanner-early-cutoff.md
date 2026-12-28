# 2026-12-29 — Single-trip RLS epoch read, strict Uint8Array scanner and early-cutoff projection atoms

ต่อยอด [รอบ 10 — ACL epochs, raw JSON scanner and delta graph](2026-12-29-acl-epochs-js-raw-scanner-delta-graph.md). แหล่ง: ผลวิจัย Gemini รอบ 11 ที่อ่านจริง 29 ธ.ค. 2026. ผลการรันด้านล่างเป็น GEMINI-REPORTED SANDBOX EXECUTION; ไม่ได้รันซ้ำหรือ deploy. SQL เป็นข้อเสนอ.

## 1. Policy decision และ scoped revision ใน read เดียว

ตัวอย่างของ Gemini (ปรับรูป SQL จากเนื้อหาที่ได้รับ) ใช้ snapshot ของ SQL function เดียวรวม allowed, epoch, fresh; ไม่ให้ client แก้ตัวนับ ไม่เปลี่ยน authority เดิม.

~~~sql
CREATE OR REPLACE FUNCTION private.check_scope_access_with_epoch(
  p_scope_id text, p_required_epoch bigint
)
RETURNS TABLE (scope_id text, acl_epoch bigint, allowed boolean, fresh boolean)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = ''
AS $$
  SELECT p_scope_id, COALESCE(e.acl_epoch, 0),
    EXISTS (
      SELECT 1 FROM public.scope_members m
      WHERE m.scope_id = p_scope_id
        AND m.subject_id = (SELECT auth.uid()::text)
        AND m.revoked_at IS NULL
    ),
    COALESCE(e.acl_epoch, 0) >= p_required_epoch
  FROM (SELECT p_scope_id AS scope_id) req
  LEFT JOIN public.scope_acl_epochs e ON e.scope_id = req.scope_id;
$$;
REVOKE ALL ON FUNCTION private.check_scope_access_with_epoch(text,bigint) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION private.check_scope_access_with_epoch(text,bigint)
  TO authenticated, service_role;
~~~

ข้อเสนอ ไม่ใช่ migration ที่ใช้งานแล้ว. ต้องประกบ owner/policy จริง: SECURITY DEFINER รันด้วยสิทธิ์เจ้าของ function จึงอาจไม่ผ่าน RLS แบบ caller; membership predicate ตัวอย่างยังไม่ยืนยันว่าเท่ากับ policy เดิม. ไม่ให้ freshness แทน authorization; ต้อง allowed และ fresh พร้อมกัน และพิจารณา missing scope / invalid required epoch / การเผย epoch แก่ผู้ไม่มีสิทธิ์. วิธี one snapshot ไม่ได้หมายถึงรับประกันสิทธิ์หลัง transaction สิ้นสุด. ใช้ predicate จริงและ role ตาม deployment ไม่สร้าง approval ใหม่ของงานวิจัย.

## 2. Strict byte-path ก่อน JSON canonicalization

Gemini รายงาน Node.js v18.20.4: ขยายตัวตรวจ duplicate ของรอบ 10 เป็น Uint8Array, fatal UTF-8 decode, explicit BOM rejection, ตรวจ escaped surrogate ทุก string token. คง NFC/NFD แยกกัน. โค้ดที่แสดงเป็นส่วนต่อขยาย; ยังต้องประกอบกับ state machine รอบ 10 และ full JSON syntax validation.

~~~js
const utf8Fatal = new TextDecoder("utf-8",{fatal:true,ignoreBOM:true});

function hasUnpairedEscapedSurrogate(rawStr) {
  let i=0;
  const n=rawStr.length;
  while(i<n) {
    const c=rawStr.charCodeAt(i);
    if(c===92) {
      if(rawStr.charCodeAt(i+1)===117 && i+5<n) {
        const unit=parseInt(rawStr.slice(i+2,i+6),16);
        if(unit>=0xD800 && unit<=0xDBFF) {
          if(rawStr.charCodeAt(i+6)===92 &&
             rawStr.charCodeAt(i+7)===117 && i+11<n) {
            const low=parseInt(rawStr.slice(i+8,i+12),16);
            if(low>=0xDC00 && low<=0xDFFF) {i+=12;continue;}
          }
          return true;
        }
        if(unit>=0xDC00 && unit<=0xDFFF) return true;
        i+=6;continue;
      }
      i+=2;continue;
    }
    i++;
  }
  return false;
}
export function assertStrictJcsInputBytes(bytes) {
  if(!(bytes instanceof Uint8Array)) throw new TypeError("Expected Uint8Array");
  if(bytes.length>=3 && bytes[0]===0xEF && bytes[1]===0xBB && bytes[2]===0xBF)
    throw new Error("UTF-8 BOM rejected");
  const raw=utf8Fatal.decode(bytes);
  // ต่อ state machine รอบ 10 และเรียก hasUnpairedEscapedSurrogate(tok)
  // ทุก string token ทั้ง key และ value ก่อน canonicalization.
  return raw;
}
~~~

ตัวอย่างนี้ยังไม่รวม state machine ใน function เดียว; fatal decode ไม่ได้ปฏิเสธ BOM โดยตัวเอง จึงมี explicit check และต้องตรวจ syntax/full hex escape ด้วย parser. ผลทดลองที่ Gemini รายงานเป็นของ byte path ที่ประกอบจริง ไม่ใช่การรับรองว่า snippet ข้างต้นครบ.

| Fixture | ผล reported |
|---|---|
| EF BB BF 7B 7D (BOM) | REJECT |
| 7B 22 FF 22 3A 31 7D (malformed byte) | REJECT |
| {"\uD800":1} | REJECT |
| {"a":"\uDC00"} | REJECT |
| {"\uD83D\uDE00":"ok"} | ACCEPT |
| {"é":1,"e\u0301":2} | ACCEPT |
| {"k":1,"\u006b":2} | REJECT |

7/7 ตรงคาดหมาย. ค่าเฉลี่ย 5 รอบที่รายงาน:
- 85,791 bytes / 1000 objects: 9.06 ms (เทียบกับ 6.28 ms รอบ 10, +2.78 ms).
- 877,791 bytes / 10000 objects: 23.85 ms (เทียบกับ 11.24 ms, +12.61 ms).
เป็นความเปลี่ยนแปลงใน fixture เดิม ไม่ใช่ผลประเมิน memory/production throughput.

## 3. Projection atom ตัดงาน downstream ที่ไม่เกี่ยวจริง

จากรอบ 10, แยกเฉพาะ tier ออกจาก bundle ที่มี val และ tier:
~~~text
git:docs_a + git:docs_dir --> atom:doc_summary ---------------------+
                                                                    +--> node:final_view
pg:scopeA_item1 + pg:scopeB_policy --> atom:scopeA_bundle --> atom:scopeA_tier
~~~
Gemini รายงาน Python 3.11.2 fixture 8 nodes:

| Scenario | Output | Recompute |
|---|---|---|
| INIT | docs=1,tier=std | ทั้ง 8 |
| VAL_ONLY_CHANGED x → y_changed | docs=1,tier=std | 3: item1, bundle, tier; ไม่รัน final หรือ Git |
| TIER_CHANGED std → strict | docs=1,tier=strict | 4: policy, bundle, tier, final; ไม่รัน Git |

ผลที่เพิ่มขึ้นอย่างชัดเจน: downstream final ไม่ต้อง run เมื่อ projection ไม่เปลี่ยน แม้ใน fixture นี้ overall count ของกรณี val-only ยัง 3 เท่าเดิมเพราะมี projection atom เพิ่ม. เมื่อ downstream graph ใหญ่ขึ้น ขอบเขตที่ไม่ต้อง run อาจมากขึ้น; ยังไม่มี benchmark ใหญ่จริง.

Gemini รายงาน cache index 367 bytes สำหรับ 8 nodes ใช้คู่ [dep_root_12hex,out_hash_12hex]. truncated 48-bit hash เป็น compact cache hint เท่านั้น ไม่ใช่ authoritative evidence หรือ identity สำหรับ reuse ที่รับประกัน collision resistance; คง full digest/reference ใน owner records และใช้ full equality เมื่อมีการตัดสิน re-use.

## แหล่งอ้างอิง

- [PostgreSQL function volatility / snapshots](https://www.postgresql.org/docs/current/xfunc-volatility.html), [CREATE FUNCTION](https://www.postgresql.org/docs/current/sql-createfunction.html), [Row Security](https://www.postgresql.org/docs/current/ddl-rowsecurity.html)
- [Supabase RLS](https://supabase.com/docs/guides/database/postgres/row-level-security)
- [WHATWG Encoding](https://encoding.spec.whatwg.org/), [RFC 8785 JCS](https://www.rfc-editor.org/rfc/rfc8785)
- แหล่งประกอบที่ Gemini อ้าง: [multi-tenant RLS](https://vp.software/insights/multi-tenant-postgresql-row-level-security), [PermDock RLS](https://www.permdock.com/docs/adapters/rls). บันทึกแหล่งเพื่อใช้งานต่อ ไม่ได้อ้างว่าไอรินเปิดตรวจซ้ำทุกลิงก์.

## รอบถัดไปจากผลใหม่

1. Streaming byte path ด้วย ReadableStream ใน 5–10 MB + boundaries split UTF-8/escapes, วัด peak memory เทียบ full decode เมื่อทำได้จริง.
2. ใช้ policy owner เดิมใน local PostgreSQL harness, ทดสอบ revoked member, concurrent epoch bump, missing scope และ interleaving (เฉพาะทางเดินใหม่).
3. Dependency registration, cross-scope cycle handling และ cache GC ต่อ owner: รักษาหลักฐาน append-only และ full digests; cache เป็น derived/rebuildable.
