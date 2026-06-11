import asyncio
import logging
import os
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from dotenv import load_dotenv

import database as db
from handlers import router

logging.basicConfig(level=logging.INFO)

async def main():
    load_dotenv()
    token = os.getenv("BOT_TOKEN")
    if not token:
        logging.error("BOT_TOKEN не найден в .env")
        return

    await db.init_db()
    
    bot = Bot(token=token)
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)
    
    dp.include_router(router)
    
    # Устанавливаем username бота для корректной работы ссылок
    me = await bot.get_me()
    os.environ["BOT_USERNAME"] = me.username
    
    logging.info("Бот запущен!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
