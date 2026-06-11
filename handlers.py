import random
import string
from aiogram import Router, F, types
from aiogram.fsm.context import FSMContext
from aiogram.filters import CommandStart, Command
import database as db
from states import CreateRoomState, JoinRoomState, EditProfileState
from keyboards import get_main_keyboard, get_skip_inline_kb, get_room_menu_kb, get_back_kb

router = Router()

def generate_room_id():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))

@router.message(CommandStart())
async def cmd_start(message: types.Message, state: FSMContext):
    await state.clear()
    args = message.text.split()
    if len(args) > 1 and args[1].startswith("room_"):
        room_id = args[1].replace("room_", "")
        room = await db.get_room(room_id)
        if room:
            await message.answer(f"Вы перешли по ссылке в комнату: {room['room_name']}\nВведите ваше имя или псевдоним:", reply_markup=get_back_kb())
            await state.update_data(room_id=room_id)
            await state.set_state(JoinRoomState.waiting_for_name)
            return
    
    await message.answer("Привет! Я бот 'Тайный Санта' 🎅\nВыберите действие:", reply_markup=get_main_keyboard())

@router.message(F.text == "🛠️ Создать комнату")
async def create_room_start(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer("Введите ваше имя или псевдоним:", reply_markup=get_back_kb())
    await state.set_state(CreateRoomState.waiting_for_name)

@router.message(CreateRoomState.waiting_for_name)
async def create_room_name(message: types.Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("Введите название комнаты:")
    await state.set_state(CreateRoomState.waiting_for_room_name)

@router.message(CreateRoomState.waiting_for_room_name)
async def create_room_name_proc(message: types.Message, state: FSMContext):
    await state.update_data(room_name=message.text)
    await message.answer("Напишите список желаний (или нажмите 'Пропустить'):", reply_markup=get_skip_inline_kb())
    await state.set_state(CreateRoomState.waiting_for_wishlist)

@router.message(CreateRoomState.waiting_for_wishlist)
@router.callback_query(F.data == "skip_wishlist", CreateRoomState.waiting_for_wishlist)
async def create_room_wishlist(callback_or_msg, state: FSMContext):
    wishlist = "Не указано"
    if isinstance(callback_or_msg, types.Message):
        wishlist = callback_or_msg.text
    else:
        await callback_or_msg.message.edit_text("Список желаний пропущен.")
        await callback_or_msg.answer()

    data = await state.get_data()
    room_id = generate_room_id()
    await db.create_room(room_id, callback_or_msg.from_user.id, data['room_name'])
    await db.add_participant(room_id, callback_or_msg.from_user.id, data['name'], wishlist)

    invite_link = f"https://t.me/{os.getenv('BOT_USERNAME')}?start=room_{room_id}"
    text = (f"✅ Комната '{data['room_name']}' создана!\n"
            f"🔑 ID комнаты: `{room_id}`\n"
            f"🔗 Ссылка для приглашения:\n{invite_link}\n\n"
            f"Отправьте ссылку друзьям!")
    
    # Используем message, если это был callback, берем message из него
    msg = callback_or_msg.message if isinstance(callback_or_msg, types.CallbackQuery) else callback_or_msg
    await msg.answer(text, parse_mode="Markdown", reply_markup=get_room_menu_kb(is_owner=True, is_started=False))
    await state.clear()

@router.message(F.text == "🚪 Войти в комнату")
async def join_room_start(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer("Введите ID комнаты (6 символов):", reply_markup=get_back_kb())
    await state.set_state(JoinRoomState.waiting_for_room_id)

@router.message(JoinRoomState.waiting_for_room_id)
async def join_room_id(message: types.Message, state: FSMContext):
    room_id = message.text.strip().upper()
    room = await db.get_room(room_id)
    if not room:
        await message.answer("❌ Комната не найдена. Проверьте ID и попробуйте снова.")
        return
    
    if room['is_started']:
        await message.answer("❌ Игра в этой комнате уже началась, присоединиться нельзя.")
        return

    await state.update_data(room_id=room_id)
    await message.answer("Напишите список желаний (или нажмите 'Пропустить'):", reply_markup=get_skip_inline_kb())
    await state.set_state(JoinRoomState.waiting_for_wishlist)

@router.message(JoinRoomState.waiting_for_wishlist)
@router.callback_query(F.data == "skip_wishlist", JoinRoomState.waiting_for_wishlist)
async def join_room_wishlist(callback_or_msg, state: FSMContext):
    wishlist = "Не указано"
    if isinstance(callback_or_msg, types.Message):
        wishlist = callback_or_msg.text
    else:
        await callback_or_msg.message.edit_text("Список желаний пропущен.")
        await callback_or_msg.answer()

    await callback_or_msg.message.answer("Введите ваше имя или псевдоним:")
    await state.update_data(wishlist=wishlist)
    await state.set_state(JoinRoomState.waiting_for_name)

@router.message(JoinRoomState.waiting_for_name)
async def join_room_name(message: types.Message, state: FSMContext):
    data = await state.get_data()
    await db.add_participant(data['room_id'], message.from_user.id, message.text, data['wishlist'])
    
    room = await db.get_room(data['room_id'])
    await message.answer(f"✅ Вы успешно присоединились к комнате '{room['room_name']}'!", 
                         reply_markup=get_room_menu_kb(is_owner=False, is_started=False))
    await state.clear()

@router.callback_query(F.data == "view_participants")
async def view_participants(callback: types.CallbackQuery):
    # Получаем room_id из текущего состояния или можно хранить его в state, 
    # но проще запросить все комнаты пользователя. Для простоты сохраним room_id в data при входе.
    # *Упрощение*: добавим room_id в FSM data при каждом действии, или будем искать активную комнату пользователя.
    # Давайте лучше будем хранить current_room_id в state пользователя.
    state = callback.bot.state_storage  # Это сложно, лучше попросим пользователя выбирать комнату, 
    # НО для простоты: при входе/создании мы не сохраняем room_id глобально. 
    # Исправление: давайте добавим room_id в состояние при входе в меню комнаты.
    pass # Перепишем логику ниже для надежности
