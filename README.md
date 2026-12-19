# Dola ↔ ChatGPT ↔ Cubbit Bridge

โปรแกรม Python ขนาดเล็กที่เชื่อม 3 ระบบเข้าด้วยกัน:

- **Dola** — จุดรับ/ส่งข้อความ (webhook ภายนอก หรือเรียกใช้ฝั่งในโดยตรง)
- **ChatGPT (OpenAI API)** — ประมวลผลข้อความและตอบคำถาม
- **Cubbit DS3** — เก็บประวัติการสนทนา/ไฟล์ เป็น object storage แบบ S3-compatible

ทุกครั้งที่มีข้อความเข้า: ข้อความจะถูกส่งให้ ChatGPT ตอบ → บันทึกทั้งฝั่งผู้ใช้และฝั่ง AI ลง Cubbit เป็นไฟล์ JSONL → ส่งผลลัพธ์กลับเข้า Dola

```
        ข้อความ                    คำตอบ
Dola ─────────────▶ Bridge ─────────────▶ ChatGPT (OpenAI)
  ▲                  │  ▲
  │ payload         │  │ บันทึกประวัติ (S3 API)
  └─────────────────┘  └──────────────▶ Cubbit DS3
```

## 1. ความสามารถ

- สนทนาต่อเนื่องได้ (เก็บ context ย้อนหลังจาก Cubbit สูงสุด 20 ข้อความล่าสุดต่อ session)
- บันทึกทุกเทิร์นลงไฟล์ `conversations/<session_id>/messages.jsonl` ใน Cubbit
- ส่งผลลัพธ์กลับ Dola ได้ 2 ช่องทาง (webhook / direct callback)
- มี **โหมดสาธิต `--demo`** รันได้ทันทีโดยไม่ต้องมี API key หรือต่อเน็ต

## 2. ความต้องการ

- Python 3.10+
- `requests`, `boto3`, `python-dotenv` (ดู `requirements.txt`)
- คีย์จริง (ถ้าจะรันโหมดปกติ ไม่ใช่ demo):
  - OpenAI API key
  - Cubbit Access Key ID + Secret Access Key

## 3. การขอ API key

### OpenAI (ChatGPT)
1. เข้า https://platform.openai.com/api-keys
2. สร้าง key แล้วใส่ใน `OPENAI_API_KEY`

### Cubbit DS3
1. ล็อกอิน Cubbit Console (เช่น `https://console.<your-tenant>.cubbit.eu`)
2. เมนู **Settings → API keys → Generate new client API key** ดาวน์โหลดไฟล์ `.csv` ซึ่งมี Access key ID กับ Secret access key
3. ดู **Endpoint gateway** ใน console: โดยทั่วไปคือ `https://s3.cubbit.eu` หรือ `https://s3.<tenant>.cubbit.eu`; region ใช้ `eu-west-1`
4. สร้าง bucket ไว้อย่างน้อย 1 ใบจาก Cubbit Web Console (หรือปล่อยให้โปรแกรมสร้างให้ผ่าน `ensure_bucket()`)

### Dola
ดูหัวข้อที่ 6: เชื่อมต่อได้ผ่าน webhook URL หรือเรียกโค้ดโดยตรงภายในสภาพแวดล้อม Dola

## 4. ติดตั้ง

```bash
cd dola-chatgpt-cubbit-bridge
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env       # แล้วแก้คีย์ใน .env
```

## 5. การใช้งาน

### โหมดสาธิต (ไม่ต้องใช้คีย์)

```bash
python main.py --demo -m "ทดสอบระบบเชื่อมต่อทั้งสามระบบ"
python main.py --demo          # โหมดสนทนาโต้ตอบ
```

### โหมดจริง (มีคีย์ครบ)

```bash
# ถามข้อความเดียว
python main.py -m "สรุปข้อดีของ Cubbit DS3 เป็นภาษาไทย 3 ข้อ"

# สนทนาต่อเนื่อง (ประวัติผูกกับ session id)
python main.py --session my-chat-01
```

### ใช้เป็นไลบรารีในโค้ดอื่น

