# KB: สคริปต์ตรวจสอบสถานะ Google Cloud Run (`check_cloudrun_status.sh`)

- **หมวดหมู่:** 06_Knowledge_Base (Cloud & Monitoring Scripts)
- **วันที่สร้าง:** 2026-12-18
- **ระบบที่เกี่ยวข้อง:** `iris-mcp-server` (Google Cloud Run — Region `asia-southeast1`)
- **วัตถุประสงค์:** ตรวจสอบสถานะ Ready/Revision ของ Cloud Run, ทดสอบความเร็วตอบกลับ (Latency) ของ `/health`, ตรวจสอบระบบป้องกัน `Bearer Token` (`401` / `200`) และดึง Error Log ล่าสุดอัตโนมัติหากพบปัญหา

---

## 1. Shell Runtime & Prerequisites (ข้อกำหนดสภาพแวดล้อม)

> **สำคัญ:** ต้องตรวจสอบ Shell Runtime และ Dependencies ก่อนรันทุกครั้ง ห้ามทึกทักสภาพแวดล้อมปลายทาง

- **Shell Runtime:** GNU Bash เวอร์ชัน `4.0` ขึ้นไป (`#!/usr/bin/env bash`) บน Linux หรือ **Google Cloud Shell**
  - *หมายเหตุสำหรับ macOS:* ค่าเริ่มต้นของ macOS คือ Bash 3.2 หากต้องการรันควรติดตั้ง GNU Bash ผ่าน Homebrew (`brew install bash`)
- **Dependencies ที่จำเป็น:**
  1. `gcloud` (Google Cloud SDK — ต้องล็อกอินด้วย `gcloud auth login` แล้ว)
  2. `curl` (สำหรับทดสอบ HTTP Endpoint และวัดค่า Latency)
  3. `date` (จาก GNU `coreutils` หรือมาตรฐานระบบ)
- **Dependency เสริม (ไม่บังคับ):** `jq` (ช่วยจัดรูปแบบ JSON ให้อ่านง่าย หากไม่มีสคริปต์จะแสดงผลดิบแทนโดยไม่ Error)
- **สิทธิ์การใช้งาน (Permissions):** รันด้วยสิทธิ์ผู้ใช้ทั่วไปได้ทันที (ไม่ต้องใช้ `sudo`) เพียงกำหนด `chmod +x check_cloudrun_status.sh`

---

## 2. โค้ดสคริปต์ (`check_cloudrun_status.sh`)

