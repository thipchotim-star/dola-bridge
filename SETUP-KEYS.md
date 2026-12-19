# คู่มือสมัครและขอคีย์ ฉบับเข้าใจง่าย

> **API key คืออะไร?** คือรหัสยาว ๆ ที่โปรแกรมใช้เรียกบริการแทนคุณ เหมือน "รหัสผ่านประตู"
> อย่าเอาไปแชร์ให้คนอื่น และอย่าอัปโหลดขึ้นที่สาธารณะ

## ภาพรวม: ต้องได้อะไรบ้าง

| ชื่อที่ต้องกรอกในไฟล์ `.env` | ได้มาจาก | สถานะ |
|---|---|---|
| `OPENAI_API_KEY` | OpenAI (ChatGPT) | จำเป็นสำหรับโหมดจริง |
| `CUBBIT_ACCESS_KEY_ID` | Cubbit Console | จำเป็นสำหรับโหมดจริง |
| `CUBBIT_SECRET_ACCESS_KEY` | Cubbit Console (ไฟล์ CSV) | จำเป็นสำหรับโหมดจริง |
| `CUBBIT_ENDPOINT_URL` | Cubbit Console (ช่อง Endpoint gateway) | มีค่าเริ่มต้น `https://s3.cubbit.eu` |
| `CUBBIT_BUCKET` | ชื่อที่เราตั้งเองใน Cubbit | ต้องมีอย่างน้อย 1 ใบ |
| `DOLA_WEBHOOK_URL` | ที่อยู่ webhook (ถ้าใช้ช่องทางส่งกลับ Dola แบบ webhook) | ไม่บังคับ |

---

## 1. OpenAI (ตัวที่ให้ ChatGPT ตอบคำถาม)