```python
from bridge.config import Settings
from bridge.pipeline import Bridge

settings = Settings.from_env()
bridge = Bridge(settings)
result = bridge.ask("ขอไอเดียชื่อผลิตภัณฑ์สกินแคร์", session_id="demo-01")

print(result["reply"])          # คำตอบจาก ChatGPT
print(result["cubbit_key"])     # ตำแหน่งไฟล์บันทึกใน Cubbit
print(result["delivery"])       # ผลการส่งกลับ Dola
```

## 6. การเชื่อมต่อกับ Dola

โปรเจกต์นี้ออกแบบให้แยก "ตัวส่งเข้า Dola" (`bridge/dola.py`) ไว้สวิตช์ได้ 2 แบบ:

**ช่องทาง A — Webhook ภายนอก** (เหมาะกับบอท/เว็บฮุคที่เปิดรับ JSON)
- ตั้ง `DOLA_WEBHOOK_URL` (และ `DOLA_WEBHOOK_TOKEN` ถ้ามี) ใน `.env`
- ทุกคำตอบจะถูก `POST` เป็น JSON พร้อม field: `session_id`, `user_message`, `reply`, `model`, `cubbit_key`, `delivered_at`

**ช่องทาง B — Direct callback** (เหมาะกับการฝังโค้ดนี้เข้าไปในสภาพแวดล้อม/สคริปต์ของ Dola)
- ใช้ `DirectDola`: `bridge.ask(...)` คืน dict พร้อมคำตอบและ `cubbit_key` ทันที โค้ด Dola เรียกใช้แล้วจัดแสดงผลต่อได้เลย

> หมายเหตุ: Dola ไม่ได้เปิดเผยคีย์ REST สาธารณะเป็นค่าเริ่มต้น ดังนั้นการลิงก์เข้า Dola จึงทำผ่าน webhook ที่ผู้ใช้จัดเตรียม หรือการเรียกใช้โมดูลนี้โดยตรงตามช่องทาง B

## 7. รูปแบบข้อมูลใน Cubbit

- Key pattern: `conversations/<session_id>/messages.jsonl`
- 1 บรรทัด = 1 record JSON: `{"ts": "...", "role": "user|assistant", "content": "..."}`
- อ่านกลับได้ทั้งด้วย S3 client ทั่วไป (boto3, rclone, Cubbit Console)

## 8. โครงสร้างโฟลเดอร์

```
dola-chatgpt-cubbit-bridge/
├── main.py                 # CLI: --demo / -m ข้อความ / โหมดสนทนา
├── requirements.txt
├── .env.example
├── README.md
├── bridge/
│   ├── config.py           # อ่านค่าจาก .env / env vars
│   ├── chatgpt.py          # OpenAI Chat Completions client
│   ├── cubbit.py           # Cubbit DS3 (S3) client
│   ├── dola.py             # ตัวส่งกลับ Dola: webhook / direct / noop
│   ├── pipeline.py         # ลำดับงานกลาง Bridge.ask()
│   └── demo.py             # ของจำลองสำหรับโหมดสาธิต/ทดสอบ
└── tests/
    └── test_pipeline.py    # ทดสอบลำดับงานด้วยของจำลอง (ไม่ยิงเน็ต)
```

## 9. ทดสอบ

```bash
python -m unittest discover -s tests -v
```

## 10. ปัญหาที่พบบ่อย

| อาการ | วิธีแก้ |
|---|---|
| `NoSuchBucket` / 404 จาก Cubbit | สร้าง bucket ใน Cubbit Console ก่อน หรือเรียก `store.ensure_bucket()` |
| Signature / auth error จาก Cubbit | ตรวจ endpoint ต้องเป็น tenant ของตัวเอง (`s3.<tenant>.cubbit.eu`) และ key ตรงจากไฟล์ .csv |
| 401 จาก OpenAI | `OPENAI_API_KEY` ผิดหรือหมดสิทธิ์ |
| ต้องการความจำยาวขึ้น | แก้ `history_limit` ตอนสร้าง `Bridge(...)` |
