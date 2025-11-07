# 📨 TeleTextFetch

**TeleTextFetch** is a Python-based Telegram chat exporter that securely connects to your Telegram account, fetches all messages from a chosen chat between given dates, and saves them as both **text** and **PDF** under a neatly organized `fetch/` directory.

It’s designed for:

- Archiving or auditing Telegram group chats
- Preparing data for AI/FAQ generation and analysis
- Creating datasets for research, moderation, or NLP projects

---

## Features

- 🔒 Secure Telegram authentication using your phone number and OTP
- ⚙️ Reads credentials and config automatically from `config.txt`
- 🗂️ Organizes exports under timestamped `/fetch/` subfolders
- 💬 Works with any Telegram group, channel, or private chat
- 📄 Exports both `.txt` and `.pdf` formats
- 🕒 Supports ISO and UTC date formats for precise message ranges
- 💾 Saves your login session (`*.session`) locally — log in once, reuse forever

---

## Requirements

| Tool            | Version                          |
| --------------- | -------------------------------- |
| Python          | 3.9+                             |
| Telethon        | ≥ 1.33                           |
| ReportLab       | ≥ 3.6                            |
| python-dateutil | ≥ 2.9                            |
| tqdm            | (optional, for progress display) |

---

## Installation, Configuration, and Setup

### 1. Clone the repository

```bash
git clone https://github.com/<your-username>/teletextfetch.git
cd teletextfetch
```

### 2. Create and activate a virtual environment
```
python3 -m venv venv
source venv/bin/activate   # Linux / macOS
venv\Scripts\activate      # Windows
```
### 3. Install dependencies 
``` 
pip install requirements.txt
```
### 4. Create a configuration file (config.txt)
Create a config.txt file in your project root.
This file holds your Telegram API credentials, chat details, and date range for export.
```
api_id = <your_api_id>
api_hash = <your_api_hash>
chat_identifier = <chat_username_or_id>
start_time = <start_date_time_in_ISO_format> 
- Example: 2025-11-06T00:00:01 (Corresponds to 6th November, 2025 12:00 am)
end_time = <end_date_time_in_ISO_format> 
- Example: 2025-11-06T23:59:59 (Corresponds to 7th November, 2025 11:59 pm)
```
### 5. How to get your api_id and api_hash
1. Go to https://my.telegram.org
2. Log in with your Telegram account
3. Click on API Development Tools
4. Create a new application (any name is fine)
5. Copy your generated API ID and API Hash into config.txt

### 6. Authentication flow and usage
When you run the script for the first time:
1. The script will ask for your Telegram phone number (include country code, e.g. +91xxxxxxxxxx).
2. Telegram will send a verification code to your Telegram app or SMS.
3. Enter that code in the terminal to authenticate.
4. Once verified, a secure tg_session.session file will be created locally — this stores your authenticated session.
5. You won’t need to log in again unless you delete this file.