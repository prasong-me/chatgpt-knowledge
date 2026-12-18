# KB: คู่มือระบบ OpenAI IRIS Central Memory Plugin & ChatGPT Library (v1.1.2)

- **หมวดหมู่:** 06_Knowledge_Base (AI Architecture & Plugin Deployment)
- **วันที่สร้าง:** 2026-12-18
- **เอกสารอ้างอิงต้นฉบับ:** `01-IRIS-Central-Memory-Baseline` (ไม่แก้ไขไฟล์ต้นฉบับ)
- **Google Drive Staging Backend:** `IRIS-Central-Memory-Backend` (Folder ID: `1NcWfCeQb5c8Eo8l4xDC9a-GDTLzeHkCL`)
- **แพ็กเกจส่งงาน:** `iris-chatgpt-library-v1.1.2.zip` (20 ไฟล์)

---

## 1. ภาพรวมสถาปัตยกรรม (Stateless Worker Model)

ระบบนี้ออกแบบให้ **ChatGPT (Web, แอปมือถือ iOS/Android) และ Codex** ทำหน้าที่เป็น **Stateless AI Worker** ที่เชื่อมต่อเข้ากับหน่วยความจำกลางเดียวกันบน Google Drive ผ่าน FastMCP Server และ REST API:

- **Single Source of Truth:** ทุกแพลตฟอร์มอ่านความจริงจาก Backend กลางชุดเดียวกัน (Backend ชนะประวัติแชทเมื่อเกิด `STATE_CONFLICT`)
- **Append-Only (`PROPOSED`):** การบันทึกข้อมูลใหม่จาก AI จะสร้างไฟล์ JSON ใหม่ในสถานะ `PROPOSED` เสมอ ไม่ลบหรือเขียนทับเอกสารต้นฉบับ (`LOCKED`)
- **5 หน่วยความจำมาตรฐาน (IRIS Units 01–05):**
  - `Unit 01`: `01_System_Baseline_Identity` (กฎกลางและโครงสร้างระบบ)
  - `Unit 02`: `02_Canonical_State_Task_Registry` (สถานะงานและการตัดสินใจ)
  - `Unit 03`: `03_Context_Bundle_Continuity_Log` (สรุปบริบทส่งต่องาน `ContextBundle`)
  - `Unit 04`: `04_Evidence_Verification_Ledger` (หลักฐานและผลตรวจสอบหน้างาน)
  - `Unit 05`: `05_Migration_Readiness_Checklist` (เกณฑ์ความพร้อมก่อนย้ายขึ้น GitHub)

---

## 2. Shell Runtime & Prerequisites (ข้อกำหนดสภาพแวดล้อม)

> **สำคัญ:** ห้ามทึกทักสภาพแวดล้อมปลายทาง ต้องตรวจสอบเวอร์ชันและ Dependencies ก่อนรันคำสั่งเสมอ

- **Shell Runtime:** GNU Bash `4.0+` (Linux / Google Cloud Shell) หรือ Zsh (macOS)
  - *หมายเหตุสำหรับ Windows PowerShell 7+:* เปลี่ยน `export VAR=val` เป็น `$env:VAR="val"` และเปลี่ยน `\` ท้ายบรรทัดเป็น `` ` ``
- **Dependencies ตามรูปแบบการ Deploy:**
  - **แบบ Google Cloud Run (แนะนำ — ไม่ต้องมี VPS/Docker ในเครื่อง):** `gcloud` (Google Cloud SDK), `openssl`, `curl`
  - **แบบ VPS + Caddy Auto HTTPS:** Docker Engine `24.0+` (`docker`), Docker Compose v2 (`docker compose`)
  - **แบบรันตรงด้วย Poetry:** Python `3.11+`, `poetry` (แพ็กเกจ: `mcp[cli]`, `uvicorn`, `starlette`, `google-api-python-client`, `google-auth`, `google-auth-httplib2`)
  - **แบบแพ็ก ZIP อัปโหลด:** `zip`
- **สิทธิ์ Google Drive:** ต้องกด **Share** โฟลเดอร์ `IRIS-Central-Memory-Backend` (`1NcWfCeQb5c8Eo8l4xDC9a-GDTLzeHkCL`) ให้กับอีเมลใน `service-account.json` ด้วยสิทธิ์ **Editor**

---

## 3. วิธี Deploy เซิร์ฟเวอร์ (เลือก 1 วิธี)

### วิธีที่ A: Deploy ขึ้น Google Cloud Run (คำสั่งเดียวจบ — ได้ HTTPS อัตโนมัติ)
```bash
# รันบน GNU Bash 4.0+ (Linux / Google Cloud Shell) หรือ Zsh (macOS)
chmod +x scripts/deploy_cloudrun.sh
PROJECT_ID="[ใส่_GCP_PROJECT_ID]" \
SA_KEY_PATH="/secure/path/service-account.json" \
./scripts/deploy_cloudrun.sh
```
- สคริปต์จะสร้าง/อัปเดต Secret ใน Secret Manager (`iris-api-token` และ `iris-drive-sa-key`), ตั้งค่า IAM, Deploy ไปยัง `asia-southeast1` (Port 8000) และทดสอบ `/health` ให้ทันที

