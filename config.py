import os

# Telegram Bot Token
BOT_TOKEN = os.getenv("BOT_TOKEN")
BOT_USERNAME = os.getenv("BOT_USERNAME", "Santa_Tainiy_bot")

# Пути к картинкам
WELCOME_PHOTO = "images/welcome.png"
HELP_PHOTO = "images/help.png"

# База данных
DATABASE_PATH = os.getenv("DATABASE_PATH", "/app/data/santa_bot.db")
