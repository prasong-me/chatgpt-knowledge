# 2026-12-31 — Verified sparse artifact readback: network, storage, runtime and native iOS

## ฐานร่วมและคำถามใหม่

อ่าน README, SUMMARY, [แผนที่ IRIS](IRIS-SYSTEM-NAVIGATION.md), [ChatGPT v22–23 + Gemini 4–5](2026-12-28-durable-execution-receipt.md), [Gemini frontier/byte contract](2026-12-29-partition-frontiers-wire-bytes-stateless-handles.md), [R69](2026-12-29-partial-recovery-openai-webhooks-resumedata.md), [R84](r84-pg19-executor-sigstore-go-fp-pending-cli-catalog.md) และ [single personal client](2026-12-30-single-personal-client-owner-runtime.md) จาก main. Summary blob 8a92a0e2a9918b19cd5a7f18cb22d65302ac6f00; repository head ก่อนบันทึก 8372aa4f18bfecee27ae39e68ba0f9f382b760dc. R84 เป็นผล Gemini ที่บันทึกแล้ว; บทล่าสุดระบุว่ารอ Gemini R85 จึงไม่ถือว่ามีผล R85 ใหม่ในรอบนี้.

ผลเดิมแยก compute/persist/delivery, owner identity/attempt, signed digest, historical receipt และ resumable transfer. R84 แยก signed digest set จาก named asset; R69 แยก cursor/transfer completion จาก retained output. คำถามใหม่คือ **จะตรวจรับและใช้เฉพาะส่วนของ artifact ที่จำเป็นโดยไม่ต้องรับ bytes ทั้งฉบับได้เมื่อใด และขอบเขตหลักฐานต้องเปลี่ยนอย่างไร** ไม่ใช่ค้น range/resume เดิมซ้ำ: กลไกที่เพิ่มคือการพิสูจน์ความสัมพันธ์เชิงคริปโตของส่วนที่อ่านกับ artifact เดิมที่ owner รับรอง (authenticated partial read), และการแยก coverage จาก completion.

## 1. กลไกภายนอกที่ค้นพบ (SOURCE-VERIFIED; ไม่ได้ติดตั้ง)