### ขั้นตอนสมัคร / ขอคีย์
1. เปิดเว็บ **https://platform.openai.com** (ไม่ใช่ chatgpt.com) แล้วกด Sign up / Log in
2. สมัครด้วยอีเมลได้เลย ครั้งแรกอาจต้อง **ยืนยันเบอร์โทร** ด้วยรหัส SMS
3. ที่แถบเมนูซ้าย เลือก **API keys** (หรือเปิดตรง ๆ: https://platform.openai.com/api-keys)
4. กดปุ่ม **Create new secret key**
5. ตั้งชื่อคีย์ เช่น `dola-bridge` แล้วกด **Create secret key**
6. **คีย์จะแสดงครั้งเดียวเท่านั้น** — กด Copy ทันที แล้วเก็บไว้ (ปิดหน้านี้แล้วดูซ้ำไม่ได้ ต้องสร้างใหม่)
7. คีย์จะขึ้นต้นด้วย `sk-...`

### สำคัญมาก: ต้องเติมเครดิตก่อนใช้
- การใช้ผ่าน API **แยกเงินจากการสมัคร ChatGPT Plus/Pro** ถ้ามีแค่สมาชิก ChatGPT ยังใช้คีย์ไม่ได้
- ไปที่ **Settings → Billing** แล้วเติมเครดิตขั้นต่ำประมาณ **$5** ไม่งั้นจะขึ้น error `429 credit_balance_exhausted`
- ตั้งค่าวงเงินต่อเดือน (Usage limit) ไว้กันบิลเกินได้

> ทิป: ทดสอบคีย์ง่าย ๆ ว่าใช้ได้ไหม คือเอามากรอกใน `.env` แล้วรัน `python main.py -m "ทดสอบ"`

---

## 2. Cubbit (ที่เก็บประวัติสนทนา แบบ S3-compatible)

### ขั้นตอนสมัคร / ขอคีย์
1. สมัครที่ **https://www.cubbit.io** แล้วล็อกอินเข้า Cubbit Console (รูปแบบ `https://console.<your-tenant>.cubbit.eu`)
2. เลือกโปรเจกต์ที่จะใช้งาน
3. เมนู **Access key / API keys** → กด **Generate new client API key**
4. ตั้งชื่อคีย์ แล้ว **ดาวน์โหลดไฟล์ .csv** เก็บไว้ในที่ปลอดภัย (ไฟล์นี้มี 2 ค่า: Access key ID กับ Secret access key)
5. หน้า console ให้ดูช่อง **Endpoint gateway** (ตัวอย่างเช่น `s3.cubbit.eu` หรือ `s3.<tenant>.cubbit.eu`) แล้วคัดลอกมา
6. สร้าง bucket ใบแรก: ใน Cubbit Web Console กดสร้าง bucket (เช่นชื่อ `dola-gpt-logs`) หรือให้โปรแกรมสร้างให้อัตโนมัติตอนรันจริง
7. ค่าที่ต้องจำสำหรับ Cubbit:
   - region: `eu-west-1`
   - protocol: S3 (โปรแกรมใช้ `boto3` เชื่อมให้แล้ว)

> หมายเหตุ: Secret access key ดูได้จากไฟล์ CSV ที่ดาวน์โหลดเท่านั้น เหมือนรหัสผ่าน ห้ามแชร์

---

## 3. Dola (จุดรับ-ส่งข้อความ)

Dola ไม่มี "API key" แบบให้คัดลอก ใช้ได้ 2 ช่องทาง:

- **ช่องทาง A — Webhook:** ถ้ามีบอทหรือเว็บที่รับ JSON อยู่แล้ว เอา URL นั้นมากรอกที่ `DOLA_WEBHOOK_URL` (และ token ถ้าเขาต้องการ)
- **ช่องทาง B — เรียกตรงในโค้ด:** ฝัง `Bridge` เข้าสคริปต์ของ Dola แล้วเรียก `bridge.ask(...)` โปรแกรมจะคืนคำตอบมาให้เลย ไม่ต้องกรอกอะไร (ดูตัวอย่างใน README หัวข้อ "ใช้เป็นไลบรารี")

---

## 4. แบบฟอร์มกรอกไฟล์ `.env` (ก๊อปปี้แล้วเติมข้างหลังเครื่องหมาย `=`)

```env
# ---- OpenAI ----
OPENAI_API_KEY=sk-วางคีย์ตรงนี้
OPENAI_MODEL=gpt-4o-mini

# ---- Cubbit ----
CUBBIT_ENDPOINT_URL=https://s3.cubbit.eu
CUBBIT_ACCESS_KEY_ID=วาง Access key ID จากไฟล์ CSV
CUBBIT_SECRET_ACCESS_KEY=วาง Secret access key จากไฟล์ CSV
CUBBIT_REGION=eu-west-1
CUBBIT_BUCKET=dola-gpt-logs

# ---- Dola (เลือกอย่างใดอย่างหนึ่ง) ----
DOLA_WEBHOOK_URL=        # เช่น https://your-bot.example.com/webhook
DOLA_WEBHOOK_TOKEN=      # ถ้า webhook ต้องการ token
DOLA_SESSION_TAG=default
```

วิธีเปิดไฟล์: คัดลอก `.env.example` เป็น `.env` แล้วแก้ไขด้วยโปรแกรมแก้ข้อความ (Notepad / VS Code)

---

## 5. เช็กลิสต์ก่อนรันจริง

- [ ] มี `OPENAI_API_KEY` และเติมเครดิต OpenAI แล้ว
- [ ] มี `CUBBIT_ACCESS_KEY_ID` + `CUBBIT_SECRET_ACCESS_KEY` จากไฟล์ CSV
- [ ] รู้ `Endpoint gateway` ของ Cubbit แล้ว
- [ ] มี bucket อย่างน้อย 1 ใบใน Cubbit
- [ ] กรอกครบทุกบรรทัดใน `.env` แล้ว
- [ ] ลองรัน `python main.py -m "ทดสอบระบบ"` ดู

## 6. ปัญหาที่เจอบ่อย

| Error / อาการ | สาเหตุ | วิธีแก้ |
|---|---|---|
| `429 credit_balance_exhausted` | OpenAI ยังไม่มีเครดิต | เติมเงินที่ Settings → Billing |
| `401 Incorrect API key` | คีย์ OpenAI ผิด/เกินลบ | สร้างคีย์ใหม่ แล้วคัดลอกให้ครัดทุกตัวอักษร |
| NoSuchBucket / 404 จาก Cubbit | ยังไม่มี bucket | สร้าง bucket ใน console หรือให้ `ensure_bucket()` สร้างให้ |
| Auth error จาก Cubbit | endpoint ผิด tenant หรือ key ผิด | ใช้ endpoint gateway จาก console ของตัวเอง; เช็ค CSV อีกครั้ง |
| ต้องการทดสอบก่อนไม่ใช้เงิน | — | รัน `python main.py --demo` ได้ทันที ไม่ใช้คีย์จริง |
