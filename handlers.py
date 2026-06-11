import random
import string
import os
import logging
from aiogram import Router, F, types
from aiogram.fsm.context import FSMContext
from aiogram.filters import CommandStart, Command
import database as db
from states import CreateRoomState, JoinRoomState, EditProfileState
from keyboards import get_main_keyboard, get_skip_inline_kb, get_room_menu_kb, get_back_kb

logger = logging.getLogger(__name__)
router = Router()

def generate_room_id():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))

async def set_current_room(state: FSMContext, room_id: str):
    data = await state.get_data()
    data['current_room_id'] = room_id
    await state.set_data(data)
    logger.info(f"Room ID {room_id} сохранён в состоянии")

@router.message(CommandStart())
async def cmd_start(message: types.Message, state: FSMContext):
    logger.info(f"Получена команда /start от {message.from_user.id}")
    await state.clear()
    args = message.text.split()
    if len(args) > 1 and args[1].startswith("room_"):
        room_id = args[1].replace("room_", "")
        room = await db.get_room(room_id)
        if room:
            await set_current_room(state, room_id)
            await message.answer(f"Вы перешли по ссылке в комнату: {room['room_name']}\nВведите ваше имя или псевдоним:", reply_markup=get_back_kb())
            await state.set_state(JoinRoomState.waiting_for_name)
            return
    
    await message.answer("Привет! Я бот 'Тайный Санта' 🎅\nВыберите действие:", reply_markup=get_main_keyboard())

@router.message(F.text == "🛠️ Создать комнату")
async def create_room_start(message: types.Message, state: FSMContext):
    logger.info(f"Пользователь {message.from_user.id} начал создание комнаты")
    await state.clear()
    await message.answer("Введите ваше имя или псевдоним:", reply_markup=get_back_kb())
    await state.set_state(CreateRoomState.waiting_for_name)
    logger.info(f"Установлено состояние: CreateRoomState.waiting_for_name")

@router.message(CreateRoomState.waiting_for_name)
async def create_room_name(message: types.Message, state: FSMContext):
    logger.info(f"Пользователь ввёл имя: {message.text}")
    await state.update_data(name=message.text)
    await message.answer("Введите название комнаты:")
    await state.set_state(CreateRoomState.waiting_for_room_name)
    logger.info(f"Установлено состояние: CreateRoomState.waiting_for_room_name")

@router.message(CreateRoomState.waiting_for_room_name)
async def create_room_name_proc(message: types.Message, state: FSMContext):
    logger.info(f"Пользователь ввёл название комнаты: {message.text}")
    await state.update_data(room_name=message.text)
    await message.answer("Напишите список желаний (или нажмите 'Пропустить'):", reply_markup=get_skip_inline_kb())
    await state.set_state(CreateRoomState.waiting_for_wishlist)
    logger.info(f"Установлено состояние: CreateRoomState.waiting_for_wishlist")

@router.message(CreateRoomState.waiting_for_wishlist)
async def create_room_wishlist_message(message: types.Message, state: FSMContext):
    """Обработка текстового сообщения со списком желаний"""
    logger.info(f"📝 Получено текстовое сообщение wishlist: {message.text}")
    logger.info(f" Текущее состояние: {await state.get_state()}")
    
    wishlist = message.text
    data = await state.get_data()
    logger.info(f"📝 Данные из состояния: {data}")
    
    room_id = generate_room_id()
    logger.info(f"📝 Сгенерирован room_id: {room_id}")
    
    try:
        await db.create_room(room_id, message.from_user.id, data['room_name'])
        logger.info("✅ Комната создана в БД")
        
        await db.add_participant(room_id, message.from_user.id, data['name'], wishlist)
        logger.info("✅ Участник добавлен в БД")
        
        await set_current_room(state, room_id)

        bot_username = os.getenv('BOT_USERNAME')
        logger.info(f"📝 BOT_USERNAME: {bot_username}")
        
        invite_link = f"https://t.me/{bot_username}?start=room_{room_id}"
        text = (f"✅ Комната '{data['room_name']}' создана!\n"
                f"🔑 ID комнаты: `{room_id}`\n"
                f"🔗 Ссылка для приглашения:\n{invite_link}\n\n"
                f"Отправьте ссылку друзьям!")
        
        await message.answer(text, parse_mode="Markdown", reply_markup=get_room_menu_kb(is_owner=True, is_started=False))
        logger.info("✅ Отправлено сообщение с информацией о комнате")
        
        await state.set_state(None)
        logger.info("✅ Состояние очищено")
        
    except Exception as e:
        logger.error(f"❌ Ошибка при создании комнаты: {e}")
        await message.answer(f"❌ Произошла ошибка: {e}")

