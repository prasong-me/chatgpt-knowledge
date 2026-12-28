# 2026-12-29 — Per-scope ACL epochs, JS raw JSON scanner benchmark and cross-scope delta graph

แหล่ง: ผลวิจัย Gemini รอบ 10 (29 ธ.ค. 2026), ต่อจาก [hybrid manifests และ auth freshness](2026-12-29-hybrid-manifests-raw-dupkeys-auth-fresh-reuse.md). ผลการรันด้านล่างเป็น GEMINI-REPORTED SANDBOX EXECUTION; ไอรินอ่านผลจริงและบันทึกต่อในเล่มกลาง ไม่ได้รันทดสอบซ้ำหรือเปลี่ยน Production. SQL ยังเป็นข้อเสนอ.

## 1. Atomic ACL revision ต่อ scope

เชื่อมกับ transaction การเปลี่ยนสิทธิ์เดิม ไม่สร้าง approval gate เพิ่ม และไม่ย้าย owner. ตัวนับแยกจาก sequence/checkpoint ของงาน โดย authorization owner เป็นผู้ปรับพร้อมการแก้สมาชิกหรือ policy ใน transaction เดียวกัน. Scope ต่างกันไม่ต้อง share global lock; เมื่อเปลี่ยนหลาย scope ให้ acquire row locks ตามลำดับเดียวกันเพื่อลด deadlock.

~~~sql
CREATE TABLE IF NOT EXISTS scope_acl_epochs (
    scope_id text PRIMARY KEY,
    acl_epoch bigint NOT NULL DEFAULT 1,
    updated_at timestamptz NOT NULL DEFAULT now()
);
-- รันใน transaction เดียวกับการแก้ ACL/policy
INSERT INTO scope_acl_epochs (scope_id, acl_epoch, updated_at)
VALUES ($1, 1, now())
ON CONFLICT (scope_id) DO UPDATE
SET acl_epoch = scope_acl_epochs.acl_epoch + 1,
    updated_at = now()
RETURNING acl_epoch;
~~~

ข้อเสนอ: boundary นี้อาศัยทุกเส้นทางเปลี่ยนสิทธิ์ใช้ transaction เดียวกัน; epoch เป็น freshness reference ไม่ใช่การอนุญาตด้วยตัวเอง. การตรวจ policy ปัจจุบันยังอยู่ที่ owner. ยังไม่ได้รัน SQL นี้กับฐานข้อมูลจริง.

## 2. Raw duplicate-key scanner ใน JavaScript

Gemini รายงานรันตัวอย่าง zero dependency บน Node.js v18.20.4. หลักคือ track object scope ด้วย stack, decode string token ด้วย JSON.parse เพื่อเทียบ decoded keys ก่อน parse object, ไม่ normalize NFC/NFD. ตัวอย่างด้านล่างจัดรูปจากโค้ดที่แสดงในผลวิจัย:

~~~js
export function assertNoDuplicateJsonKeys(raw) {
  const len = raw.length;
  let i = 0;
  const stack = [];
  const skipWs = () => {
    while (i < len) {
      const c = raw.charCodeAt(i);
      if (c === 32 || c === 9 || c === 10 || c === 13) i++;
      else break;
    }
  };
  const readStringToken = () => {
    const start = i++;
    while (i < len) {
      const c = raw.charCodeAt(i++);
      if (c === 92) {
        if (raw.charCodeAt(i) === 117) i += 5;
        else i += 1;
      } else if (c === 34) return raw.slice(start, i);
    }
    throw new SyntaxError("Unterminated string token");
  };
  while (i < len) {
    skipWs();
    if (i >= len) break;
    const c = raw.charCodeAt(i);
    if (c === 123) { stack.push({type:"obj", keys:new Set(), expectKey:true}); i++; }
    else if (c === 125) {
      const top = stack.pop();
      if (!top || top.type !== "obj") throw new SyntaxError("Unmatched '}'");
      i++;
    } else if (c === 91) { stack.push({type:"arr"}); i++; }
    else if (c === 93) {
      const top = stack.pop();
      if (!top || top.type !== "arr") throw new SyntaxError("Unmatched ']'");
      i++;
    } else if (c === 44) {
      const top = stack[stack.length-1];
      if (top && top.type === "obj") top.expectKey = true;
      i++;
    } else if (c === 58) {
      const top = stack[stack.length-1];
      if (top && top.type === "obj") top.expectKey = false;
      i++;
    } else if (c === 34) {
      const tok = readStringToken();
      const top = stack[stack.length-1];
      if (top && top.type === "obj" && top.expectKey) {
        const decoded = JSON.parse(tok);
        if (top.keys.has(decoded)) throw new Error("Duplicate JSON key at offset " + i + ": " + decoded);
        top.keys.add(decoded);
        top.expectKey = false;
      }
    } else i++;
  }
  if (stack.length !== 0) throw new SyntaxError("Unclosed JSON container");
}
~~~