### วิธีที่ B: Deploy บน VPS ด้วย Docker Compose + Caddy Auto HTTPS
```bash
cp .env.example .env
mkdir -p secrets && cp /path/to/service-account.json secrets/service-account.json
# แก้ไข IRIS_DOMAIN และ IRIS_API_TOKEN ใน .env จากนั้นรัน:
docker compose up -d --build
curl -s https://[your-domain]/health
```

---

## 4. วิธีติดตั้งฝั่ง OpenAI (ChatGPT Web, Codex และแอปมือถือ)

### แบบที่ 1: ติดตั้งผ่าน OpenAI Plugin Creator (`@plugin-creator` / `$plugin-creator`)
1. เปิด **ChatGPT > Plugins > Add (+) > Add custom MCP server**
2. ใส่ URL `${SERVICE_URL}/mcp` พร้อมตั้งค่า **Bearer Token** (`IRIS_API_TOKEN`) และกด **Create as a plugin**
3. คัดลอก Technical ID ที่ขึ้นต้นด้วย `plugin_asdk_app_...` จากแถบ URL
4. เรียก `@plugin-creator` (ChatGPT) หรือ `$plugin-creator` (Codex) แล้วระบุ ID ดังกล่าวพร้อมแนบ `skills/iris-memory/SKILL.md`
5. ตรวจสอบไฟล์ `.app.json`, `.codex-plugin/plugin.json` และติดตั้งทดสอบจาก Personal Marketplace (หรือรัน `./scripts/pack_plugin_zip.sh` เพื่ออัปโหลดผ่าน Admin Console)

### แบบที่ 2: สร้าง Custom GPT Actions สำหรับทีมงานบนมือถือที่ไม่มี PC (iOS / Android)
1. ไปที่ **ChatGPT > Explore GPTs > + Create > Configure**
2. วางเนื้อหาจาก `skills/iris-memory/SKILL.md` ลงในช่อง **Instructions**
3. กด **Create new action** แล้ววางเนื้อหาจาก `mobile/openapi_chatgpt_action.yaml` โดยเปลี่ยน `url: https://[your-domain]` เป็น `${SERVICE_URL}` (**ห้ามมี `/` ปิดท้าย**)
4. ตั้งค่า **Authentication > API Key > Auth Type: Bearer** แล้วใส่ `IRIS_API_TOKEN`
5. กด **Test** (`searchMemory` ต้องได้ `200 OK`) แล้วกด **Save** และแชร์ลิงก์ให้ทีมเปิดใช้ใน **แอป ChatGPT บนมือถือ** ได้ทันที

---

## 5. ชุดคำสั่ง Prompt สั่งงานบนมือถือสำหรับทีมงาน

1. **เริ่มงาน / รับช่วงต่อ:**
   > ช่วยค้นหา ContextBundle ล่าสุดใน Unit 03 และสถานะงานปัจจุบันใน Unit 02 แล้วสรุปให้หน่อยว่าตอนนี้เป้าหมายคืออะไร และงานค้างที่ต้องทำต่อมีอะไรบ้าง
2. **ค้นหาความรู้เดิม:**
   > ช่วยค้นหาข้อมูลเรื่อง [ระบุชื่อเรื่อง/โปรเจกต์] จากหน่วยความจำกลาง IRIS แล้วอ่านสรุปประเด็นสำคัญให้หน่อย พร้อมระบุชื่อไฟล์อ้างอิงด้วย
3. **บันทึกข้อเสนอใหม่ (Unit 02):**
   > ช่วยบันทึกข้อมูลนี้เป็นรายการใหม่ (สถานะ PROPOSED) ลงใน Unit 02 หัวข้อ: [หัวข้อ] รายละเอียด: [รายละเอียด]
4. **บันทึกหลักฐานหน้างาน (Unit 04):**
   > ช่วยบันทึกหลักฐานการตรวจสอบหน้างานลงใน Unit 04 (สถานะ PROPOSED) หัวข้อ: [ไซต์งาน/อุปกรณ์] ผลการตรวจสอบ: [ผลทดสอบและเวลา]
5. **สรุปส่งต่องานก่อนปิดแอป (Unit 03):**
   > ก่อนจบแชทนี้ ช่วยสรุป ContextBundle แล้วบันทึกลง Unit 03 ให้หน่อย โดยระบุเป้าหมายปัจจุบัน สิ่งที่ยืนยันแล้ว งานที่ยังค้างอยู่ และขั้นตอนถัดไปให้ครบถ้วน

---

## 6. ข้อควรระวังด้านความปลอดภัยและการแก้ปัญหาเบื้องต้น
- **ห้ามนำ `service-account.json` หรือ `.env` ขึ้น Git / Docker Image** (ตรวจสอบ `.gitignore` และ `.dockerignore` ทุกครั้ง)
- **ติด `401 Unauthorized`:** ตรวจสอบว่าเลือก Auth Type เป็น `Bearer` และไม่มีช่องว่างเกินมาใน `IRIS_API_TOKEN`
- **แอปมือถือไม่ดึงข้อมูล:** ตรวจสอบว่าได้กดปุ่ม **Confirm / Allow** เมื่อแอปขออนุญาตเชื่อมต่อ API แล้ว
- **Cold Start บน Cloud Run:** หากใช้ `--min-instances=0` การเรียกครั้งแรกอาจใช้เวลา 2–5 วินาที รอบถัดไปจะตอบสนองตามปกติ
