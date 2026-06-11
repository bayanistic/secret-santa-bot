import aiosqlite
import os
import logging

logger = logging.getLogger(__name__)

# Используем persistent volume для хранения БД
DB_PATH = os.getenv("DATABASE_PATH", "/app/data/santa_bot.db")

# Создаём папку data, если её нет
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
logger.info(f"📂 Путь к базе данных: {DB_PATH}")

async def init_db():
    """Инициализация базы данных с миграцией"""
    logger.info(f"🔄 Инициализация базы данных по пути: {DB_PATH}")
    async with aiosqlite.connect(DB_PATH) as db:
        # Создаём основные таблицы
        await db.execute('''
            CREATE TABLE IF NOT EXISTS rooms (
                room_id TEXT PRIMARY KEY,
                owner_id INTEGER,
                room_name TEXT,
                is_started INTEGER DEFAULT 0,
                has_exclusions INTEGER DEFAULT 0
            )
        ''')
        await db.execute('''
            CREATE TABLE IF NOT EXISTS participants (
                room_id TEXT,
                user_id INTEGER,
                name TEXT,
                wishlist TEXT,
                target_user_id INTEGER,
                username TEXT,
                PRIMARY KEY (room_id, user_id)
            )
        ''')
        await db.execute('''
            CREATE TABLE IF NOT EXISTS exclusions (
                room_id TEXT,
                user_id INTEGER,
                excluded_username TEXT,
                PRIMARY KEY (room_id, user_id)
            )
        ''')
        
        # МИГРАЦИЯ: добавляем столбец has_exclusions если его нет
        try:
            cursor = await db.execute("PRAGMA table_info(rooms)")
            columns = await cursor.fetchall()
            column_names = [col[1] for col in columns]
            
            if 'has_exclusions' not in column_names:
                logger.info("🔧 Добавляем столбец has_exclusions в таблицу rooms...")
                await db.execute('ALTER TABLE rooms ADD COLUMN has_exclusions INTEGER DEFAULT 0')
                await db.commit()
                logger.info("✅ Столбец has_exclusions добавлен")
        except Exception as e:
            logger.error(f"Ошибка при миграции: {e}")
        
        await db.commit()
    logger.info("✅ База данных инициализирована")

async def create_room(room_id, owner_id, room_name, has_exclusions=False):
    """Создание новой комнаты"""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'INSERT INTO rooms (room_id, owner_id, room_name, has_exclusions) VALUES (?, ?, ?, ?)',
            (room_id, owner_id, room_name, 1 if has_exclusions else 0)
        )
        await db.commit()
    logger.info(f"✅ Комната {room_id} создана (исключения: {has_exclusions})")

async def add_participant(room_id, user_id, name, wishlist, username):
    """Добавление участника в комнату"""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('''
            INSERT OR REPLACE INTO participants 
            (room_id, user_id, name, wishlist, target_user_id, username)
            VALUES (?, ?, ?, ?, NULL, ?)
        ''', (room_id, user_id, name, wishlist, username))
        await db.commit()
    logger.info(f"✅ Участник {user_id} добавлен в комнату {room_id}")

async def add_exclusion(room_id, user_id, excluded_username):
    """Добавить исключение"""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('''
            INSERT OR REPLACE INTO exclusions 
            (room_id, user_id, excluded_username)
            VALUES (?, ?, ?)
        ''', (room_id, user_id, excluded_username.lower()))
        await db.commit()
    logger.info(f"✅ Добавлено исключение: пользователь {user_id} исключил @{excluded_username}")

async def get_exclusion(room_id, user_id):
    """Получить исключение пользователя"""
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            'SELECT excluded_username FROM exclusions WHERE room_id = ? AND user_id = ?',
            (room_id, user_id)
        )
        res = await cursor.fetchone()
        return res[0] if res else None

async def get_room(room_id):
    """Получение информации о комнате"""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute('SELECT * FROM rooms WHERE room_id = ?', (room_id,))
        return await cursor.fetchone()

async def get_participants(room_id):
    """Получение списка участников комнаты"""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute('SELECT * FROM participants WHERE room_id = ?', (room_id,))
        return await cursor.fetchall()