ตัวอย่างนี้เป็น duplicate guard ไม่ใช่ full JSON syntax validator: ยังต้อง parse/validate input ตาม contract ของงานจริงและจัดการ malformed UTF-8/lone surrogates ก่อนใช้ JCS. Offset ของ JS string คือ UTF-16 code-unit offset ไม่ใช่ byte offset.

| Fixture | Input | ผลที่ Gemini รายงาน |
|---|---|---|
| escaped_dup | {"a":1,"\u0061":2} | REJECT |
| nested_array_dup | {"items":[{"k":1},{"k":2,"\u006b":3}]} | REJECT |
| surrogate_pair_dup | {"\uD83D\uDE00":1,"😀":2} | REJECT |
| NFC/NFD | {"é":1,"e\u0301":2} | ACCEPT (distinct) |
| sibling_same_key | {"left":{"id":"1"},"right":{"id":"2"}} | ACCEPT |
| value_looks_like_key | {"a":"{\"b\":1,\"b\":2}"} | ACCEPT |

6/6 ตามคาดหมาย; benchmark nested arrays เฉลี่ย 5 รอบ ที่ Gemini รายงาน: 1,000 objects / 85,791 bytes = 6.28 ms; 10,000 / 877,791 bytes = 11.24 ms. ไม่ได้สรุปผลเทียบ runtime อื่นหรือรับรอง throughput production.

## 3. Delta dependency graph และ projection-level early cutoff

Gemini รายงาน fixture Python 3.11.2 7 โหนด:
~~~text
git:docs_a (content) --------+
git:docs_dir (membership) ---> atom:doc_summary --+
                                                   +--> node:final_view
pg:scopeA_item1 (content) ---+                    |
pg:scopeB_policy (cross-scope) -> atom:scopeA_bundle+
~~~

| Delta | Final view | Recomputed ตามผล Gemini |
|---|---|---|
| Initial | docs=1, tier=std | 7 nodes |
| README.md ไม่ใช่ dependency | docs=1, tier=std | 0 |
| pg:scopeA_item1 content | docs=1, tier=std | source, bundle, final |
| เพิ่ม docs/b.md membership | docs=2, tier=std | directory, doc_summary, final |
| pg:scopeB_policy | docs=2, tier=strict | policy, bundle, final |

การเปลี่ยนเนื้อหาฝั่ง Postgres ไม่ต้องทำฝั่ง Git ซ้ำ; discovery membership ของ Git เปลี่ยนก็ไม่ต้องอ่าน blob ที่ไม่เปลี่ยน. จุดต่อยอด: final ยัง recompute เมื่อ val เปลี่ยนแม้ tier เดิมเพราะ bundle ส่ง val ด้วย. แยก projection atom เฉพาะ tier แล้วให้ downstream พึ่งเฉพาะ projection ที่ใช้จริง. นี่คือการเพิ่มประสิทธิภาพในวงจรเดิม ไม่ใช่การสร้างเจ้าของสถานะใหม่.

## แหล่งที่เกี่ยวข้อง

- [PostgreSQL explicit locking](https://www.postgresql.org/docs/current/explicit-locking.html), [INSERT ON CONFLICT](https://www.postgresql.org/docs/current/sql-insert.html)
- [RFC 8259 §4](https://www.rfc-editor.org/rfc/rfc8259#section-4), [RFC 8785](https://www.rfc-editor.org/rfc/rfc8785)
- [Anyesh/incr](https://github.com/Anyesh/incr), [Incremental Layout Design Space](https://gofish.graphics/internals/design/incremental-layout.html)
- แหล่งประกอบที่ Gemini อ้าง: [event ordering](https://dev.to/serifcolakel/event-ordering-and-partitioning-in-go-preserving-consistency-across-distributed-consumers-45ic), [incremental computation](https://zylos.ai/research/2026-03-16-incremental-computation-reactive-dataflow-agent-state/), [JSON interoperability](https://jsonclarity.com/json-interoperability-guide/). ไม่ได้อ้างว่าไอรินเปิดหรือยืนยันทุกแหล่งซ้ำ.

## รอบต่อไป

1. Read path ของ owner: policy + scoped epoch ใน snapshot/transaction ที่สอดคล้อง ผ่าน RLS เดิม; client ไม่ต้องได้สิทธิ์แก้ counter.
2. Uint8Array strict UTF-8 + malformed Unicode/JCS contract, benchmark เพิ่มเฉพาะ byte path ใหม่.
3. แยก projection atom และวัด early cutoff ที่ลด recompute จริง พร้อม compact owner-cache dependency representation.
