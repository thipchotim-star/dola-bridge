"""จุดเรียกใช้ CLI ของโปรเจกต์

ตัวอย่าง
--------
# โหมดสาธิต ไม่ต้องมี API key (จำลองทั้ง ChatGPT, Cubbit, Dola)
python main.py --demo

# ถามทีละหนึ่งข้อความด้วยคีย์จริง
python main.py -m "สรุปข้อดีของ Cubbit DS3 เป็นภาษาไทย 3 ข้อ"

# โหมดสนทนาต่อเนื่อง (ประวัติถูกเก็บใน Cubbit ตาม session)
python main.py
"""
from __future__ import annotations

import argparse
import sys
import uuid

from bridge.chatgpt import ChatGPTClient
from bridge.config import Settings
from bridge.cubbit import CubbitStore
from bridge.demo import DemoChat, MemoryStore
from bridge.dola import DirectDola, build_deliverer
from bridge.pipeline import Bridge


def build(args) -> Bridge:
    settings = Settings.from_env(demo=args.demo)
    if settings.demo_mode:
        return Bridge(
            settings,
            chat=DemoChat(),
            store=MemoryStore(),
            deliverer=DirectDola(),
        )

    store = CubbitStore(settings)
    store.ensure_bucket()
    return Bridge(
        settings,
        chat=ChatGPTClient(settings),
        store=store,
        deliverer=build_deliverer(settings),
    )


def main() -> None:
    ap = argparse.ArgumentParser(description="Dola <-> ChatGPT <-> Cubbit bridge")
    ap.add_argument("--demo", action="store_true", help="โหมดสาธิต ไม่ต้องใช้ API key")
    ap.add_argument("-m", "--message", help="ถามข้อความเดียวจบ แล้วออก (ถ้าไม่ระบุจะเข้าโหมดสนทนา)")
    ap.add_argument("--session", help="session id สำหรับแชตต่อเนื่อง")
    args = ap.parse_args()

    bridge = build(args)
    session_id = args.session or f"{bridge.settings.dola_session_tag}-{uuid.uuid4().hex[:8]}"

    if args.message:
        out = bridge.ask(args.message, session_id)
        print(out["reply"])
        print(
            f"\n[บันทึก Cubbit] {out['cubbit_key']} | ส่งกลับ Dola: {out['delivery']}",
            file=sys.stderr,
        )
        return

    print("โหมดสนทนา: พิมพ์ข้อความแล้วกด Enter (พิมพ์ quit เพื่อออก)\n")
    while True:
        try:
            text = input("คุณ: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not text:
            continue
        if text.lower() in ("quit", "exit", "ออก"):
            break
        out = bridge.ask(text, session_id)
        print(f"Dola/GPT: {out['reply']}")
        print(f"  ↳ {out['cubbit_key']} | {out['delivery']}\n")


if __name__ == "__main__":
    main()
