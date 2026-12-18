# KB: สคริปต์ตรวจสอบสถานะอุปกรณ์เครือข่ายและพอร์ต (Network Health Check)

- **หมวดหมู่:** 06_Knowledge_Base (Automation & Monitoring Scripts)
- **วันที่สร้าง:** 2026-12-18
- **วัตถุประสงค์:** ตรวจสอบการเชื่อมต่อ ICMP (Ping) และสถานะพอร์ต TCP สำคัญ (เช่น SSH, HTTPS, BGP) ของอุปกรณ์เครือข่ายหรือเซิร์ฟเวอร์ใน Data Center พร้อมบันทึก Log แบบมี Timestamp

---

## 1. Shell Runtime & Prerequisites (ข้อกำหนดสภาพแวดล้อม)

> **สำคัญ:** ห้ามทึกทักสภาพแวดล้อมปลายทาง ต้องตรวจสอบเงื่อนไขต่อไปนี้ก่อนรันสคริปต์เสมอ

- **Shell Runtime:** GNU Bash เวอร์ชัน `4.0` ขึ้นไป (`#!/usr/bin/env bash`)
- **ระบบปฏิบัติการที่รองรับ:** Linux (Ubuntu, Debian, RHEL/CentOS, Rocky Linux)
  - *หมายเหตุสำหรับ macOS:* ค่าเริ่มต้นของ macOS ใช้ Bash 3.2 และ `ping` ใช้พารามิเตอร์ต่างจาก Linux เล็กน้อย หากต้องการรันบน macOS ต้องติดตั้ง GNU Bash (`brew install bash`) และปรับแฟล็ก `-W` ของ `ping`
- **Dependencies ที่จำเป็นต้องมีในระบบ:**
  1. `ping` (จากแพ็กเกจ `iputils-ping` บน Linux)
  2. `nc` (Netcat — จากแพ็กเกจ `netcat-openbsd` หรือ `nmap-ncat`)
  3. `date` (จาก GNU `coreutils` — มีมาให้เป็นมาตรฐานบน Linux)
- **สิทธิ์การใช้งาน (Permissions):** ผู้ใช้ทั่วไปสามารถรันได้ (ไม่ต้องใช้ `root`/`sudo`) เพียงกำหนดสิทธิ์ Executable ด้วยคำสั่ง `chmod +x net_health_check.sh`

---

## 2. โค้ดสคริปต์ (`net_health_check.sh`)

```bash
#!/usr/bin/env bash
# ==============================================================================
# Script Name   : net_health_check.sh
# Description   : Check ICMP reachability and TCP port status for network hosts
# Shell Runtime : GNU Bash 4.0+ (Linux)
# Dependencies  : ping (iputils-ping), nc (netcat-openbsd / nmap-ncat), date
# ==============================================================================

set -euo pipefail

# --- Configuration ---
# รูปแบบ: "IP_OR_HOSTNAME:PORT"
TARGETS=(
  "8.8.8.8:53"
  "1.1.1.1:443"
  "192.168.1.1:22"
)
PING_COUNT=2
TIMEOUT_SEC=2
LOG_FILE="net_health_$(date +%Y%m%d_%H%M%S).log"

# --- Pre-flight Dependency Check ---
check_dependencies() {
  local missing=()
  for cmd in ping nc date; do
    if ! command -v "$cmd" >/dev/null 2>&1; then
      missing+=("$cmd")
    fi
  done

  if (( ${#missing[@]} > 0 )); then
    echo "[ERROR] ไม่พบคำสั่งที่จำเป็น: ${missing[*]}" >&2
    echo "กรุณาติดตั้งแพ็กเกจที่ขาด (เช่น sudo apt install iputils-ping netcat-openbsd) ก่อนรันใหม่" >&2
    exit 1
  fi
}

# --- Main Health Check ---
run_check() {
  local timestamp
  timestamp="$(date '+%Y-%m-%d %H:%M:%S')"
  echo "=== Network Health Check Started: ${timestamp} ===" | tee -a "$LOG_FILE"

  for entry in "${TARGETS[@]}"; do
    local host="${entry%%:*}"
    local port="${entry##*:}"
    local ping_status="FAIL"
    local port_status="CLOSED/FILTERED"

    # 1. ICMP Ping Check (Linux syntax)
    if ping -c "$PING_COUNT" -W "$TIMEOUT_SEC" "$host" >/dev/null 2>&1; then
      ping_status="OK"
    fi

    # 2. TCP Port Check via Netcat
    if nc -z -w "$TIMEOUT_SEC" "$host" "$port" >/dev/null 2>&1; then
      port_status="OPEN"
    fi

    printf "[%s] Host: %-15s | Ping: %-4s | TCP/%-5s: %s\n" \
      "$(date '+%H:%M:%S')" "$host" "$ping_status" "$port" "$port_status" | tee -a "$LOG_FILE"
  done

  echo "=== Completed. Log saved to: ${LOG_FILE} ===" | tee -a "$LOG_FILE"
}

check_dependencies
run_check
```

---

## 3. วิธีนำไปใช้งานจริง

1. บันทึกโค้ดด้านบนเป็นไฟล์ชื่อ `net_health_check.sh`
2. แก้ไขรายการ IP และพอร์ตในตัวแปร `TARGETS` ให้ตรงกับอุปกรณ์หน้างาน
3. กำหนดสิทธิ์และสั่งรันบน Linux Bash:
   ```bash
   chmod +x net_health_check.sh
   ./net_health_check.sh
   ```

---

## 4. ข้อควรระวัง (Watch Out For)

- **Firewall บล็อก ICMP:** อุปกรณ์บางตัวใน Data Center ปิดการตอบกลับ Ping (ICMP) แต่พอร์ต TCP (เช่น 22 หรือ 443) ยังเปิดใช้งานได้ สคริปต์นี้จึงแยกเช็กทั้ง 2 ส่วนออกจากกัน
- **การเชื่อมต่อผ่าน Jump Host / Bastion:** ควรตรวจสอบเวอร์ชันของ Bash บน Jump Host ด้วยคำสั่ง `bash --version` ก่อนรันทุกครั้ง
