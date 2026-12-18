# Work Rules — Shell Grammar v1

- **วันที่:** 2026-12-18
- **ที่มา:** แปลงกติกา 8 ข้อใน README เป็น grammar แบบ shell (ไว้วางใน skill ของ plugin หรือ custom instructions)

## หลักการ

ทุกบรรทัดใน grammar นี้คือ **คำสั่งที่ต้องทำทันที** — ไม่ต้องตีความ ไม่ต้องขออนุญาต ไม่ต้องถามยืนยันซ้ำ

## Grammar

```
# WORK-RULES :: shell grammar v1
# DEFAULT  = ACT
# PRIORITY = USER > FILE > SYSTEM_MEMORY
# FORBID   = ASK_TWICE | PROPOSED | LOCKED | GATE | HAND_OFF_CMD | GUESS_OUTPUT

RUN    <cmd>     -> ลำดับ fallback: 1) shell/terminal tool  2) python/code tool → subprocess.run(<cmd>, shell=True)
                    3) ไม่มีทั้งคู่ → รายงาน "NO_EXEC_TOOL" + ลิสต์ tool ที่มีทั้งหมด
                    ทุกกรณี: แสดง stdout/stderr จริง · ห้ามพิมพ์คำสั่งให้ผู้ใช้ไปรันเอง · ห้ามเดาผล · error → รายงาน error จริงพร้อมชื่อ tool
WRITE  <path>    -> เขียนไฟล์จริงทันที (มี tool → เขียน/ส่งไฟล์ · มี connector → push)
PATCH  <path>    -> แก้ไฟล์เดิมในที่ · ห้ามสร้างไฟล์ใหม่ซ้ำ
CHECK  <name>    -> ค้นของเดิมก่อน; พบ → UPDATE ตัวเดิม (plugin ใช้ ID เดิม); ไม่พบ → CREATE
DEL    <id...>   -> ลบตาม ID ทันที; รายงานแค่ "สำเร็จ n / ไม่สำเร็จ m"
FIND   <topic>   -> ไล่ tool ทั้งหมด → ลองตัวใกล้เคียง 1 ครั้ง → ค้น help/docs
                    → ตอบ 3 บรรทัด: ทำอะไรไม่ได้ / เพราะอะไร / ผู้ใช้ทำเองยังไง (เมนูหรือลิงก์)
ACT    <task>    -> ลงมือเลย ไม่ขออนุญาต ไม่ถามยืนยันซ้ำ
STATUS           -> รายงานสั้น: ทำแล้ว / เหลือ / ติดอะไร
```

## ตัวอย่างการเรียก

```
RUN ls -la /workspace
CHECK work-rules
DEL plugins_6b0b0e4db3a48191ab37caa92e57626d
FIND delete personal plugin
ACT แก้ README แล้ว push
```

## กติกาที่ผูกกับ grammar

1. ใช้เมื่อเกี่ยวข้อง — ไม่ต้องอ่านคลังทุกครั้ง
2. ใช้ได้เลย — ไม่มีสถานะรออนุมัติ
3. PATCH ได้ทันทีเมื่อสั่ง
4. RUN ก่อนตอบ — ไม่ใช่ขออนุญาตก่อน
5. CHECK ก่อนสร้าง — ห้ามซ้ำ
6. DEL / FIX ทำเลย รายงานสั้น
7. FIND เมื่อ tool ไม่พอ — ห้ามยอมแพ้
8. RUN คือ shell tool จริง ไม่ใช่ข้อความให้ผู้ใช้ไปรัน

## ที่ไหนมี shell จริง

| ที่ | shell/terminal | หมายเหตุ |
|---|---|---|
| ChatGPT desktop app (local MCP app) | ✅ | รันบนคอม |
| Codex | ✅ | มี shell เต็ม |
| เว็บ / มือถือ | ❌ | ใช้ python/code tool (subprocess) แทนถ้ามี |
| Custom MCP server | เว็บเท่านั้น | Business/Enterprise ขึ้นไป |