async def update_participant(room_id, user_id, name=None, wishlist=None):
    """Обновление данных участника"""
    async with aiosqlite.connect(DB_PATH) as db:
        if name:
            await db.execute(
                'UPDATE participants SET name = ? WHERE room_id = ? AND user_id = ?',
                (name, room_id, user_id)
            )
        if wishlist:
            await db.execute(
                'UPDATE participants SET wishlist = ? WHERE room_id = ? AND user_id = ?',
                (wishlist, room_id, user_id)
            )
        await db.commit()
    logger.info(f"✅ Данные участника {user_id} обновлены")

async def remove_participant(room_id, user_id):
    """Удаление участника из комнаты"""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'DELETE FROM participants WHERE room_id = ? AND user_id = ?',
            (room_id, user_id)
        )
        await db.execute(
            'DELETE FROM exclusions WHERE room_id = ? AND user_id = ?',
            (room_id, user_id)
        )
        await db.commit()
    logger.info(f"✅ Участник {user_id} удалён из комнаты {room_id}")

async def set_game_started(room_id):
    """Отметить что игра началась"""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'UPDATE rooms SET is_started = 1 WHERE room_id = ?',
            (room_id,)
        )
        await db.commit()
    logger.info(f"✅ Игра в комнате {room_id} началась")

async def assign_targets(room_id, user_targets):
    """Назначить кому кто дарит"""
    async with aiosqlite.connect(DB_PATH) as db:
        for user_id, target_id in user_targets.items():
            await db.execute(
                'UPDATE participants SET target_user_id = ? WHERE room_id = ? AND user_id = ?',
                (target_id, room_id, user_id)
            )
        await db.commit()
    logger.info(f"✅ Жребий брошен в комнате {room_id}")

async def get_target(room_id, user_id):
    """Получить ID того, кому пользователь дарит"""
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            'SELECT target_user_id FROM participants WHERE room_id = ? AND user_id = ?',
            (room_id, user_id)
        )
        res = await cursor.fetchone()
        return res[0] if res else None

async def get_user_name(room_id, user_id):
    """Получить имя участника"""
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            'SELECT name FROM participants WHERE room_id = ? AND user_id = ?',
            (room_id, user_id)
        )
        res = await cursor.fetchone()
        return res[0] if res else "Неизвестно"

async def get_user_username(room_id, user_id):
    """Получить username участника"""
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            'SELECT username FROM participants WHERE room_id = ? AND user_id = ?',
            (room_id, user_id)
        )
        res = await cursor.fetchone()
        return res[0] if res else "без_username"

async def get_user_wishlist(room_id, user_id):
    """Получить список желаний участника"""
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            'SELECT wishlist FROM participants WHERE room_id = ? AND user_id = ?',
            (room_id, user_id)
        )
        res = await cursor.fetchone()
        return res[0] if res else "Не указано"

async def get_user_rooms(user_id):
    """Получить все комнаты, в которых участвует пользователь"""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute('''
            SELECT DISTINCT r.* FROM rooms r
            INNER JOIN participants p ON r.room_id = p.room_id
            WHERE p.user_id = ?
        ''', (user_id,))
        return await cursor.fetchall()

async def get_user_id_by_username(room_id, username):
    """Получить user_id по username"""
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            'SELECT user_id FROM participants WHERE room_id = ? AND LOWER(username) = ?',
            (room_id, username.lower())
        )
        res = await cursor.fetchone()
        return res[0] if res else None

async def delete_room(room_id):
    """Полное удаление комнаты и всех связанных данных"""
    async with aiosqlite.connect(DB_PATH) as db:
        # Удаляем исключения
        await db.execute('DELETE FROM exclusions WHERE room_id = ?', (room_id,))
        # Удаляем участников
        await db.execute('DELETE FROM participants WHERE room_id = ?', (room_id,))
        # Удаляем саму комнату
        await db.execute('DELETE FROM rooms WHERE room_id = ?', (room_id,))
        await db.commit()
    logger.info(f"🗑️ Комната {room_id} полностью удалена")
