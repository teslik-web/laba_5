import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise ValueError("❌ BOT_TOKEN не найден! Проверь файл .env")

API_URL = os.getenv("API_BASE_URL", "https://jsonplaceholder.typicode.com")