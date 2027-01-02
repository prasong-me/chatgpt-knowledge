# IRIS Runtime — จุดรับช่วงงานจากห้องแชตปกติ

วันที่ 2 มกราคม 2570 (เวลาไทย)

## เป้าหมายและเจ้าของงาน

เจ้าของส่ง Event ครั้งเดียว ให้ Runtime และ Backend รับ Event จัดคิว มอบหมาย Step และเปลี่ยน State จากผลจริง ห้องแชตปกติใช้ตัวเชื่อม IRIS ของ ChatGPT โดยตรง เมื่อได้รับ Step ให้ทำเฉพาะหน้าที่ที่มอบหมายและคืนผลพร้อมตัวระบุ Step ผ่านสัญญาเดิมของ Runtime ให้ Runtime อ่านกลับและรับช่วง หน้าที่ทำงาน ตรวจสอบ แก้ไข และส่งมอบเป็นคนละ Step ผู้ตรวจเป็นอิสระจากผู้ทำหรือผู้แก้

## หลักฐานที่ยืนยันแล้ว

- ดึง `main` โดยตรงจาก GitHub ที่ commit `bfbc164085c8c3e811d0ca0cecbf0fe28de0a62e` ติดตั้ง dependencies เดิมจาก `requirements.txt` ใน Linux และตรวจ `/health` ของ Runtime ที่ติดตั้งได้ HTTP 200 โดยไม่มีการแก้ซอร์ส Runtime หรือ deploy ทับระบบจริง. [ซอร์สที่ติดตั้ง](https://github.com/prasong-me/iris-core-runtime/tree/bfbc164085c8c3e811d0ca0cecbf0fe28de0a62e)
- GitHub API คืน Release ว่างและ Actions artifacts ที่พบชื่อ `iris-owner-receipt` ซึ่งเป็นหลักฐานการรัน ไม่มีแพ็กติดตั้ง ChatGPT ในผลที่ตรวจ. [Workflow เจ้าของ Receipt](https://github.com/prasong-me/iris-core-runtime/blob/bfbc164085c8c3e811d0ca0cecbf0fe28de0a62e/.github/workflows/autonomous-worker.yml)
- ตัวเชื่อม IRIS ใน ChatGPT ห้องนี้เรียก `iris_ping` ได้ `ok` และ `iris_state` อ่าน scope `default` ได้พร้อม Ledger valid. ล่าสุดที่ตรวจมี `worker-job-9158-attempt-1` เวลา 14:25:10 น. เป็นงานตรวจ Ledger ของ worker เดิม; ผลอ่านนี้ยืนยันการเข้าถึง State เท่านั้น. [แผนที่ IRIS](https://github.com/prasong-me/chatgpt-knowledge/blob/main/knowledge/iris-research/IRIS-SYSTEM-NAVIGATION.md)
- Vercel production ที่ตรวจ deploy commit `bfbc164` และ `GET /vm/status` ตอบ HTTP 404. แพตช์ Native Work Contract ต้นฉบับมี `/vm/work` และ worker claim/complete; ชุดทดสอบในแซนด์บ็อกซ์ผ่าน 39 รายการ. OAuth HTTP ในแซนด์บ็อกซ์ผ่านด้วยข้อมูลทดสอบภายใน. ผลเหล่านี้อยู่คนละสภาพแวดล้อมกับการส่ง Step เข้าห้องแชตปกติ. [บันทึกต้นทางของแพตช์](https://github.com/prasong-me/chatgpt-knowledge/blob/main/knowledge/iris-research/2026-12-31-iris-bug-indicator-evidence-boundaries.md)
- ถอนแพ็ก Codex ที่สร้างในรอบงานออกจากโปรไฟล์แยกแล้ว ห้องแชตปกติเป็นปลายทางของงานนี้ และใช้สิทธิ์เดิมที่เจ้าของเชื่อมไว้

## จุดรับช่วงถัดไป

ยังไม่มีหลักฐาน Step ID หรือ Receipt ที่พิสูจน์ว่า Runtime มอบหมายห้องแชตปกติและรับผลกลับแล้ว เมื่อ Runtime ส่ง Step จริง ให้ทำตามหน้าที่และส่ง Actual Result กลับผ่านช่องคืนผลที่ระบุในสัญญา แล้วตรวจเฉพาะ State หรือ Receipt ที่ผูกกับ Step ID เดิม ใช้หลักฐานที่บันทึกไว้นี้ต่อได้เลย เว้นแต่มีเหตุให้เชื่อว่าสถานะเปลี่ยน หลีกเลี่ยงการดาวน์โหลด ติดตั้ง และทดสอบขั้นที่ยืนยันแล้วซ้ำ

บันทึกนี้เป็นหลักฐานรับช่วงงานฝั่งแชต ส่วน State ของ Runtime ยังคงเป็นข้อมูลที่ Runtime อ่านจากแหล่งเจ้าของงาน.

## ผู้รับ Step แยกหน้าที่

ติดตั้งคำสั่งสำหรับผู้รับงานสี่หน้าที่ใน ChatGPT Skills และตรวจอ่านกลับครบเมื่อ 2 มกราคม 2570:

- `iris-step-execute` ทำชิ้นงานของ Step แล้วคืนผลและหลักฐาน
- `iris-step-verify` ตรวจฉบับที่ได้รับอย่างอิสระและคืนผลตรวจ
- `iris-step-fix` แก้เฉพาะข้อบกพร่องที่มอบหมายและคืนฉบับแก้
- `iris-step-deliver` ส่งเฉพาะฉบับที่ได้รับมอบหมายและผ่านตรวจ พร้อมหลักฐานการส่ง

แต่ละหน้าที่ใช้ข้อมูลและเครื่องมือที่ระบุใน Step รักษา Event, Step, scope และ attempt ตามสัญญา คืนผลทางช่องเดิม และจบเฉพาะงานย่อย การเลือกงานถัดไปและปิด Event อยู่กับ IRIS Runtime

ทดสอบกับ AI แยกสองตัวในแซนด์บ็อกซ์: `calculate-1` ได้ 42, `verify-1` คำนวณซ้ำและตรวจตัวระบุผ่าน, `fix-1` แก้เฉพาะ total จาก 20 เป็น 21 และ `deliver-1` ส่ง 3 ไบต์ไปยังไฟล์ทดสอบพร้อมอ่านกลับตรงกัน การทดสอบนี้ยืนยันพฤติกรรมสี่หน้าที่โดยใช้การมอบหมายทดสอบ ส่วนการลงทะเบียนผู้รับงานกับ IRIS Runtime จริงและการอ่านกลับ State ของงานจากห้องแชตปกติยังรอช่องรับ–คืน Step เดิม.
