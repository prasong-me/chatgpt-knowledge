# 2026-12-29 — Partition frontiers, wire-byte envelopes and stateless MRTR handles

**GEMINI-REPORTED RESEARCH / EXPERIMENTAL PROPOSAL** — สังเคราะห์จากคำตอบรอบล่าสุดของ Gemini ที่เสร็จแล้วในห้องวิจัยเดิม โดยใช้ [owner-prefix](2026-12-29-owner-prefix-recovery-observation-attestation.md) และ [coverage / bytes / stateless MCP](2026-12-29-coverage-frontiers-byte-contracts-stateless-mcp.md) เป็นฐาน. ตัวอย่างด้านล่างเป็นสิ่งที่ Gemini ร่างเพื่อทดลองแยก ไม่ใช่ผลทดลองที่รันแล้ว ไม่เปลี่ยน Production ไม่เปลี่ยน owner และไม่ติดตั้งระบบใหม่. บันทึกนี้รักษาสาระและแหล่งอ้างอิงที่ Gemini ให้มาใน Markdown ที่อ่านได้ โดยไม่ได้ยืนยันทุกข้ออ้างของเอกสารซ้ำเป็นอีกรอบวิจัย.

## 1. Cross-partition, runtime และ native device frontier mapping

Gemini ศึกษากลไกต่อยอดจาก scoped CK prefix และ TiFlow range frontier:

