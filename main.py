import asyncio
import logging
import os
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

import database as db
import handlers
from config import BOT_TOKEN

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
    
    # Инициализация базы данных (путь уже задан внутри database.py)
    logger.info("🔄 Инициализация базы данных...")
    await db.init_db()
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
    logger.info("📩 Ожидание сообщений...")
    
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