@router.callback_query(F.data == "skip_wishlist", CreateRoomState.waiting_for_wishlist)
async def create_room_wishlist_skip(callback: types.CallbackQuery, state: FSMContext):
    """Обработка кнопки 'Пропустить' для создания комнаты"""
    logger.info(f" Получен callback: skip_wishlist")
    logger.info(f"🔘 Текущее состояние: {await state.get_state()}")
    
    try:
        await callback.answer()
        logger.info("✅ callback.answer() выполнен")
        
        wishlist = "Не указано"
        data = await state.get_data()
        logger.info(f"📝 Данные из состояния: {data}")
        
        room_id = generate_room_id()
        logger.info(f"📝 Сгенерирован room_id: {room_id}")
        
        await db.create_room(room_id, callback.from_user.id, data['room_name'])
        logger.info("✅ Комната создана в БД")
        
        await db.add_participant(room_id, callback.from_user.id, data['name'], wishlist)
        logger.info("✅ Участник добавлен в БД")
        
        await set_current_room(state, room_id)

        bot_username = os.getenv('BOT_USERNAME')
        logger.info(f"📝 BOT_USERNAME: {bot_username}")
        
        invite_link = f"https://t.me/{bot_username}?start=room_{room_id}"
        text = (f"✅ Комната '{data['room_name']}' создана!\n"
                f"🔑 ID комнаты: `{room_id}`\n"
                f"🔗 Ссылка для приглашения:\n{invite_link}\n\n"
                f"Отправьте ссылку друзьям!")
        
        await callback.message.answer(text, parse_mode="Markdown", reply_markup=get_room_menu_kb(is_owner=True, is_started=False))
        logger.info("✅ Отправлено сообщение с информацией о комнате")
        
        await state.set_state(None)
        logger.info("✅ Состояние очищено")
        
    except Exception as e:
        logger.error(f"❌ Ошибка в skip_wishlist: {e}")
        import traceback
        logger.error(traceback.format_exc())

@router.message(F.text == "🚪 Войти в комнату")
async def join_room_start(message: types.Message, state: FSMContext):
    logger.info(f"Пользователь {message.from_user.id} начал вход в комнату")
    await state.clear()
    await message.answer("Введите ID комнаты (6 символов):", reply_markup=get_back_kb())
    await state.set_state(JoinRoomState.waiting_for_room_id)

@router.message(JoinRoomState.waiting_for_room_id)
async def join_room_id(message: types.Message, state: FSMContext):
    logger.info(f"Пользователь ввёл ID комнаты: {message.text}")
    room_id = message.text.strip().upper()
    room = await db.get_room(room_id)
    if not room:
        await message.answer("❌ Комната не найдена. Проверьте ID и попробуйте снова.")
        return
    
    if room['is_started']:
        await message.answer("❌ Игра в этой комнате уже началась, присоединиться нельзя.")
        return

    await set_current_room(state, room_id)
    await message.answer("Напишите список желаний (или нажмите 'Пропустить'):", reply_markup=get_skip_inline_kb())
    await state.set_state(JoinRoomState.waiting_for_wishlist)

@router.message(JoinRoomState.waiting_for_wishlist)
async def join_room_wishlist_message(message: types.Message, state: FSMContext):
    """Обработка текстового сообщения со списком желаний при входе"""
    logger.info(f"Пользователь ввёл список желаний при входе: {message.text}")
    wishlist = message.text
    await message.answer("Введите ваше имя или псевдоним:")
    await state.update_data(wishlist=wishlist)
    await state.set_state(JoinRoomState.waiting_for_name)

@router.callback_query(F.data == "skip_wishlist", JoinRoomState.waiting_for_wishlist)
async def join_room_wishlist_skip(callback: types.CallbackQuery, state: FSMContext):
    """Обработка кнопки 'Пропустить' при входе в комнату"""
    logger.info("Пользователь нажал 'Пропустить' при входе в комнату")
    await callback.answer()
    
    wishlist = "Не указано"
    await callback.message.answer("Введите ваше имя или псевдоним:")
    await state.update_data(wishlist=wishlist)
    await state.set_state(JoinRoomState.waiting_for_name)