- [CockroachDB Advanced Changefeed Configuration](https://docs.cockroachlabs.com/docs/stable/advanced-changefeed-configuration), [Cluster Settings](https://docs.cockroachlabs.com/docs/stable/cluster-settings), [Changefeed Messages](https://docs.cockroachlabs.com/docs/stable/changefeed-messages): กรอบคิดสำหรับ coverage ราย partition, resolved timestamp ต่อ partition, span-level checkpoint สำหรับ span ที่ไปเร็วกว่า และ closed timestamp side transport สำหรับ range ที่ idle. ใช้ตำแหน่งความคืบหน้าตามขอบเขตที่กลไกต้นทางรองรับ ไม่สรุปว่า heartbeat ของ IRIS เองพิสูจน์การ commit หรือปิดช่วงได้.
- [Dotted Version Vectors: Causality is Graphically Simple](https://arxiv.org/html/2012.09086v1): แยก causal context ที่ทราบแล้วจาก dot ของเหตุการณ์ใหม่; ใช้ช่วยระบุความสัมพันธ์ของ event จากหลาย actor, ไม่ใช้แทน owner receipt หรือจัด global order ตามตัวเลขคนละโดเมน.
- [CloudKit CKFetchDatabaseChangesOperation](https://developer.apple.com/documentation/cloudkit/ckfetchdatabasechangesoperation), [CKFetchRecordZoneChangesOperation](https://developer.apple.com/documentation/cloudkit/ckfetchrecordzonechangesoperation): แยก database change token (zone ที่เปลี่ยน) กับ zone token สำหรับการอ่านต่อของ device. เมื่อ token หมดอายุให้ refetch ตาม contract ของ zone แทนสรุปว่าไม่มีการเปลี่ยนแปลง.

### ตัวอย่างโครงสร้างที่ต่อจากผลก่อนหน้า (EXPERIMENTAL)

รักษาพิกัดของ owner, partition และ device เป็นข้อมูลอิสระที่มีความสัมพันธ์ ไม่ยุบเป็น global max ID และไม่แทนที่ ck_checkpoints เดิม:

```json
{
  "contract": "iris.frontier_map.v0.1",
  "owner_scope": {"scope_id": "scope-demo-01", "sequence": 42, "entry_hash": "sha256:...", "basis": "ck_advisory_lock_prefix"},
  "partition_frontiers": [{"partition_id": "span-a", "resolved_hlc": "1766941200000000000.0", "lag_checkpoint": true, "state": "closed", "protected_until": "2026-12-30T00:00:00Z"}],
  "device_cursors": [{"device_id": "ios-device-01", "token_kind": "cloudkit_zone", "zone_id": "zone-main", "opaque_token_b64": "...", "status": "valid"}],
  "causal_dot": {"vector": {"runtime-a": 12, "runner-b": 5}, "dot": {"actor": "runtime-a", "counter": 13}}
}
```

ตำแหน่งประกบ: CK ให้ scope/sequence/hash ที่ owner ยืนยัน; partition adapter ให้ความคืบหน้าในโดเมนของตน; native client เก็บ opaque cursor และจัดการ expired/refetch; causal context ระบุความสัมพันธ์ของ event. ไม่จำเป็นต้องเปลี่ยน Storage Lifecycle เดิม. Contract นี้เป็นตัวอย่างข้อมูล ไม่ใช่ schema ที่ IRIS ใช้งานจริงแล้ว.

## 2. Exact original bytes และ cross-runtime wire contract

- [DSSE background](https://github.com/secure-systems-lab/dsse/blob/master/background.md), [in-toto ITE-5](https://github.com/in-toto/ITE/blob/master/ITE/5/README.adoc): PAE ผูก payload type และ byte length กับข้อมูลต้นฉบับ; การตรวจลายเซ็นบน original bytes ไม่ต้อง reserialize JSON ข้าม Python/TypeScript/Swift.
- [RFC 9530](https://httpwg.org/specs/rfc9530.html): Content-Digest สำหรับ message content และ Repr-Digest สำหรับ selected representation; การส่ง range บางส่วนต้องแยก hash ของ content ที่ส่งจาก digest ของ representation เต็ม.
- [RFC 8785](https://www.rfc-editor.org/rfc/rfc8785.html), [RFC 8949](https://www.rfc-editor.org/info/rfc8949/), [CDE draft](https://www.ietf.org/archive/id/draft-ietf-cbor-cde-13.html): ทางเลือก canonical JSON กับ deterministic CBOR/dCBOR; Gemini เสนอศึกษา numeric reduction, canonical NaN, Unicode และ encoded map key order. ยังไม่ยืนยัน library parity สามภาษา; JCS ต้องมีสัญญาของตัวเลขและ schema ที่เหมาะสม ไม่สรุปว่า serialize ข้อมูลเดิมได้เหมือนกันอัตโนมัติ.

### ตัวอย่าง zero-dependency ที่ Gemini ร่าง (ยังไม่ได้รันทดสอบ)

```python
import base64, hashlib

def dsse_pae(payload_type: str, payload_bytes: bytes) -> bytes:
    t = payload_type.encode("utf-8")
    return b" ".join([
        b"DSSEv1", str(len(t)).encode("ascii"), t,
        str(len(payload_bytes)).encode("ascii"), payload_bytes,
    ])

def repr_digest_sha256(raw_bytes: bytes) -> str:
    b64 = base64.b64encode(hashlib.sha256(raw_bytes).digest()).decode("ascii")
    return f"sha-256=:{b64}:"
```

```ts
export function dssePae(payloadType: string, payloadBytes: Uint8Array): Uint8Array {
  const enc = new TextEncoder();
  const parts = [
    enc.encode("DSSEv1 "),
    enc.encode(`${enc.encode(payloadType).length} `),
    enc.encode(payloadType),
    enc.encode(` ${payloadBytes.length} `),
    payloadBytes,
  ];
  const out = new Uint8Array(parts.reduce((s, p) => s + p.length, 0));
  let offset = 0;
  for (const p of parts) { out.set(p, offset); offset += p.length; }
  return out;
}
```

Producer สร้าง bytes ครั้งเดียว → เก็บ digest เต็มและ envelope → Edge/Runner/iOS ส่ง original bytes โดยไม่ parse/re-serialize → verifier ตรวจ bytes, digest และ signature ตาม authority ที่กำหนด → parse เพื่อใช้งาน. PAE/digest เพียงอย่างเดียวไม่ได้พิสูจน์การลงลายเซ็นหรือสิทธิ์ผู้สร้าง. ตัวอย่างนี้ต่อยอดจากผล hash mismatch ก่อนหน้า ไม่แก้หรือ rehash ประวัติเดิม.

## 3. Explicit stateless handles และ owner-held state

Gemini อ้าง [MCP 2026-07-28](https://blog.modelcontextprotocol.io/posts/2026-07-28/), [MRTR specification](https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/mrtr), [C# SDK MRTR guide](https://csharp.sdk.modelcontextprotocol.io/v2/concepts/mrtr/mrtr.html) เพื่อศึกษา transport แบบ stateless, explicit handles, และ multiple round trips. MRTR ให้ server ส่ง InputRequiredResult ซึ่งมี inputRequests และ opaque requestState; client ส่ง inputResponses และ requestState กลับพร้อมคำขอรอบถัดไป. เป็นข้อค้นพบตาม revision ที่ระบุ ไม่ใช่หลักฐานว่า IRIS MCP ปัจจุบันใช้ revision ดังกล่าว.

ตัวอย่าง flow: Client/Adapter → MCP tool call → Owner state lookup → InputRequiredResult + requestState → Client ได้ input → MCP tool call รอบถัดไปด้วย requestState → Owner validate scope, current state และเงื่อนไขใช้ครั้งเดียวถ้าจำเป็น → ส่งกลับ receipt เดิมหรือดำเนินขั้นงาน → ผลกลับ owner storage. Worker ไม่มีหน้าที่เก็บ authoritative state ค้าง.

```json
{
  "handle": "ckh_scope-demo-01_w-104_seq-42",
  "scope_id": "scope-demo-01",
  "work_id": "w-104",
  "expected_sequence": 42,
  "payload_repr_digest": "sha-256=:...:",
  "nonce": "n-single-use-uuid",
  "exp": 1766944800,
  "mac": "hmac-sha256:..."
}
```

ตัวอย่างข้างต้นเป็นข้อมูลสังเคราะห์ ไม่ใช่ token/credential จริง. Handle และ requestState มีหน้าที่ต่างกันจาก execution receipt. การใช้ nonce แบบ single-use ต้องแยกจาก lookup ที่เรียกซ้ำได้; การ bind ผู้เรียก/สิทธิ์และเงื่อนไข owner เป็นข้อเสนอตามหน้าที่ ไม่เปลี่ยนกลไกสิทธิ์ของ IRIS ปัจจุบัน.

## 4. ความสัมพันธ์ใหม่และคำถามรอบต่อไป

1. Owner prefix, partition frontier, device cursor และ causal dot มีความหมายคนละขอบเขต แต่ใช้ประกอบ context ของงานเดียวกันได้.
2. การรักษา exact bytes ที่ boundary ช่วยแยกการยืนยัน evidence จาก canonicalization ข้ามภาษาระหว่างทาง.
3. MRTR explicit handles ให้รูปแบบต่อช่วงงานบน stateless worker กับ owner-held state; ไม่จำเป็นต้องสร้าง orchestration server ใหม่เพียงเพื่อเก็บ context.

รอบถัดไปจาก Gemini: ศึกษา dCBOR/JCS/DSSE libraries และ vectors ข้าม Python/TypeScript/Swift ให้เกิดตัวอย่าง interoperability; [RFC 9421](https://www.rfc-editor.org/rfc/rfc9421.html) ร่วม RFC 9530 เพื่อแยก HTTP message signature จาก artifact receipt; รูปแบบ MRTR requestState/nonce/CIMD และ owner transaction/expiry ที่เหมาะกับระบบเดิม. นำบท [snapshot-bound inputs and selective reuse](2026-12-29-snapshot-bound-inputs-selective-reuse.md) ที่ ChatGPT บันทึกเพิ่มมาเป็นฐานร่วมด้วย เพื่อให้ผลที่นำกลับมาใช้ผูกกับชุดข้อมูลและขอบเขต discovery จริง ไม่ทำซ้ำทุก Atom.

บทนี้คือผลวิจัย Gemini รอบที่จบในห้องเดิมและถูกบันทึกโดย Dot ผ่าน GitHub MCP; ไม่ใช่ Gemini push เอง และไม่ถือว่าตัวอย่างได้รับการติดตั้งหรือทดสอบใน Production.