```bash
#!/usr/bin/env bash
# ==============================================================================
# Script Name   : check_cloudrun_status.sh
# Description   : Check Google Cloud Run service status, /health latency,
#                 Bearer auth enforcement, and recent error logs on failure.
# Shell Runtime : GNU Bash 4.0+ (Linux / Google Cloud Shell)
# Dependencies  : gcloud (Google Cloud SDK), curl, date (optional: jq)
# Permissions   : chmod +x check_cloudrun_status.sh (no sudo required)
# ==============================================================================

set -euo pipefail

# --- Configuration (Override via Environment Variables) ---
SERVICE_NAME="${SERVICE_NAME:-iris-mcp-server}"
REGION="${REGION:-asia-southeast1}"
PROJECT_ID="${PROJECT_ID:-$(gcloud config get-value project 2>/dev/null || true)}"
IRIS_API_TOKEN="${IRIS_API_TOKEN:-}"
LOG_FILE="cloudrun_status_$(date +%Y%m%d_%H%M%S).log"

# --- Pre-flight Dependency Check ---
check_dependencies() {
  local missing=()
  for cmd in gcloud curl date; do
    if ! command -v "$cmd" >/dev/null 2>&1; then
      missing+=("$cmd")
    fi
  done

  if (( ${#missing[@]} > 0 )); then
    echo "[ERROR] ไม่พบคำสั่งที่จำเป็น: ${missing[*]}" >&2
    exit 1
  fi

  if [[ -z "$PROJECT_ID" ]]; then
    echo "[ERROR] ยังไม่ได้ตั้งค่า PROJECT_ID (ตั้งค่าด้วย: export PROJECT_ID=your-gcp-project)" >&2
    exit 1
  fi
}

log_msg() {
  echo "$1" | tee -a "$LOG_FILE"
}

check_cloudrun() {
  local has_error=0
  log_msg "============================================================"
  log_msg "Cloud Run Status Check: $(date '+%Y-%m-%d %H:%M:%S %z')"
  log_msg "Project: ${PROJECT_ID} | Region: ${REGION} | Service: ${SERVICE_NAME}"
  log_msg "============================================================"

  # 1. ตรวจสอบสถานะ Service & Revision บน Google Cloud Run
  local ready_status latest_rev service_url
  ready_status="$(gcloud run services describe "$SERVICE_NAME" \
    --project "$PROJECT_ID" --region "$REGION" \
    --format='value(status.conditions[type=Ready].status)' 2>/dev/null || echo "NOT_FOUND")"
  latest_rev="$(gcloud run services describe "$SERVICE_NAME" \
    --project "$PROJECT_ID" --region "$REGION" \
    --format='value(status.latestReadyRevisionName)' 2>/dev/null || echo "NONE")"
  service_url="$(gcloud run services describe "$SERVICE_NAME" \
    --project "$PROJECT_ID" --region "$REGION" \
    --format='value(status.url)' 2>/dev/null || true)"

  log_msg "[1] Ready Condition : ${ready_status}"
  log_msg "    Latest Revision : ${latest_rev}"
  log_msg "    Service URL     : ${service_url:-N/A}"

  if [[ "$ready_status" != "True" || -z "$service_url" ]]; then
    log_msg "[FAIL] Service ไม่อยู่ในสถานะ Ready หรือไม่พบ Service"
    has_error=1
  else
    # 2. ทดสอบ /health และวัดค่า Latency
    local http_result http_code latency body
    http_result="$(curl -sS -m 15 -w "\n%{http_code}\n%{time_total}" "${service_url}/health" || echo -e "\n000\n0")"
    latency="$(echo "$http_result" | tail -n 1)"
    http_code="$(echo "$http_result" | tail -n 2 | head -n 1)"
    body="$(echo "$http_result" | sed '$d' | sed '$d')"

    log_msg "[2] Health Endpoint : HTTP ${http_code} | Latency: ${latency}s"
    if command -v jq >/dev/null 2>&1 && echo "$body" | jq . >/dev/null 2>&1; then
      echo "$body" | jq -c . | tee -a "$LOG_FILE"
    else
      log_msg "    Response Body   : ${body}"
    fi

    if [[ "$http_code" != "200" ]]; then
      log_msg "[FAIL] /health ไม่ตอบกลับ 200 OK"
      has_error=1
    fi

    # 3. ตรวจสอบ Auth Guard (ไม่มี Token ต้องได้ 401)
    local unauth_code
    unauth_code="$(curl -s -o /dev/null -m 10 -w "%{http_code}" "${service_url}/api/search?query=test" || echo "000")"
    log_msg "[3] Auth Guard Check (No Token): HTTP ${unauth_code} (ควรเป็น 401)"

    # 4. ทดสอบ End-to-End API + Google Drive
    if [[ -n "$IRIS_API_TOKEN" ]]; then
      local auth_code
      auth_code="$(curl -s -o /dev/null -m 15 -w "%{http_code}" \
        -H "Authorization: Bearer ${IRIS_API_TOKEN}" \
        "${service_url}/api/search?query=IRIS&page_size=1" || echo "000")"
      log_msg "[4] Authenticated API Check    : HTTP ${auth_code} (ควรเป็น 200)"
      if [[ "$auth_code" != "200" ]]; then
        has_error=1
      fi
    else
      log_msg "[4] Authenticated API Check    : SKIPPED (ไม่ได้ตั้งค่า IRIS_API_TOKEN)"
    fi
  fi

  # 5. ดึง Error Log ล่าสุด 10 รายการหากพบปัญหา
  if (( has_error > 0 )); then
    log_msg "------------------------------------------------------------"
    log_msg "[!] พบความผิดปกติ กำลังดึง Error Log ล่าสุด 10 รายการ:"
    gcloud logging read \
      "resource.type=\"cloud_run_revision\" AND resource.labels.service_name=\"${SERVICE_NAME}\" AND severity>=ERROR" \
      --project "$PROJECT_ID" \
      --limit 10 \
      --format='value(timestamp,severity,textPayload,jsonPayload.message)' | tee -a "$LOG_FILE"
    log_msg "บันทึก Log ไว้ที่: ${LOG_FILE}"
    exit 1
  fi

  log_msg "============================================================"
  log_msg "[OK] ระบบ Cloud Run ทำงานปกติ (บันทึก Log ไว้ที่: ${LOG_FILE})"
}

check_dependencies
run_check_status() {
  check_cloudrun
}
run_check_status
```

---

## 3. วิธีใช้งานจริง

```bash
chmod +x check_cloudrun_status.sh

# รันตรวจสอบพื้นฐาน
PROJECT_ID="[ใส่_GCP_PROJECT_ID]" ./check_cloudrun_status.sh

# รันตรวจสอบเต็มรูปแบบโดยดึง Token จาก Secret Manager (ไม่ทิ้งประวัติใน bash history)
PROJECT_ID="[ใส่_GCP_PROJECT_ID]" \
IRIS_API_TOKEN="$(gcloud secrets versions access latest --secret=iris-api-token)" \
./check_cloudrun_status.sh
```

---

## 4. ข้อควรระวัง
- **ความปลอดภัยของ Token:** หลีกเลี่ยงการพิมพ์ `IRIS_API_TOKEN` ตรงๆ ในคำสั่ง Terminal ควรดึงผ่าน `gcloud secrets versions access` เพื่อไม่ให้ค้างใน `.bash_history`
- **Cold Start:** หากตั้งค่า `--min-instances=0` การยิงครั้งแรกอาจมี Latency 2–5 วินาที ซึ่งเป็นปกติ และรอบถัดไปจะลดลงต่ำกว่า 0.5 วินาที
