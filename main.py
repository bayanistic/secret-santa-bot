import asyncio
import logging
import os
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

import database as db
import handlers
from config import BOT_TOKEN, DATABASE_PATH

# ========== НАСТРОЙКА ЛОГИРОВАНИЯ ==========

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


# ========== ОСНОВНАЯ ФУНКЦИЯ ==========

async def main():
    """Главная функция запуска бота"""
    logger.info("🚀 Запуск бота...")
    
    # Создаём директорию для базы данных, если её нет
    db_dir = os.path.dirname(DATABASE_PATH)
    if db_dir and not os.path.exists(db_dir):
        os.makedirs(db_dir)
        logger.info(f"📁 Создана директория для БД: {db_dir}")
    
    # Инициализация базы данных
    logger.info(f"🔄 Инициализация базы данных по пути: {DATABASE_PATH}")
    await db.init_db(DATABASE_PATH)
    logger.info("✅ База данных инициализирована")
    
    # Создание бота и диспетчера
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    
    dp = Dispatcher()
    
    # Подключение роутеров
    dp.include_router(handlers.router)
    logger.info("✅ Роутеры подключены")
    
    # Получение информации о боте
    bot_info = await bot.get_me()
    logger.info(f"✅ Бот @{bot_info.username} запущен!")
    logger.info(f"📩 Ожидание сообщений...")
    
    # Запуск polling
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    except Exception as e:
        logger.error(f"❌ Ошибка при работе бота: {e}", exc_info=True)
    finally:
        await bot.session.close()
        logger.info("🛑 Бот остановлен")


# ========== ТОЧКА ВХОДА ==========

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("👋 Бот остановлен пользователем (Ctrl+C)")
    except Exception as e:
        logger.error(f"❌ Критическая ошибка: {e}", exc_info=True)
