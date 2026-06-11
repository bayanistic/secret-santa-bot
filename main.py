import asyncio
import logging
import os
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from dotenv import load_dotenv

import database as db
from handlers import router

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def main():
    # Загрузка переменных окружения
    load_dotenv()
    token = os.getenv("BOT_TOKEN")
    
    if not token:
        logger.error("❌ BOT_TOKEN не найден в .env")
        return

    # Инициализация базы данных
    logger.info("🚀 Запуск бота...")
    await db.init_db()
    
    # Создание бота и диспетчера
    bot = Bot(token=token)
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)
    
    # Подключение обработчиков
    dp.include_router(router)
    
    # Получение username бота для ссылок
    me = await bot.get_me()
    os.environ["BOT_USERNAME"] = me.username
    
    logger.info(f"✅ Бот @{me.username} запущен!")
    logger.info("📩 Ожидание сообщений...")
    
    try:
        await dp.start_polling(bot)
    except Exception as e:
        logger.error(f"❌ Ошибка при запуске бота: {e}")
    finally:
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())