| มิติ / ระบบ | ความสามารถใหม่ที่ตรวจจาก upstream | ขอบเขต |
| --- | --- | --- |
| Network / distributed content: [IPFS Trustless Gateway §2.2.3, §3.1.2](https://specs.ipfs.tech/http-gateways/trustless-gateway/) และ [IPIP-0402](https://specs.ipfs.tech/ipips/ipip-0402/) | ขอ CAR ที่มีบล็อกสำหรับ range ของ entity ผ่าน dag-scope/entity-bytes; client ตรวจ CID, การเดิน DAG จาก root ที่คาดไว้ และความครบของช่วงที่ขอ. | HTTP 200 เริ่มแล้วอาจขาด child block; ต้องตรวจ completeness ของ CAR ตามคำขอ. CID ที่ได้รับจากแหล่งไม่เชื่อถือไม่ยืนยัน owner หรือ authorization. ห้ามนำข้อมูล private ไป public IPFS. |
| Network / block distribution: [BitTorrent BEP 52](https://www.bittorrent.org/beps/bep_0052.html) | SHA-256 binary Merkle tree สำหรับ file blocks ขนาด 16 KiB, piece layers ผูกกลับกับ file root; infohash ผูก metadata. | hash ของชิ้นต้องสัมพันธ์กับตำแหน่งและ root ที่เชื่อถือได้; ไม่ได้เสนอใช้ P2P หรือเปิดข้อมูล IRIS. |
| Data center / container runtime: [eStargz spec, upstream source](https://github.com/containerd/stargz-snapshotter/blob/main/docs/estargz.md) (blob 2af680957a295e9bd332f084e5750c4bb251ef4c, §content verification, lines 266–298) | TOC บอก offset/chunk และ digest; manifest ที่ตรวจแล้วผูก TOC ด้วย annotation containerd.io/snapshot/stargz/toc.digest จากนั้นตรวจ chunkDigest ของ decoded chunk แยกได้. [Implementation overview](https://github.com/containerd/stargz-snapshotter/blob/main/docs/overview.md) แสดง lazy loading ผ่าน FUSE และ fetchedSize. | ไม่ใช้ whole compressed layer digest ตรวจ decoded chunk โดยตรง; verified manifest เป็นสมมติฐานก่อนเริ่ม; pull-on-demand ไม่รับประกันทุก byte locally available. |
| OS / physical storage: [Linux fs-verity](https://docs.kernel.org/filesystems/fsverity.html) | บน filesystem ที่รองรับ ทำ Merkle tree ครั้งแรกและทำ file read-only; ตรวจหน้าเมื่ออ่านรวม mmap. อ่าน fs-verity file digest ได้ constant-time หลังเปิดใช้. | digest ของ fs-verity ผูก metadata ไม่ใช่ flat SHA-256 เดิม; ตัว kernel ตรวจ integrity แต่ต้อง authenticate digest แยกต่างหาก. การ enable ต้องอ่านข้อมูลสร้าง tree และมีข้อจำกัด filesystem; ไม่ถือว่า GitHub runner หรือ iOS รองรับ. |
| Compute / model artifacts: [Safetensors format](https://github.com/safetensors/safetensors/blob/main/README.md) และ [metadata parsing](https://huggingface.co/docs/safetensors/main/en/metadata_parsing), [ภาษาจีน](https://huggingface.co/docs/safetensors/zh/metadata_parsing) | อ่าน 8-byte little-endian header length แล้วอ่าน JSON header ตาม range เพื่อทราบ dtype/shape/tensor offsets โดยไม่ดาวน์โหลด model weights. Offset ของ tensor อ้างจุดเริ่ม payload ไม่ใช่จุดเริ่ม file. | ต้องตรวจขนาดและ offsets ก่อนใช้; header ถูกต้องไม่พิสูจน์ weights, ความเหมาะสมของ model หรือสิทธิ์ inference. ใช้เพื่อสำรวจ input ของ compute adapter เท่านั้น ไม่สมมติว่า Ollama ใช้ format นี้ทุกรุ่น. |

[RFC 9110 §14](https://www.rfc-editor.org/rfc/rfc9110.html#section-14) อนุญาตให้ server ไม่ทำ Range และตอบ full representation; ต้องแยก 206/Content-Range, 200, 416, validator และ encoding. Range response ที่มี Content-Digest ตาม RFC 9530 (บทเดิม) ไม่ใช่ membership proof ต่อ artifact เดิมถ้า digest ของช่วงไม่ได้ผูกกับ trusted root. ทั้งห้ากลไกประกาศตำแหน่งของข้อมูลต่างกัน: byte offsets, DAG paths, file pieces, filesystem pages และ tensor offsets. ไม่สามารถสลับใช้ hash/index ของกันและกันโดยไม่แปลงตาม format ที่พิสูจน์ได้.

## 2. สภาพจริงใน IRIS ที่พบจาก source

อ่าน [Gateway main](https://github.com/prasong-me/iris-core-runtime/blob/main/supabase/functions/iris-runtime-gateway/index.ts) blob 83b525274f87cfadf0f7dcc500c45b908607483c:
- lines 87–113: ตรวจ owner event จาก scope/evidence/type; แยก registered/completed, run/request association; proof ที่ส่งออกบอก full_chain_verified=false.
- lines 143–165: โหลด object ผ่าน storage.download และ arrayBuffer; completion metadata ผูก artifact name, encoding, byte count, SHA-256.
- lines 201–226: การ retain ใช้ fixed object ไม่ upsert จากนั้นอ่านกลับ byte-for-byte; recover ต้องมี completion metadata แล้วตรวจขนาดและ full SHA-256 ก่อนส่ง content_b64.
- [OpenAI runtime](https://github.com/prasong-me/iris-core-runtime/blob/main/iris_core_runtime/openai_runtime.py) blob c85af02dd98c8629674ef20ab38928be4bac9e11 lines 241–262 แยก output digest จากสถานะ retention; ไม่มีการยืนยัน partial artifact root ในบริเวณนี้.

นี่คือหลักฐาน source ว่าเส้นทาง recover ผลปัจจุบันมี full-object verification จริงตาม implementation ไม่ใช่หลักฐาน live invocation. ภายใน edge runtime เส้นทางนี้ materialize bytes และ base64 ทั้ง object; base64 มีขนาดประมาณ 4/3 ของ payload (ไม่รวม JSON และสำเนาใน memory). การใช้ HTTP 206 เพียงอย่างเดียวจะลดทอนคุณสมบัติที่มีอยู่ของ owner หากนำมาแทนการตรวจ full digest. ไม่พบเหตุให้เปลี่ยน semantics ของ recover เดิม. ไม่ได้วัด RAM/latency จริงของ Gateway.

## 3. การทดลองแยกใหม่ (CHATGPT-OBSERVED)

Python standard library ใน process แยก ใช้ fixture สังเคราะห์ 4 MiB = 64 chunks ขนาด 64 KiB. ไม่มีข้อมูล/secret ของ IRIS, ไม่ใช้ network, ไม่เขียนระบบจริง. สร้าง binary SHA-256 tree: leaf = H(0x00 || uint64BE(index) || uint64BE(length) || bytes), parent = H(0x01 || left || right); 64 leaves เต็ม, trusted root อยู่ใน test harness. ทดลองตรวจ chunks 2, 37, 60 (index เริ่ม 0), ด้วย 6 sibling hashes ต่อ chunk; rejection เมื่อแก้ bytes, ใช้ index ผิด, ตัด sibling. รูปแบบนี้เป็น fixture เอง ไม่ใช่ BEP52/fs-verity/IPFS compatible format.

stdout จริง (exit 0):
```text
PASS 3 independent verified chunks; rejects altered bytes, shifted index, missing sibling
full_bytes 4194304 selected_bytes 196608 proof_bytes 576 coverage 3 / 64
PASS partial coverage != complete; flat SHA256 != Merkle root
```

payload + proof แบบไม่รวม header/request/root/auth overhead = 197,184 bytes (4.70% ของ full bytes); ลด bytes ในแบบจำลอง 95.30%. ไม่ใช่ benchmark network, energy, runtime memory หรือ latency; verifier ยังต้องรู้ trusted root, expected index/length, scheme, total size/chunk count จากขอบเขตที่เชื่อถือ. Producer ต้องอ่านข้อมูลและสร้าง tree ก่อน; fixture ไม่ทดสอบ tail, non-power-of-two, streaming, persistence, malformed wire inputs หรือ signature validation. ข้อค้นพบที่พิสูจน์ได้คือแม้ทุกชิ้นที่ร้องขอถูกต้อง ก็ยังมีเพียง 3/64 coverage; ไม่สามารถอ้าง full artifact readback.

## 4. ความสัมพันธ์ใหม่กับสามส่วนเดิม (INFERENCE / PROPOSAL)

- **Storage Lifecycle (เดิม):** canonical object, scope/attempt/receipt เดิมไม่เปลี่ยน. Flat digest ยังคงพิสูจน์ original bytes เมื่ออ่านครบ. หากมี artifact ขนาดใหญ่ที่ owner สามารถยืนยัน index/root ที่ผูกกับ exact original bytes และ identity/revision ได้อยู่แล้ว จะตรวจ membership เฉพาะส่วนได้; root ที่ client หรือ AI คิดเองไม่ใช่คำรับรองของ owner. เก็บ private data ใน owner boundary เดิม; digest อาจเผยรูปแบบหรือ equality จึงไม่เปิด cross-scope cache.
- **Workflow Lifecycle / Gate:** จาก R84 signed digest set ต้องระบุชื่อ output/predicate; เพิ่มความเข้าใจว่า proof ของ bytes ที่เลือกต้องผูกกับตำแหน่ง, encoding, total size, scope/run/result evidence และ trusted artifact metadata. Independent Gate ตรวจตาม scope ของข้ออ้าง: readback ของช่วงที่ขอ ≠ retained whole object ≠ external action completed. งานที่ขึ้นกับข้อมูลบางช่วงอาจเดินต่อได้เฉพาะเมื่อ dependency ของงานกำหนดว่าช่วงนั้นพอ; งานที่ต้องใช้ artifact ทั้งฉบับยังต้อง full readback ตามเดิม. ไม่ประกาศ status enum หรือ field ใหม่.
- **Adapter / Delivery:** ให้ client ขอเฉพาะส่วนที่ owner ให้สิทธิ์และพิสูจน์ได้; หาก byte range/immutable revision/proof ไม่รองรับ ให้ใช้ exact recover เต็มเดิม. HTTP validator ช่วยกันผสม revision แต่ไม่แทน authorization/cryptographic membership. MCP tool อาจส่ง reference กับขอบเขตผลตามสัญญาเดิม แทนเท raw ทั้งฉบับเข้า model context; ไม่สร้าง endpoint หรือ tool ใหม่จากการวิจัยนี้.
- **Native iOS:** [URLSessionDownloadTask](https://developer.apple.com/documentation/foundation/urlsessiondownloadtask) และ [FileHandle.read(upToCount:)](https://developer.apple.com/documentation/foundation/filehandle/read%28uptocount%3A%29) รองรับ file-backed transfer และอ่านแบบ bounded; file handle อาจคืนไม่ครบจำนวนหรือ EOF ต้องตรวจ coverage จริง. ดาวน์โหลดจาก owner ที่ได้รับสิทธิ์, ตรวจ HTTP status, ย้าย temporary file ภายใน sandbox ตาม Apple แล้วตรวจ bytes/proof ก่อนใช้. resumeData หรือ URLSession progress ไม่ใช่ proof; ไม่กล่าวว่า iOS มี fs-verity หรือ native CAR client. หาก offline อาจใช้ bytes ที่ตรวจแล้วตาม scope/revision ที่อนุญาต แต่ไม่สรุปสิทธิ์ปัจจุบันจาก cache.

ภาพความสัมพันธ์ (ไม่ใช่ implementation):
```text
existing owner event + full artifact metadata
 -> authorized adapter / exact owner lookup
 -> (only when supported) selected bytes + owner-bound membership proof
 -> independent verification of selected coverage
 -> existing client / workflow Atom with matching dependency
 -> full recover remains required for whole-object claims
```

## 5. เปรียบเทียบทางเลือกและจุดที่ยังไม่รู้

| ทางเลือก | เหมาะเมื่อ | trade-off |
| --- | --- | --- |
| Existing full recover | ผล AI ขนาดไม่ใหญ่ / ต้องใช้ครบ / ไม่มี proof contract | เรียบง่ายที่สุดและรักษาสัญญาปัจจุบัน; ใช้ bandwidth และ memory ตามขนาด |
| Index + per-chunk digest แบบ eStargz | มี manifest/index ที่ owner รับรองอยู่แล้วและเข้าถึงเพียงบางไฟล์/ช่วง | lookup ง่าย แต่ index โตตามจำนวน chunks; ต้องผูก compressed/decompressed representation ชัดเจน |
| Merkle proof / content DAG | artifact ใหญ่และอ่านบางช่วงซ้ำได้ / proof มีอยู่ | metadata ต่อการอ่านเล็กตามความลึก แต่การสร้าง tree, verification, bounds, cache invalidation และ authority binding เพิ่มความซับซ้อน |
| OS page verification | local immutable files บน filesystem ที่รองรับ | ลดการ hash เต็มก่อนทุก read แต่มี setup/kernel dependency; ไม่ใช่ remote proof หรือ iOS contract |

แนวทางเหมาะสุดในปัจจุบันคือคง exact full recovery ที่มีอยู่ก่อน; ศึกษาความสามารถ partial ของ private Storage/Delivery เดิมและ workload จริงก่อนตัดสินว่าคุ้มสร้าง proof metadata หรือไม่. ไม่เพิ่ม IPFS/P2P, OCI registry, container service, Linux filesystem, storage owner, schema หรือ cloud runner. ไม่มีการซื้อ/deploy/เรียก provider. ไม่ได้ทดสอบ native iOS, Gateway production, actual Supabase Range support, quota/egress, authentication renewal, object mutation หรือประสิทธิภาพจริง. ยังไม่ยืนยันว่ารอบก่อนหน้าในเอกสารทุกหน้ามี/ไม่มีการกล่าวถึงกลไกนี้; current SUMMARY ไม่มี chapter/topic เดียวกันและบทที่เกี่ยวข้องใช้ full digest/resume เป็นฐาน.

Next: ค้น existing authorized object reader/transfer ที่สามารถ retain immutable revision พร้อม proof จาก source เดิม; เทียบผลบน artifact สังเคราะห์ที่มี missing/disordered/duplicate chunks และ cache reuse หลัง ACL change โดยไม่แตะ production. งานถัดไปใช้ความรู้ใหม่นี้ประกอบกับผล Gemini จริงเมื่อบันทึกเข้าเล่ม ไม่อนุมาน R85.