@router.message(JoinRoomState.waiting_for_name)
async def join_room_name(message: types.Message, state: FSMContext):
    logger.info(f"Пользователь ввёл имя при входе: {message.text}")
    data = await state.get_data()
    room_id = data['current_room_id']
    await db.add_participant(room_id, message.from_user.id, message.text, data['wishlist'])
    
    room = await db.get_room(room_id)
    is_owner = (room['owner_id'] == message.from_user.id)
    await message.answer(f"✅ Вы успешно присоединились к комнате '{room['room_name']}'!", 
                         reply_markup=get_room_menu_kb(is_owner=is_owner, is_started=False))
    await state.set_state(None)

@router.callback_query(F.data == "view_participants")
async def view_participants(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    room_id = data.get('current_room_id')
    if not room_id:
        await callback.answer("Сначала войдите или создайте комнату.", show_alert=True)
        return
    
    participants = await db.get_participants(room_id)
    text = "👥 **Участники комнаты:**\n\n"
    for p in participants:
        text += f"🎅 {p['name']}\n🎁 Желания: {p['wishlist']}\n\n"
    
    await callback.message.answer(text, parse_mode="Markdown", reply_markup=get_back_kb())
    await callback.answer()

@router.callback_query(F.data == "edit_name")
async def edit_name_start(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("Введите новое имя:", reply_markup=get_back_kb())
    await state.set_state(EditProfileState.waiting_for_new_name)
    await callback.answer()

@router.message(EditProfileState.waiting_for_new_name)
async def edit_name_proc(message: types.Message, state: FSMContext):
    data = await state.get_data()
    room_id = data.get('current_room_id')
    await db.update_participant(room_id, message.from_user.id, name=message.text)
    await message.answer("✅ Имя обновлено!", reply_markup=get_back_kb())
    await state.set_state(None)

@router.callback_query(F.data == "edit_wishlist")
async def edit_wishlist_start(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("Введите новый список желаний:", reply_markup=get_back_kb())
    await state.set_state(EditProfileState.waiting_for_new_wishlist)
    await callback.answer()

@router.message(EditProfileState.waiting_for_new_wishlist)
async def edit_wishlist_proc(message: types.Message, state: FSMContext):
    data = await state.get_data()
    room_id = data.get('current_room_id')
    await db.update_participant(room_id, message.from_user.id, wishlist=message.text)
    await message.answer("✅ Список желаний обновлен!", reply_markup=get_back_kb())
    await state.set_state(None)

@router.callback_query(F.data == "leave_room")
async def leave_room(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    room_id = data.get('current_room_id')
    await db.remove_participant(room_id, callback.from_user.id)
    await callback.message.answer("✅ Вы покинули комнату.", reply_markup=get_main_keyboard())
    await state.clear()
    await callback.answer()

@router.callback_query(F.data == "start_game")
async def start_game(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    room_id = data.get('current_room_id')
    room = await db.get_room(room_id)
    
    if room['owner_id'] != callback.from_user.id:
        await callback.answer("Только владелец может начать игру!", show_alert=True)
        return

    participants = await db.get_participants(room_id)
    if len(participants) < 2:
        await callback.answer("Нужно минимум 2 участника для начала игры!", show_alert=True)
        return

    user_ids = [p['user_id'] for p in participants]
    shuffled_ids = user_ids.copy()
    
    while True:
        random.shuffle(shuffled_ids)
        if all(user_ids[i] != shuffled_ids[i] for i in range(len(user_ids))):
            break
    
    targets = {user_ids[i]: shuffled_ids[i] for i in range(len(user_ids))}
    await db.assign_targets(room_id, targets)
    await db.set_game_started(room_id)

    await callback.message.answer("🎉 Жребий брошен! Игра началась!\nКаждый участник получил имя того, кому он дарит подарок.")
    
    for user_id, target_id in targets.items():
        try:
            target_name = await db.get_user_name(room_id, target_id)
            await callback.bot.send_message(
                user_id, 
                f"🎁 Ваш подопечный: **{target_name}**\nСделайте его счастливым! 🎅",
                parse_mode="Markdown"
            )
        except Exception as e:
            logger.error(f"Ошибка при отправке сообщения пользователю {user_id}: {e}")
            pass

    await callback.answer("Игра началась!")

@router.callback_query(F.data == "back_to_menu")
async def back_to_menu(callback: types.CallbackQuery, state: FSMContext):
    """Обработка кнопки 'Назад в меню'"""
    logger.info("Пользователь нажал 'Назад в меню'")
    await state.clear()
    await callback.message.answer("Привет! Я бот 'Тайный Санта' 🎅\nВыберите действие:", 
                                  reply_markup=get_main_keyboard())
    await callback.answer()
