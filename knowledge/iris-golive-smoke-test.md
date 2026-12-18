# KB: เช็กลิสต์ทดสอบหลัง Deploy (Go-Live Smoke Test) — IRIS Central Memory v1.1.2

- **หมวดหมู่:** 06_Knowledge_Base (Testing & Go-Live Verification)
- **วันที่สร้าง:** 2026-12-18
- **ระบบที่เกี่ยวข้อง:** `iris-mcp-server` (Google Cloud Run / Caddy HTTPS) + OpenAI ChatGPT Library (`iris-chatgpt-library-v1.1.2.zip`)
- **Backend อ้างอิง:** `IRIS-Central-Memory-Backend` (Folder ID: `1NcWfCeQb5c8Eo8l4xDC9a-GDTLzeHkCL`)

---

## 1. Shell Runtime & Dependencies (ข้อกำหนดสภาพแวดล้อมทดสอบ)

> **สำคัญ:** ต้องตรวจสอบ Shell Runtime และ Dependencies ก่อนรันคำสั่งทดสอบเสมอ

- **Shell Runtime:** GNU Bash `4.0+` (Linux / Google Cloud Shell) หรือ Zsh (macOS)
  - *หมายเหตุสำหรับ Windows PowerShell 7+:* ใช้ `$env:SERVICE_URL="..."` แทน `export` และเรียก `curl.exe` แทน `curl`
- **Dependencies ที่จำเป็น:**
  1. `curl` (สำหรับทดสอบ HTTP Endpoint และยืนยัน HTTP Status Code)
  2. `gcloud` (Google Cloud SDK — สำหรับดึง `IRIS_API_TOKEN` จาก Secret Manager อย่างปลอดภัย)
- **Dependency เสริม (ไม่บังคับ):** `jq` (จัดรูปแบบ JSON ให้อ่านง่ายขึ้น)

```bash
# ตั้งค่าตัวแปรก่อนเริ่มทดสอบ (ดึง Token จาก Secret Manager เพื่อไม่ให้ค้างใน history)
export SERVICE_URL="https://[ใส่_URL_จาก_Cloud_Run_หรือ_Caddy]"
export IRIS_API_TOKEN="$(gcloud secrets versions access latest --secret=iris-api-token)"
```

---

## 2. เช็กลิสต์ทดสอบ 5 ขั้นตอน (Pass / Fail Criteria)

### ขั้นตอนที่ 1: ตรวจสอบเซิร์ฟเวอร์และ HTTPS (Infrastructure Check)
- [ ] **Health Check ผ่าน 200 OK:** ต้องได้ `HTTP 200` และ JSON ที่มี `"status":"ok"` กับ `"version":"1.1.2"`
```bash
curl -i -s "${SERVICE_URL}/health"
```
- [ ] **SSL/HTTPS ถูกต้อง:** ไม่มีคำเตือน Certificate Error และเปิด `${SERVICE_URL}/health` ผ่านเบราว์เซอร์บนมือถือได้

### ขั้นตอนที่ 2: ตรวจสอบเกราะป้องกัน Bearer Token (Security Guard)
- [ ] **ยิงแบบไม่มี Token ต้องถูกบล็อก (`HTTP 401`):**
```bash
curl -s -o /dev/null -w "HTTP %{http_code}\n" "${SERVICE_URL}/api/search?query=IRIS"
```
- [ ] **ยิงด้วย Token ผิดต้องถูกบล็อก (`HTTP 401`):**
```bash
curl -s -o /dev/null -w "HTTP %{http_code}\n" \
  -H "Authorization: Bearer wrong-token-test" \
  "${SERVICE_URL}/api/search?query=IRIS"
```

### ขั้นตอนที่ 3: ทดสอบอ่านข้อมูลจริงจาก Google Drive (Read Test — Unit 01)
- [ ] **ค้นหาไฟล์ใน Unit 01 สำเร็จ (`HTTP 200`):** ต้องพบไฟล์ `01-IRIS-Central-Memory-Baseline`
```bash
curl -s -H "Authorization: Bearer ${IRIS_API_TOKEN}" \
  "${SERVICE_URL}/api/search?query=IRIS&unit_id=01"
```
- [ ] **อ่านเนื้อหาภาษาไทย (UTF-8) ได้ครบถ้วน:**
```bash
curl -s -H "Authorization: Bearer ${IRIS_API_TOKEN}" \
  "${SERVICE_URL}/api/read/[ใส่_FILE_ID_จากผลลัพธ์ด้านบน]"
```

### ขั้นตอนที่ 4: ทดสอบการเขียนแบบ Append-Only และ Handoff (Write Test — Unit 03 & 04)
- [ ] **บันทึกหลักฐานทดสอบลง Unit 04 (`PROPOSED`):** ต้องได้ `status: "appended"` และเห็นไฟล์ `PROPOSED_..._Smoke_Test.json` เพิ่มใหม่ใน Unit 04 โดยไม่ทับไฟล์เดิม
```bash
curl -s -X POST "${SERVICE_URL}/api/propose" \
  -H "Authorization: Bearer ${IRIS_API_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{"unit_id":"04","title":"Smoke_Test","content":"Go-Live verification passed.","source_platform":"smoke-test"}'
```
- [ ] **ทดสอบส่งต่องาน (`ContextBundle`) ลง Unit 03:**
```bash
curl -s -X POST "${SERVICE_URL}/api/handoff" \
  -H "Authorization: Bearer ${IRIS_API_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{"goal":"Verify IRIS v1.1.2 Go-Live","locked_decisions":["Cloud Run HTTPS active"],"pending_tasks":[],"next_step":"Onboard mobile team","source_platform":"smoke-test"}'
```

### ขั้นตอนที่ 5: ทดสอบใช้งานจริงบนแอป ChatGPT มือถือ (End-to-End Mobile Test)
- [ ] เปิดลิงก์ **IRIS Central Memory** ในแอป **ChatGPT (iOS / Android)**
- [ ] พิมพ์ *"ค้นหาข้อมูลใน Unit 01 แล้วสรุปกติกาหลักให้หน่อย"* -> กด **Confirm / Allow** -> แอปต้องอ่านจาก `01-IRIS-Central-Memory-Baseline` ได้จริง
- [ ] พิมพ์ *"บันทึกหลักฐานทดสอบลง Unit 04 หัวข้อ ทดสอบจากมือถือ"* -> ตรวจสอบใน Google Drive Unit 04 ว่ามีไฟล์ `PROPOSED_...json` ใหม่เกิดขึ้นจริง

---

## 3. ตารางแก้ปัญหาด่วนหากไม่ผ่านเกณฑ์

| อาการที่พบ | สาเหตุหลัก | วิธีแก้ทันที |
|---|---|---|
| ได้ `401 Unauthorized` ทั้งที่ใส่ Token | เลือก Auth Type ผิด หรือมีช่องว่างเกินใน Token | ตรวจใน Custom GPT/Plugin ว่าเลือก `Bearer` และไม่มีเว้นวรรคติดมา |
| ได้ `403` หรือค้นหา Unit 01 ไม่เจอไฟล์ | ยังไม่ได้แชร์โฟลเดอร์ให้ Service Account | กด Share โฟลเดอร์ `IRIS-Central-Memory-Backend` ให้อีเมล Service Account เป็น **Editor** |
| ได้ `500 Internal Server Error` | Secret mount ผิดพาธ หรือยังไม่ได้เปิด Drive API | รัน `./check_cloudrun_status.sh` เพื่อดึง Error Log 10 บรรทัดล่าสุด |
