import aiosqlite
import os

DB_PATH = "santa_bot.db"

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('''
            CREATE TABLE IF NOT EXISTS rooms (
                room_id TEXT PRIMARY KEY,
                owner_id INTEGER,
                room_name TEXT,
                is_started INTEGER DEFAULT 0
            )
        ''')
        await db.execute('''
            CREATE TABLE IF NOT EXISTS participants (
                room_id TEXT,
                user_id INTEGER,
                name TEXT,
                wishlist TEXT,
                target_user_id INTEGER,
                PRIMARY KEY (room_id, user_id)
            )
        ''')
        await db.commit()

async def create_room(room_id, owner_id, room_name):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('INSERT INTO rooms (room_id, owner_id, room_name) VALUES (?, ?, ?)',
                         (room_id, owner_id, room_name))
        await db.commit()

async def add_participant(room_id, user_id, name, wishlist):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('''
            INSERT OR REPLACE INTO participants (room_id, user_id, name, wishlist, target_user_id)
            VALUES (?, ?, ?, ?, NULL)
        ''', (room_id, user_id, name, wishlist))
        await db.commit()

async def get_room(room_id):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute('SELECT * FROM rooms WHERE room_id = ?', (room_id,))
        return await cursor.fetchone()

async def get_participants(room_id):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute('SELECT * FROM participants WHERE room_id = ?', (room_id,))
        return await cursor.fetchall()

async def update_participant(room_id, user_id, name=None, wishlist=None):
    async with aiosqlite.connect(DB_PATH) as db:
        if name:
            await db.execute('UPDATE participants SET name = ? WHERE room_id = ? AND user_id = ?', (name, room_id, user_id))
        if wishlist:
            await db.execute('UPDATE participants SET wishlist = ? WHERE room_id = ? AND user_id = ?', (wishlist, room_id, user_id))
        await db.commit()

async def remove_participant(room_id, user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('DELETE FROM participants WHERE room_id = ? AND user_id = ?', (room_id, user_id))
        await db.commit()

async def set_game_started(room_id):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('UPDATE rooms SET is_started = 1 WHERE room_id = ?', (room_id,))
        await db.commit()

async def assign_targets(room_id, user_targets):
    """user_targets: dict {user_id: target_user_id}"""
    async with aiosqlite.connect(DB_PATH) as db:
        for user_id, target_id in user_targets.items():
            await db.execute('UPDATE participants SET target_user_id = ? WHERE room_id = ? AND user_id = ?',
                             (target_id, room_id, user_id))
        await db.commit()

async def get_target(room_id, user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute('SELECT target_user_id FROM participants WHERE room_id = ? AND user_id = ?', (room_id, user_id))
        res = await cursor.fetchone()
        return res[0] if res else None

async def get_user_name(room_id, user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute('SELECT name FROM participants WHERE room_id = ? AND user_id = ?', (room_id, user_id))
        res = await cursor.fetchone()
        return res[0] if res else "Неизвестно"
