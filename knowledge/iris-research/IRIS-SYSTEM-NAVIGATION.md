# แผนที่นำทาง IRIS ทั้งระบบ

เริ่มจากหน้านี้เมื่อจะหาว่า **เข้าได้จากไหน → ใครทำ → ข้อมูลอยู่ที่ไหน → ใช้ผลเดิมทำอะไรต่อ** อัปเดต 29 ธ.ค. 2026 ตามแหล่งจริง ไม่ใช้ความจำห้องแชตเป็นสถานะหลัก

- **โค้ดใช้งาน:** [IRIS Core Runtime / main](https://github.com/prasong-me/iris-core-runtime/tree/main) • [งานที่อยู่ระหว่างรวม](https://github.com/prasong-me/iris-core-runtime/pulls) • [GitHub Actions](https://github.com/prasong-me/iris-core-runtime/actions)
- **เข้าใช้งาน:** [Web Console](https://prasong-me.github.io/iris-core-runtime/) • [Mobile / GitHub Actions Console](https://prasong-me.github.io/iris-core-runtime/command.html) • [Native MCP endpoint เดิม](https://iris-core-runtime.vercel.app/mcp)
- **บริบทและหลักฐาน:** [สารบัญวิจัยกลาง](SUMMARY.md) • [ผลวิจัยร่วม ChatGPT + Gemini](2026-12-28-durable-execution-receipt.md) • [Workflow Manual / Resume Gate](https://github.com/0816155422/project-workflow-manual) เป็นอีก repo ไม่ใช่ตัว deploy ของ IRIS Core

## เส้นทางเดินงาน

```text
ChatGPT Personal ── OAuth ──► MCP Runtime ─┐
Web / Mobile ── HTTP (โหมดเดิม) ──► API ──┤
                                         ├──► ขอบเขตงาน (scope) ──► owner state / evidence
GitHub Actions Console ──► Runner เดิม ───┤         │
   receipt กลับจาก owner ◄── readback ────┘         ├──► อ่านผลเดิม → ตัดสินงานถัดไป
                                                    └──► แยกถ้ายังไม่รู้ผล: อ่าน Receipt ก่อนส่งซ้ำ

Supabase Cron เดิม ──► Edge Worker ──► งานเดิมในคิว ──► ผล + หลักฐานใน Storage เดิม
                                      ▲                          │
                                      └── retry เฉพาะ feed ที่ยังขาดจากผลที่จับคู่ได้

แหล่งค้นคว้า / ChatGPT / Gemini ──► GitBook กลาง ──► งานแก้ใน repo จริง ──► CI ──► release
```

ลูกศรที่มาบรรจบไม่ได้แปลว่าใช้สิทธิ์หรือ scope เดียวกัน: GitHub Actions มี scope และ OIDC ของตัวเอง; Worker มีสิทธิ์ของงานเบื้องหลัง; MCP/HTTP ใช้ OAuth หรือการยืนยันที่เปิดไว้สำหรับ Runtime. เลข Receipt ไม่ใช่ token และไม่เปลี่ยนสิทธิ์ของผู้รับ.

## ไปที่ส่วนไหนเมื่อจะทำอะไร

| ส่วน / เจ้าของ | ทางเข้าจริงและต้นทาง | สิ่งที่ส่งต่อ |
| --- | --- | --- |
| **Native ChatGPT Personal** | ใช้ Remote MCP OAuth ที่ `https://iris-core-runtime.vercel.app/mcp`; [health](https://iris-core-runtime.vercel.app/health), [tool catalog](https://iris-core-runtime.vercel.app/tools), [OAuth discovery](https://iris-core-runtime.vercel.app/.well-known/oauth-protected-resource) | เรียก `iris_state(scope_id, limit)` เพื่ออ่าน snapshot จาก owner. ส่วนเซิร์ฟเวอร์ยืนยันตอบ HTTP 200; ยังไม่ยืนยันการเชื่อมจากบัญชี Personal: [ข้อกำหนด Custom MCP ใน ChatGPT](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt) ระบุ Workspace Business/Enterprise/Edu สำหรับการสร้างตัวเชื่อมแบบนี้; เซสชัน Personal เดิมหมดอายุ ไม่ใช้ปลั๊กอินคนละ Workspace แทน. ใช้หน้า Web/Mobile เดิมได้โดยไม่ต้องย้ายบัญชี ChatGPT. |
| **Local MCP / Secure MCP Tunnel** | [OpenAI Secure MCP Tunnel](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels) • Platform organization เจ้าของงานเดิม | Local MCP เดิม initialize และค้นพบ 4 tools, เรียก discover_capabilities สำเร็จ; local state ไม่ใช่ owner ledger ของ Runtime โดยอัตโนมัติ. การเชื่อม Personal ผ่าน Tunnel ต้องผ่าน Platform org และยืนยันบัญชีเจ้าของก่อนสร้าง runtime key ที่อนุมัติแล้ว; ไม่มีการเผยแพร่ key/tunnel secret. Native remote HTTPS MCP ด้านบนเป็นอีกทางเดิมที่พร้อมใช้งาน ไม่ใช่หลักฐานว่า Local Tunnel เชื่อมแล้ว. |
| **Web / Mobile** | [Pages เดิม](https://prasong-me.github.io/iris-core-runtime/) • [หน้า Command](https://prasong-me.github.io/iris-core-runtime/command.html) • [source web/](https://github.com/prasong-me/iris-core-runtime/tree/main/web) | รักษา `evidence_id` คู่กับ endpoint/scope; อ่าน state เดิมเมื่อผลหาย ไม่สั่งงานใหม่. [PR เว็บ #28](https://github.com/prasong-me/iris-core-runtime/pull/28) ผ่าน CI และรวม [main d23b463](https://github.com/prasong-me/iris-core-runtime/commit/d23b4633cce92cc1c344a55b995494cc35a8c82e) แล้ว; [Pages deployment ผ่าน](https://github.com/prasong-me/iris-core-runtime/actions/runs/52480676009) และเว็บที่เผยแพร่จริงเสิร์ฟไฟล์กู้ Receipt แล้ว. [PR #32](https://github.com/prasong-me/iris-core-runtime/pull/32) รวมและ [Pages deploy ผ่าน](https://github.com/prasong-me/iris-core-runtime/actions/runs/52482602216); หน้า Command มีตัวนำเข้า `iris-owner-receipt.json` แล้ว ใช้ artifact จาก Actions เดิมและส่ง Receipt กลับไปเลือก `resume` (การนำเข้าเป็นการตรวจรูปแบบท้องถิ่น ไม่ใช่ owner readback ใหม่). |
| **Runtime HTTP/MCP** | [api.py](https://github.com/prasong-me/iris-core-runtime/blob/main/iris_core_runtime/api.py) • [tools.py](https://github.com/prasong-me/iris-core-runtime/blob/main/iris_core_runtime/tools.py) • [OAuth](https://github.com/prasong-me/iris-core-runtime/blob/main/iris_core_runtime/oauth.py) | `/run`, `/command`, `/state/{scope_id}`, `/mcp`; Tool Catalog เดียวกัน. เลือก route ฝั่ง deployment ไม่ใช่จากผู้เรียก. Health ผ่านไม่ได้แปลว่าผลทุกงานหรือ OAuth Personal ผ่าน. |
| **Run on demand ผ่าน GitHub** | [Workflow เดิม](https://github.com/prasong-me/iris-core-runtime/actions/workflows/autonomous-worker.yml) • [ตัวเชื่อม Actions](https://github.com/prasong-me/iris-core-runtime/blob/main/continuity_kernel/runtime/actions_adapter.py) • [รันที่มี owner-readback ผ่าน](https://github.com/prasong-me/iris-core-runtime/actions/runs/52341540628) | `read-state`, `resume-reconstruct`, `resume`, `verify`. จาก Run Summary เก็บ `scope_id, work_id, sequence, entry_hash` + `action_sha256`. `resume` อ่านผลเดิมตรง Receipt ไม่สั่งงานก่อนหน้าซ้ำ. ผล Actions scope นี้ไม่ใช่ผลของ Worker production queue. [PR #29](https://github.com/prasong-me/iris-core-runtime/pull/29) รวม main แล้ว: [รันจริงบน main ผ่านทั้งงานและ owner readback](https://github.com/prasong-me/iris-core-runtime/actions/runs/52480706547); workflow เดิมส่ง metadata ใน artifact `iris-owner-receipt` (ไฟล์ `iris-owner-receipt.json`); ให้ใช้ Run Summary / GitHub Actions read access ที่มี ไม่วาง token ใน Pages. |
| **Continuity Kernel / Resume** | [continuity_kernel/](https://github.com/prasong-me/iris-core-runtime/tree/main/continuity_kernel) • [การเชื่อม CK](https://github.com/prasong-me/iris-core-runtime/blob/main/docs/CONTINUITY-KERNEL-INTEGRATION.md) • [Resume source](https://github.com/prasong-me/iris-core-runtime/blob/main/iris_core_runtime/resume.py) | Context/source กับ checkpoint ที่อ่านกลับได้. CK checkpoint ไม่ใช่ IRIS evidence ledger และไม่ใช่ Resume Gate ของ Workflow Manual. |
| **งานเบื้องหลังและการเลือกงานรอบถัดไป** | [Edge Worker เดิม](https://github.com/prasong-me/iris-core-runtime/tree/main/supabase/functions/iris-autonomous-worker) • [Cron source](https://github.com/prasong-me/iris-core-runtime/blob/main/supabase/operations/iris_autonomous_worker_schedule.sql) • [PR release #27](https://github.com/prasong-me/iris-core-runtime/pull/27) | v4 ผ่าน Cron จริง; v5 จาก [PR #30](https://github.com/prasong-me/iris-core-runtime/pull/30) แก้ตรวจ ledger เกินเพดานเดิม. v6 จาก [PR #31](https://github.com/prasong-me/iris-core-runtime/pull/31) ACTIVE; Cron หลัง deploy 15:35 น. สำเร็จครบ 5 งาน (news 2, ledger verify 3); source RSS ว่างที่ตรวจรูปแบบถูกต้องเป็นผล 0 รายการ ไม่ใช่ failure ให้กู้ซ้ำ. งานเก็บข่าวและ verify ledger แยกหน้าที่; ชุดเดิมเลือกรอบกู้จากผลเจ้าของงานที่ตรง scope/job/attempt. Receipt ที่ไม่มีความสัมพันธ์กับงานปัจจุบันไม่ถูกนับเป็นผลใหม่. |
| **เจ้าของ State / Storage** | [Gateway เดิม](https://github.com/prasong-me/iris-core-runtime/tree/main/supabase/functions/iris-runtime-gateway) • [ตัวอ่าน/เขียน Storage](https://github.com/prasong-me/iris-core-runtime/blob/main/iris_core_runtime/storage.py) • [Migration history](https://github.com/prasong-me/iris-core-runtime/tree/main/supabase/migrations) | IRIS ledger, job result, CK checkpoint แยกชนิด; อ่านด้วย scope และ Receipt ที่ตรงกัน. Raw output อยู่กับ owner; หน้าเว็บ/MCP/Actions recap ไม่เปิด raw หรือยกระดับสิทธิ์. งาน verify เดิมติดเพดาน 10,000 แถว; Owner RPC แบบอ่านอย่างเดียวตรวจเกินเพดานเดิมผ่านแล้วด้วยสิทธิ์ Worker เดิม และ Worker v5 ผูก RPC แล้ว; เฉพาะสิทธิ์ Worker เดิม เรียกได้ ไม่เปิดให้ anon/authenticated. |
| **Worker ทางเลือก (Python)** | [autonomous.py](https://github.com/prasong-me/iris-core-runtime/blob/main/iris_core_runtime/autonomous.py) • [งานวิจัย R61](2026-12-29-existing-news-owner-selective-recovery.md) | เป็น worker ทางเลือกใน repo ไม่ใช่ Cron production ที่ deploy อยู่. ห้ามนับผลแล็บหรือ patch ที่ยังไม่อยู่ main เป็นงาน production. |
| **Workflow Manual / Resume Gate** | [repo เดิม](https://github.com/0816155422/project-workflow-manual) • [workflow เดิม](https://github.com/0816155422/project-workflow-manual/actions) | เข้า Resume Gate จริงตามระบบก่อนอ้างว่างานผ่าน Gate. การอ่านหน้า repo/GitHub API แทนไม่ได้. แยก Notion inventory, Course pipeline และ IRIS Core; ไม่ย้ายสถานะข้ามบัญชีหรือสร้าง Gate ซ้ำ. |
| **วิจัยและส่งเข้าโค้ดจริง** | [README วิจัยกลาง](README.md) • [SUMMARY](SUMMARY.md) • [Runtime main](https://github.com/prasong-me/iris-core-runtime/tree/main) | ค้นทุกส่วนของรอบร่วมกัน แยกข้อเท็จจริง/สิ่งอนุมาน/สิ่งยังไม่รู้ แล้วส่งต่อหลักฐานเป็นวงจร. หลักปฏิบัติวิจัยไม่ใช่คำสั่งปรับโครงสร้างระบบ. งานแก้ลง repo จริงพร้อม CI/release; GitBook บันทึกเหตุผลและลิงก์ ไม่ใช่ต้นแบบแทนงาน. |

## ถ้าหาผลไม่เจอ ให้เดินตามหลักฐาน ไม่เริ่มใหม่

1. **หา Repo / งาน:** เปิด main และ PR ของส่วนที่ต้องการจากตาราง ถ้างานอยู่ GitBook อย่างเดียว ถือเป็นหลักฐาน/งานวิจัย ไม่ใช่โค้ดที่ติดตั้ง.
2. **หา State:** ใช้ endpoint และ scope เดิม. Web/MCP ใช้ Evidence ID เดิม; Actions ใช้ Receipt จาก Run Summary และเลือก `resume`. ถ้าข้อมูลใน snapshot มาไม่ครบ ไม่ตีความว่าไม่เคยรัน.
3. **หาเจ้าของ:** เช็กว่าต้องอ่าน IRIS evidence, CK checkpoint หรือ autonomous job result. หาให้ถูก owner ก่อนแก้; ไม่ย้ายข้อมูลหรือพึ่งข้อมูลในแชต.
4. **แก้ที่ต้นทาง:** ถ้ารันไม่ได้เพราะโค้ด/ข้อมูลของระบบเดิม ให้แก้ส่วนที่ล้มเหลวใน repo จริงและกลับมาใช้ผลเดิม. ถ้าติดสิทธิ์หรือ session ให้แยกว่าส่วนไหนออนไลน์จริงและส่วนไหนต้องยืนยันจากบัญชีเจ้าของ ไม่ข้ามบัญชี ไม่ขอรหัสในแชต.
5. **ส่งต่อการทำงาน:** ใช้ผลและขอบเขตเดิม → เลือกงานถัดไปตามผล → บันทึกผลที่ owner → อ่านกลับ → เชื่อมหลักฐานเป็นลิงก์จากหน้านี้. ไม่ต้องตรวจงานเดียวกันหลายฝั่งโดยไม่ส่งต่อสิ่งที่ได้.

**หลักคงเดิม:** Storage Lifecycle 1–3 เป็นฐานเดิมที่รักษาไว้; IRIS Workflow Lifecycle 4–10 ประสานงานและ Gate แยกบทบาท; IRIS Adapter ต่อสภาพแวดล้อมตามสัญญา. AI เป็นผู้ประมวลผล ไม่ใช่เจ้าของ state, หลักฐาน หรือสิทธิ์. งานแยกส่วนเดินคู่ขนาน แต่ผลและ Receipt ต้องกลับเข้าเส้นทางร่วมกัน.
