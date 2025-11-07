"""
tg_chat_to_pdf_fixed.py
Scrape Telegram chat messages between start_date and end_date and save to PDF.

Enhancements:
- Reads config (api_id, api_hash, chat_identifier, start_time, end_time) from local file.
- Saves all exported data under ./fetch/ directory (auto-created).
- Handles private group resolution errors gracefully.
"""

from telethon import TelegramClient
from telethon.tl.types import MessageService
from dateutil import parser as dateparser
from datetime import datetime, timezone
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.enums import TA_LEFT
import asyncio
import sys
import os

DEFAULT_SESSION = "tg_session"
CONFIG_FILE = "config.txt"


# ------------------ Utility Functions ------------------

def read_config(file_path):
    """Reads simple key=value pairs from a config file."""
    config = {}
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    key, value = line.split("=", 1)
                    config[key.strip()] = value.strip()
    except FileNotFoundError:
        print(f"❌ Config file '{file_path}' not found. Please create it with required fields.")
        sys.exit(1)
    return config


def prompt(msg, default=None):
    if default:
        return input(f"{msg} [{default}]: ") or default
    return input(f"{msg}: ")


def parse_date(s):
    """Accept many formats, return timezone-aware UTC datetime."""
    dt = dateparser.parse(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


async def resolve_chat(client, chat_identifier):
    """Try to resolve chat. If not found, list all dialogs and let user pick one."""
    try:
        entity = await client.get_entity(chat_identifier)
        print(f"Resolved: {getattr(entity, 'title', getattr(entity, 'username', str(entity)))}")
        return entity
    except Exception as e:
        print(f"\n⚠️ Could not resolve chat '{chat_identifier}': {e}")
        print("Listing available chats:\n")
        dialogs = []
        async for dialog in client.iter_dialogs():
            dialogs.append(dialog)
            print(f"[{len(dialogs)}] {dialog.name:<45} | {dialog.id}")

        if not dialogs:
            print("No accessible chats found for this account.")
            sys.exit(1)

        while True:
            try:
                choice = int(input("\nEnter the number of the chat you want to export: "))
                if 1 <= choice <= len(dialogs):
                    selected = dialogs[choice - 1]
                    print(f"✅ Selected: {selected.name} ({selected.id})")
                    return selected.entity
            except ValueError:
                pass
            print("Invalid choice. Try again.")


# ------------------ Core Logic ------------------

async def fetch_messages(api_id, api_hash, session_name, chat_identifier, start_date, end_date, out_dir):
    client = TelegramClient(session_name, api_id, api_hash)
    await client.start()
    print("Logged in (Telethon). Resolving chat...")

    entity = await resolve_chat(client, chat_identifier)

    msgs = []
    print("Fetching messages (this may take time for large chats)...")
    async for message in client.iter_messages(entity, reverse=True):  # oldest → newest
        if not message.date:
            continue
        msg_utc = message.date.astimezone(timezone.utc)
        if msg_utc < start_date or msg_utc > end_date:
            continue

        text = ""
        if isinstance(message, MessageService):
            text = f"[service] {getattr(message, 'action', repr(message))}"
        else:
            parts = []
            try:
                sender = await message.get_sender()
                sender_name = getattr(sender, 'first_name', None) or getattr(sender, 'username', None) or "Unknown"
            except Exception:
                sender_name = "Unknown"
            dt_str = msg_utc.strftime("%Y-%m-%d %H:%M:%S UTC")
            header = f"{dt_str} — {sender_name}"
            if message.text:
                parts.append(message.text)
            elif message.media:
                parts.append(f"[media: {type(message.media).__name__}]")
            else:
                parts.append("[no-text]")
            text = header + "\n" + "\n".join(parts)

        msgs.append({
            "id": message.id,
            "date": msg_utc,
            "sender": sender_name,
            "text": text
        })

    await client.disconnect()
    print(f"Fetched {len(msgs)} messages in the date range.")

    if not msgs:
        print("No messages found in this range.")
        return []

    # Save as text
    out_txt_path = os.path.join(out_dir, "export.txt")
    with open(out_txt_path, "w", encoding="utf-8") as f:
        for m in msgs:
            f.write(m["text"] + "\n\n")
    print(f"Saved text file to: {out_txt_path}")
    return msgs


def build_pdf(messages, pdf_path, title="Telegram chat export"):
    styles = getSampleStyleSheet()
    normal = styles['Normal']
    normal.leading = 14
    normal.fontSize = 10.5
    header_style = ParagraphStyle('Header', parent=styles['Heading2'], alignment=TA_LEFT, fontSize=12, leading=14)

    doc = SimpleDocTemplate(pdf_path, pagesize=A4,
                            leftMargin=15 * mm, rightMargin=15 * mm, topMargin=15 * mm, bottomMargin=15 * mm)
    story = [Paragraph(title, styles['Title']), Spacer(1, 6)]

    for m in messages:
        dt = m['date'].strftime("%Y-%m-%d %H:%M:%S UTC")
        header = f"{dt} — {m['sender']}"
        story.append(Paragraph(header, header_style))
        text = m['text'].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br/>")
        story.append(Paragraph(text, normal))
        story.append(Spacer(1, 4))
    doc.build(story)
    print(f"Saved PDF to: {pdf_path}")


def iso_datestr(dt):
    return dt.strftime("%Y%m%dT%H%M%SZ")


def main():
    print("Telegram chat -> PDF exporter (config-based version)")

    # Load config file
    config = read_config(CONFIG_FILE)
    try:
        api_id = int(config["api_id"])
        api_hash = config["api_hash"]
        chat_identifier = config["chat_identifier"]
        start_input = config["start_time"]
        end_input = config["end_time"]
    except KeyError as e:
        print(f"Missing config key: {e}. Please add it in {CONFIG_FILE}.")
        sys.exit(1)

    session_name = DEFAULT_SESSION
    start_dt = parse_date(start_input)
    end_dt = parse_date(end_input)

    if start_dt > end_dt:
        print("Start date must be before end date.")
        sys.exit(1)

    # Create /fetch directory and subfolder for this run
    os.makedirs("fetch", exist_ok=True)
    subfolder_name = f"fetch_{iso_datestr(datetime.now(timezone.utc))}"
    out_dir = os.path.join("fetch", subfolder_name)
    os.makedirs(out_dir, exist_ok=True)

    asyncio.run(wrapper_fetch(api_id, api_hash, session_name, chat_identifier, start_dt, end_dt, out_dir))


async def wrapper_fetch(api_id, api_hash, session_name, chat, start_dt, end_dt, out_dir):
    messages = await fetch_messages(api_id, api_hash, session_name, chat, start_dt, end_dt, out_dir)
    if not messages:
        print("No messages to export.")
        return
    pdf_path = os.path.join(out_dir, "export.pdf")
    build_pdf(messages, pdf_path, title=f"Telegram messages: {chat} ({start_dt.date()} — {end_dt.date()})")
    print("\n✅ Done. Files created:")
    print(f" - Text: {os.path.join(out_dir, 'export.txt')}")
    print(f" - PDF:  {pdf_path}")


if __name__ == "__main__":
    main()
