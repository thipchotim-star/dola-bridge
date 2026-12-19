# คู่มือสั่งงานจากโทรศัพท์ให้รันเองทุกแอป (Dola ↔ ChatGPT ↔ Cubbit)

## ภาพรวมการทำงาน
```
โทรศัพท์ (Shortcuts / MacroDroid / LINE / Telegram / Dola)
   │  POST https://<your-app>.onrender.com/ask
   ▼
server.py (FastAPI บนคลาวด์ เปิดตลอด 24 ชม.)
   ├── 1. ส่งคำถามให้ ChatGPT (OpenAI API)
   ├── 2. บันทึกประวัติแชตลง Cubbit DS3
   └── 3. ส่งผลลัพธ์กลับเข้า Dola (Webhook) และตอบกลับมือถือทันที
```

---

## ขั้นที่ 1: นำขึ้นคลาวด์ (ตัวอย่าง Render / Railway)
1. นำโฟลเดอร์โปรเจกต์ `dola-chatgpt-cubbit-bridge` อัปขึ้น **GitHub Repository** แบบ Private
2. เข้า [Render.com](https://render.com) หรือ [Railway.app](https://railway.app) แล้วเลือกสร้าง Web Service จาก Repository นั้น
3. ตั้งค่า Build & Start Command:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn server:app --host 0.0.0.0 --port $PORT` (หรือให้ระบบอ่านจากไฟล์ `Procfile` อัตโนมัติ)
4. ไปที่เมนู **Environment Variables** แล้วใส่ค่าคีย์ทั้งหมด (ไม่ต้องอัปไฟล์ `.env` ขึ้น GitHub):
   - `OPENAI_API_KEY` = คีย์ OpenAI
   - `CUBBIT_ENDPOINT_URL` = เช่น `https://s3.cubbit.eu`
   - `CUBBIT_ACCESS_KEY_ID` = จากไฟล์ CSV ของ Cubbit
   - `CUBBIT_SECRET_ACCESS_KEY` = จากไฟล์ CSV ของ Cubbit
   - `CUBBIT_BUCKET` = ชื่อ bucket ใน Cubbit
   - `DOLA_WEBHOOK_URL` = URL ของ Dola (ถ้าใช้แบบ Webhook)
   - `BRIDGE_API_TOKEN` = ตั้งรหัสผ่านลับเอง (แนะนำให้ตั้ง กันคนอื่นแอบยิงเข้ามาใช้เครดิต)
   - *(หากต้องการทดสอบบนคลาวด์ก่อนใส่คีย์จริง ให้ตั้ง `DEMO_MODE=1`)*

เมื่อ Deploy เสร็จ จะได้ URL เช่น `https://dola-bridge-xxxx.onrender.com`
ลองเปิด `https://dola-bridge-xxxx.onrender.com/health` ในเบราว์เซอร์ ถ้าขึ้น `"ok": true` แปลว่าพร้อมใช้งานแล้ว

---

## ขั้นที่ 2: ตั้งปุ่มสั่งงานบนโทรศัพท์

### แบบ Android (HTTP Shortcuts / MacroDroid)
1. สร้างคำขอแบบ **HTTP POST** ไปที่: `https://<your-app>/ask`
2. Headers:
   - `Content-Type: application/json`
   - `Authorization: Bearer <ค่าเดียวกับ BRIDGE_API_TOKEN>`
3. Body (JSON):
   ```json
   {
     "message": "สรุปงานก่อสร้างวันนี้ให้หน่อย",
     "session_id": "mobile-01"
   }
   ```
4. ระบบจะคืน JSON ที่มีฟิลด์ `"reply"` (คำตอบจาก ChatGPT) และ `"cubbit_key"` (ไฟล์ที่บันทึกใน Cubbit)

### แบบ iPhone (แอป Shortcuts / คำสั่งลัด)
1. เพิ่มคำสั่ง **Ask for Input (ถามหาข้อความ)**
2. เพิ่มคำสั่ง **Get Contents of URL**:
   - URL: `https://<your-app>/ask`
   - Method: `POST`
   - Headers: `Authorization` = `Bearer <BRIDGE_API_TOKEN>`
   - Request Body (`JSON`): `message` = *(Input จากข้อ 1)*, `session_id` = `iphone-01`
3. เพิ่มคำสั่ง **Get Dictionary Value** ดึงค่า `reply` แล้วใช้ **Show Result** เพื่ออ่านคำตอบบนจอทันที

---

## ทางเลือกเสริมแบบไม่ต้องเขียนโค้ด (Make.com / n8n)
ถ้าอยากแก้ไขผังงานจากมือถือได้ง่ายขึ้นในอนาคต สามารถใช้ **Make.com** หรือ **n8n** ลากเชื่อม 4 กล่องแทนได้:
1. **Trigger:** Custom Webhook (หรือ LINE / Telegram / Dola)
2. **OpenAI (ChatGPT):** Create a Chat Completion
3. **S3 / HTTP (Cubbit):** Put Object บันทึก JSONL
4. **HTTP Response / Webhook:** ส่งคำตอบกลับมือถือและ Dola
