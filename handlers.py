import random
import string
import os
import logging
from aiogram import Router, F, types
from aiogram.fsm.context import FSMContext
from aiogram.filters import CommandStart, Command
from aiogram.types import LabeledPrice, FSInputFile
import database as db
from states import CreateRoomState, JoinRoomState, EditProfileState, ManageRoomState, SupportState
from keyboards import (
    get_main_keyboard, get_skip_inline_kb, get_room_menu_kb, get_back_kb, 
    get_rooms_list_kb, get_exclusion_yes_no_kb, get_skip_exclusion_kb,
    get_delete_confirm_kb, get_support_kb, get_help_kb, get_back_to_help_kb
)
from config import (
    WELCOME_PHOTO, HELP_PHOTO, CREATE_PHOTO, 
    JOIN_PHOTO, MANAGE_PHOTO,
    BOT_USERNAME
)

logger = logging.getLogger(__name__)
router = Router()

def generate_room_id():
    """Генерирует 6-значный ID комнаты только из цифр"""
    return ''.join(random.choices(string.digits, k=6))

async def set_current_room(state: FSMContext, room_id: str):
    data = await state.get_data()
    data['current_room_id'] = room_id
    await state.set_data(data)
    logger.info(f"✅ Room ID {room_id} сохранён в состоянии")

async def notify_participants(bot, room_id, new_username, new_name, exclude_user_id=None):
    """Уведомить всех участников о новом участнике"""
    participants = await db.get_participants(room_id)
    notification = f"🎉 @{new_username} ({new_name}) присоединился к комнате!"
    
    for p in participants:
        if p['user_id'] != exclude_user_id:
            try:
                await bot.send_message(p['user_id'], notification, parse_mode="HTML")
            except Exception as e:
                logger.error(f"Ошибка при отправке уведомления пользователю {p['user_id']}: {e}")

# ========== КОМАНДЫ И ГЛАВНОЕ МЕНЮ ==========

@router.message(CommandStart())
async def cmd_start(message: types.Message, state: FSMContext):
    logger.info(f"📩 Получена команда /start от {message.from_user.id}")
    await state.clear()
    args = message.text.split()
    
    if len(args) > 1 and args[1].isdigit():
        room_id = args[1]
        room = await db.get_room(room_id)
        if room:
            logger.info(f"🔗 Пользователь перешёл по ссылке в комнату {room_id}")
            
            participants = await db.get_participants(room_id)
            is_participant = any(p['user_id'] == message.from_user.id for p in participants)
            
            if is_participant:
                await set_current_room(state, room_id)
                is_owner = (room['owner_id'] == message.from_user.id)
                
                await message.answer(
                    f"🎉 <b>Вы уже участник этой комнаты!</b>\n\n"
                    f"🏠 <b>{room['room_name']}</b>",
                    reply_markup=get_room_menu_kb(is_owner=is_owner, is_started=room['is_started']),
                    parse_mode="HTML"
                )
                logger.info(f"✅ Пользователь {message.from_user.id} уже в комнате {room_id}, показано меню")
                return
            
            await set_current_room(state, room_id)
            await message.answer(
                f"Вы перешли по ссылке в комнату:\n"
                f"🏠 <b>{room['room_name']}</b>\n\n"
                f"Введите ваше имя или псевдоним:",
                reply_markup=get_back_kb(),
                parse_mode="HTML"
            )
            await state.set_state(JoinRoomState.waiting_for_name)
            return
    
    await message.answer_photo(
        photo=FSInputFile(WELCOME_PHOTO),
        caption=(
            "Привет! Я бот <b>Тайный Санта</b> 🎅\n"
            "Помогу организовать обмен подарками!\n\n"
            "Выберите действие:"
        ),
        reply_markup=get_main_keyboard(),
        parse_mode="HTML"
    )

@router.message(Command("create"))
async def cmd_create(message: types.Message, state: FSMContext):
    logger.info(f"🛠️ Пользователь {message.from_user.id} вызвал /create")
    await state.clear()
    sent = await message.answer_photo(
        photo=FSInputFile(CREATE_PHOTO),
        caption="Введите <b>ваше</b> имя или <b>псевдоним</b>:",
        reply_markup=get_back_kb(),
        parse_mode="HTML"
    )
    await state.update_data(photo_message_id=sent.message_id)
    await state.set_state(CreateRoomState.waiting_for_name)

@router.message(Command("join"))
async def cmd_join(message: types.Message, state: FSMContext):
    logger.info(f"🚪 Пользователь {message.from_user.id} вызвал /join")
    await state.clear()
    sent = await message.answer_photo(
        photo=FSInputFile(JOIN_PHOTO),
        caption="Введите <b>ID комнаты</b> (6 цифр):",
        reply_markup=get_back_kb(),
        parse_mode="HTML"
    )
    await state.update_data(photo_message_id=sent.message_id)
    await state.set_state(JoinRoomState.waiting_for_room_id)

@router.message(Command("manage"))
async def cmd_manage(message: types.Message, state: FSMContext):
    logger.info(f"⚙️ Пользователь {message.from_user.id} вызвал /manage")
    await state.clear()
    
    rooms = await db.get_user_rooms(message.from_user.id)
    
    if not rooms:
        await message.answer(
            "❌ Вы не участвуете ни в одной комнате. Создайте или войдите в комнату!",
            parse_mode="HTML"
        )
        return
    
    await message.answer_photo(
        photo=FSInputFile(MANAGE_PHOTO),
        caption="🏠 <b>Выберите комнату для управления:</b>",
        reply_markup=get_rooms_list_kb(rooms),
        parse_mode="HTML"
    )

@router.message(Command("donate"))
async def cmd_donate(message: types.Message, state: FSMContext):
    logger.info(f"💖 Пользователь {message.from_user.id} вызвал /donate")
    await state.clear()
    await message.answer(
        "👋 <b>Привет! Рад, что ты здесь.</b>\n\n"
        "🎅 Скажу честно: я – Санта, но код писать не умею.\n"
        "Поэтому нашёл одного программиста и попросил его сделать бота, чтобы тебе не пришлось возиться с таблицами и бумажками.\n"
        "Он сидел ночами, пил литры чая и в итоге всё сделал. 🍵\n\n"
        "🌟 Бот <b>бесплатный</b>, и я хочу, чтобы таким он остался.\n"
        "Если есть возможность – кинь пару звёзд тому парню, который это всё написал.\n"
        "Ему будет приятно, а мне – ещё приятнее, что его труд оценили. 🌟\n\n"
        "❕ Нет возможности – просто пользуйся на здоровье.\n"
        "Главное, чтобы подарки дарились с душой! 🎁\n\n"
        "Если решил поддержать:\n"
        "⭐ <b>50</b> — На чай (программисты живут на чае) 🍵\n"
        "⭐ <b>100</b> — На вкусняшки (разрабу тоже нужно кушать) 🍩\n"
        "⭐ <b>200</b> — На отдых (программисту тоже нужно выспаться) 😴\n"
        "⭐ <b>500</b> — Ты просто легенда, респект до земли! 🔥\n\n"
        "🎯 <b>Своя сумма?</b> – кнопка ниже!\n\n",
        reply_markup=get_support_kb(),
        parse_mode="HTML"
    )


@router.message(Command("help"))
async def cmd_help(message: types.Message, state: FSMContext):
    logger.info(f"❓ Пользователь {message.from_user.id} вызвал /help")
    await state.clear()
    
    await message.answer_photo(
        photo=FSInputFile(HELP_PHOTO),
        caption=(
            "🎄 <b>О чём хотите узнать?</b>\n"
            "      <i>Санта уже пишет ответ...</i> ✍️"
        ),
        reply_markup=get_help_kb(),
        parse_mode="HTML"
    )

# ========== ОБРАБОТЧИКИ КНОПОК ГЛАВНОГО МЕНЮ ==========

@router.message(F.text == "🛠️ Создать комнату")
async def create_room_start(message: types.Message, state: FSMContext):
    logger.info(f"🛠️ Пользователь {message.from_user.id} нажал 'Создать комнату'")
    await state.clear()
    sent = await message.answer_photo(
        photo=FSInputFile(CREATE_PHOTO),
        caption="Введите <b>ваше</b> имя или <b>псевдоним</b>:",
        reply_markup=get_back_kb(),
        parse_mode="HTML"
    )
    await state.update_data(photo_message_id=sent.message_id)
    await state.set_state(CreateRoomState.waiting_for_name)

@router.message(F.text == "🚪 Войти в комнату")
async def join_room_start(message: types.Message, state: FSMContext):
    logger.info(f"🚪 Пользователь {message.from_user.id} нажал 'Войти в комнату'")
    await state.clear()
    sent = await message.answer_photo(
        photo=FSInputFile(JOIN_PHOTO),
        caption="Введите <b>ID комнаты</b> (6 цифр):",
        reply_markup=get_back_kb(),
        parse_mode="HTML"
    )
    await state.update_data(photo_message_id=sent.message_id)
    await state.set_state(JoinRoomState.waiting_for_room_id)

@router.message(F.text == "⚙️ Управление комнатой")
async def manage_room_start(message: types.Message, state: FSMContext):
    logger.info(f"⚙️ Пользователь {message.from_user.id} нажал 'Управление комнатой'")
    
    rooms = await db.get_user_rooms(message.from_user.id)
    
    if not rooms:
        await message.answer(
            "❌ Вы не участвуете ни в одной комнате. Создайте или войдите в комнату!",
            parse_mode="HTML"
        )
        return
    
    await message.answer_photo(
        photo=FSInputFile(MANAGE_PHOTO),
        caption="🏠 <b>Выберите комнату для управления:</b>",
        reply_markup=get_rooms_list_kb(rooms),
        parse_mode="HTML"
    )

@router.message(F.text == "💰 Поддержать автора")
async def support_start(message: types.Message, state: FSMContext):
    logger.info(f"💰 Пользователь {message.from_user.id} нажал 'Поддержать автора'")
    await state.clear()
    await message.answer(
        "👋 <b>Привет! Рад, что ты здесь.</b>\n\n"
        "🎅 Скажу честно: я – Санта, но код писать не умею.\n"
        "Поэтому нашёл одного программиста и попросил его сделать бота, чтобы тебе не пришлось возиться с таблицами и бумажками.\n"
        "Он сидел ночами, пил литры чая и в итоге всё сделал. 🍵\n\n"
        "🌟 Бот <b>бесплатный</b>, и я хочу, чтобы таким он остался.\n"
        "Если есть возможность – кинь пару звёзд тому парню, который это всё написал.\n"
        "Ему будет приятно, а мне – ещё приятнее, что его труд оценили. 🌟\n\n"
        "❕ Нет возможности – просто пользуйся на здоровье.\n"
        "Главное, чтобы подарки дарились с душой! 🎁\n\n"
        "Если решил поддержать:\n"
        "⭐ <b>50</b> — На чай (программисты живут на чае) 🍵\n"
        "⭐ <b>100</b> — На вкусняшки (разрабу тоже нужно кушать) 🍩\n"
        "⭐ <b>200</b> — На отдых (программисту тоже нужно выспаться) 😴\n"
        "⭐ <b>500</b> — Ты просто легенда, респект до земли! 🔥\n\n"
        "🎯 <b>Своя сумма?</b> – кнопка ниже!\n\n",
        reply_markup=get_support_kb(),
        parse_mode="HTML"
    )

@router.message(F.text == "❓ Помощь")
async def help_button(message: types.Message, state: FSMContext):
    logger.info(f"❓ Пользователь {message.from_user.id} нажал 'Помощь'")
    await state.clear()
    
    await message.answer_photo(
        photo=FSInputFile(HELP_PHOTO),
        caption=(
            "🎄 <b>О чём хотите узнать?</b>\n"
            "      <i>Санта уже пишет ответ...</i> ✍️"
        ),
        reply_markup=get_help_kb(),
        parse_mode="HTML"
    )

# ========== РАЗДЕЛЫ ПОМОЩИ ==========

@router.callback_query(F.data == "help_main")
async def help_main_callback(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    
    await callback.message.edit_media(
        types.InputMediaPhoto(media=FSInputFile(HELP_PHOTO))
    )
    await callback.message.edit_caption(
        caption=(
            "🎄 <b>О чём хотите узнать?</b>\n"
            "      <i>Санта уже пишет ответ...</i> ✍️"
        ),
        reply_markup=get_help_kb(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "help_create")
async def help_create_room(callback: types.CallbackQuery):
    text = (
        "🎁 <b>КАК СОЗДАТЬ КОМНАТУ</b>\n\n"
        "1️⃣ Нажми <b>'🛠️ Создать комнату'</b>\n"
        "2️⃣ Введи своё <b>имя</b> или <b>псевдоним</b>\n"
        "3️⃣ Придумай <b>название комнаты</b>\n"
        "4️⃣ Выбери: нужны ли <b>исключения</b>\n"
        "5️⃣ Напиши <b>список желаний</b> <i>(или пропусти)</i>\n"
        "6️⃣ <b>Отправь ссылку</b> друзьям!\n\n"
        "🎄 <i>Санта рад был помочь!</i> 🎅"
    )
    
    await callback.message.edit_media(
        types.InputMediaPhoto(media=FSInputFile(HELP_PHOTO))
    )
    await callback.message.edit_caption(
        caption=text,
        reply_markup=get_back_to_help_kb(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "help_join")
async def help_join_room(callback: types.CallbackQuery):
    text = (
        "🚪 <b>КАК ВОЙТИ В КОМНАТУ</b>\n\n"
        "1️⃣ Нажми <b>'🚪 Войти в комнату'</b>\n"
        "2️⃣ Введи <b>ID комнаты</b> <i>(6 цифр)</i>\n<i>или перейди по ссылке</i>\n"
        "3️⃣ Введи своё <b>имя</b>\n"
        "4️⃣ Укажи <b>исключение</b> <i>(если нужно)</i>\n"
        "5️⃣ Напиши <b>список желаний</b>\n\n"
        "🎄 <i>Санта рад был помочь!</i> 🎅"
    )
    
    await callback.message.edit_media(
        types.InputMediaPhoto(media=FSInputFile(HELP_PHOTO))
    )
    await callback.message.edit_caption(
        caption=text,
        reply_markup=get_back_to_help_kb(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "help_start_game")
async def help_start_game_info(callback: types.CallbackQuery):
    text = (
        "🎮 <b>КАК НАЧАТЬ ИГРУ (ЖЕРЕБЬЁВКА)</b>\n\n"
        "❕ <b>Только владелец комнаты</b> может начать игру!\n\n"
        "1️⃣ Открой <b>'⚙️ Управление комнатой'</b>\n"
        "2️⃣ Выбери <b>свою комнату</b>\n"
        "3️⃣ Нажми <b>'🎮 Начать игру (Жребий)'</b>\n"
        "4️⃣ Бот <b>распределит</b>, кто кому дарит\n"
        "5️⃣ Каждый получит <b>личное сообщение</b>\n\n"
        "🎄 <i>Санта рад был помочь!</i> 🎅"
    )
    
    await callback.message.edit_media(
        types.InputMediaPhoto(media=FSInputFile(HELP_PHOTO))
    )
    await callback.message.edit_caption(
        caption=text,
        reply_markup=get_back_to_help_kb(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "help_exclusions")
async def help_exclusions_info(callback: types.CallbackQuery):
    text = (
        "🚫 <b>ЧТО ТАКОЕ ИСКЛЮЧЕНИЯ</b>\n\n"
        "Исключения нужны, чтобы определённые люди <b>не попались друг другу</b> при жеребьёвке.\n\n"
        "💡 <b>Пример:</b>\n"
        "Два человека не хотят дарить друг другу — они указывают <b>@username</b> друг друга.\n\n"
        "📝 <b>Как использовать:</b>\n"
        "1️⃣ При создании комнаты выбери <b>'✅ Да, нужны'</b>\n"
        "2️⃣ Укажи <b>@username</b> человека <i>(например: @lena)</i>\n"
        "3️⃣ Бот <b>не даст</b> вам попасться друг другу!\n\n"
        "🎄 <i>Санта рад был помочь!</i> 🎅"
    )
    
    await callback.message.edit_media(
        types.InputMediaPhoto(media=FSInputFile(HELP_PHOTO))
    )
    await callback.message.edit_caption(
        caption=text,
        reply_markup=get_back_to_help_kb(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "help_donate")
async def help_donate_info(callback: types.CallbackQuery):
    text = (
        "💰 <b>КАК ПОДДЕРЖАТЬ АВТОРА</b>\n\n"
        "1️⃣ Нажми <b>'💰 Поддержать автора'</b>\n"
        "2️⃣ Выбери <b>количество звёзд</b>\n"
        "     <i>Или введи своё число</i>\n"
        "3️⃣ <b>Подтверди платёж</b>\n\n"
        "🎄 <i>Санта рад был помочь!</i> 🎅"
    )
    
    await callback.message.edit_media(
        types.InputMediaPhoto(media=FSInputFile(HELP_PHOTO))
    )
    await callback.message.edit_caption(
        caption=text,
        reply_markup=get_back_to_help_kb(),
        parse_mode="HTML"
    )
    await callback.answer()

# ========== СОЗДАНИЕ КОМНАТЫ (FSM) ==========

@router.message(CreateRoomState.waiting_for_name)
async def create_room_name(message: types.Message, state: FSMContext):
    logger.info(f"📝 Пользователь ввёл имя: {message.text}")
    username = message.from_user.username or "без_username"
    await state.update_data(name=message.text, username=username)
    
    try:
        await message.delete()
    except:
        pass
    
    data = await state.get_data()
    photo_msg_id = data.get('photo_message_id')
    
    if photo_msg_id:
        await message.bot.edit_message_caption(
            chat_id=message.chat.id,
            message_id=photo_msg_id,
            caption="Введите <b>название комнаты</b>:",
            parse_mode="HTML"
        )
    
    await state.set_state(CreateRoomState.waiting_for_room_name)

@router.message(CreateRoomState.waiting_for_room_name)
async def create_room_name_proc(message: types.Message, state: FSMContext):
    logger.info(f"🏠 Пользователь ввёл название комнаты: {message.text}")
    await state.update_data(room_name=message.text)
    
    try:
        await message.delete()
    except:
        pass
    
    data = await state.get_data()
    photo_msg_id = data.get('photo_message_id')
    
    if photo_msg_id:
        await message.bot.edit_message_caption(
            chat_id=message.chat.id,
            message_id=photo_msg_id,
            caption="🎁 <b>Нужны ли исключения?</b>\n\nЕсли да, каждый участник сможет указать одного человека, которому он НЕ должен дарить подарок.\n\nВыберите:",
            reply_markup=get_exclusion_yes_no_kb(),
            parse_mode="HTML"
        )
    
    await state.set_state(CreateRoomState.waiting_for_exclusions_choice)

@router.callback_query(F.data == "exclusions_yes", CreateRoomState.waiting_for_exclusions_choice)
async def create_room_exclusions_yes(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.update_data(has_exclusions=True)
    
    await callback.message.edit_caption(
        caption="✅ <b>Режим с исключениями включён!</b>\n\n🚫 <b>Исключение для вас</b>\n\nУкажите <b>@username</b> человека, которому вы НЕ должны дарить подарок.\nНапример: @lena\n\nИли нажмите <b>Пропустить</b>, если исключений нет:",
        reply_markup=get_skip_exclusion_kb(),
        parse_mode="HTML"
    )
    
    await state.set_state(CreateRoomState.waiting_for_owner_exclusion)

@router.callback_query(F.data == "exclusions_no", CreateRoomState.waiting_for_exclusions_choice)
async def create_room_exclusions_no(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.update_data(has_exclusions=False)
    
    await callback.message.edit_caption(
        caption="Напишите <b>список желаний</b>\n(или нажмите <b><i>Пропустить</i></b>):",
        reply_markup=get_skip_inline_kb(),
        parse_mode="HTML"
    )
    await state.set_state(CreateRoomState.waiting_for_wishlist)

@router.callback_query(F.data == "skip_exclusion", CreateRoomState.waiting_for_owner_exclusion)
async def create_room_skip_owner_exclusion(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.update_data(owner_exclusion=None)
    
    await callback.message.edit_caption(
        caption="Напишите <b>список желаний</b>\n(или нажмите <b><i>Пропустить</i></b>):",
        reply_markup=get_skip_inline_kb(),
        parse_mode="HTML"
    )
    await state.set_state(CreateRoomState.waiting_for_wishlist)

@router.message(CreateRoomState.waiting_for_owner_exclusion)
async def create_room_owner_exclusion(message: types.Message, state: FSMContext):
    excluded_username = message.text.strip()
    if not excluded_username.startswith('@'):
        excluded_username = '@' + excluded_username
    
    excluded_username = excluded_username.replace('@', '')
    
    await state.update_data(owner_exclusion=excluded_username.lower())
    
    try:
        await message.delete()
    except:
        pass
    
    data = await state.get_data()
    photo_msg_id = data.get('photo_message_id')
    
    if photo_msg_id:
        await message.bot.edit_message_caption(
            chat_id=message.chat.id,
            message_id=photo_msg_id,
            caption="Напишите <b>список желаний</b>\n(или нажмите <b><i>Пропустить</i></b>):",
            reply_markup=get_skip_inline_kb(),
            parse_mode="HTML"
        )
    
    await state.set_state(CreateRoomState.waiting_for_wishlist)

@router.message(CreateRoomState.waiting_for_wishlist)
async def create_room_wishlist_message(message: types.Message, state: FSMContext):
    try:
        wishlist = message.text
        data = await state.get_data()
        room_id = generate_room_id()
        has_exclusions = data.get('has_exclusions', False)
        
        await db.create_room(room_id, message.from_user.id, data['room_name'], has_exclusions)
        await db.add_participant(room_id, message.from_user.id, data['name'], wishlist, data['username'])
        await set_current_room(state, room_id)
        
        if has_exclusions and 'owner_exclusion' in data and data['owner_exclusion']:
            await db.add_exclusion(room_id, message.from_user.id, data['owner_exclusion'])
            logger.info(f"✅ Добавлено исключение для владельца {message.from_user.id}: @{data['owner_exclusion']}")

        invite_link = f"https://t.me/{BOT_USERNAME}?start={room_id}"
        
        exclusions_text = "✅ (с исключениями)" if has_exclusions else ""
        text = (f"✅ <b>Комната создана!</b>\n"
                f"🏠 <b>{data['room_name']}</b> {exclusions_text}\n\n"
                f"🔑 <b>ID комнаты:</b> <code>{room_id}</code>\n\n"
                f"🔗 <b>Ссылка для приглашения:</b>\n"
                f"{invite_link}\n\n"
                f"Отправьте ссылку друзьям!")
        
        await message.answer(text, parse_mode="HTML", reply_markup=get_room_menu_kb(is_owner=True, is_started=False))
        await state.set_state(None)
        logger.info(f"✅ Комната {room_id} успешно создана (исключения: {has_exclusions})")
    except Exception as e:
        logger.error(f"❌ Ошибка при создании комнаты (текст): {e}", exc_info=True)
        await message.answer(f"❌ Ошибка: {e}")

@router.callback_query(F.data == "skip_wishlist", CreateRoomState.waiting_for_wishlist)
async def create_room_wishlist_skip(callback: types.CallbackQuery, state: FSMContext):
    try:
        await callback.answer()
        
        wishlist = "Не указано"
        data = await state.get_data()
        room_id = generate_room_id()
        has_exclusions = data.get('has_exclusions', False)
        
        await db.create_room(room_id, callback.from_user.id, data['room_name'], has_exclusions)
        await db.add_participant(room_id, callback.from_user.id, data['name'], wishlist, data['username'])
        await set_current_room(state, room_id)
        
        if has_exclusions and 'owner_exclusion' in data and data['owner_exclusion']:
            await db.add_exclusion(room_id, callback.from_user.id, data['owner_exclusion'])
            logger.info(f"✅ Добавлено исключение для владельца {callback.from_user.id}: @{data['owner_exclusion']}")

        invite_link = f"https://t.me/{BOT_USERNAME}?start={room_id}"
        
        exclusions_text = "✅ (с исключениями)" if has_exclusions else ""
        text = (f"✅ <b>Комната создана!</b>\n"
                f"🏠 <b>{data['room_name']}</b> {exclusions_text}\n\n"
                f"🔑 <b>ID комнаты:</b> <code>{room_id}</code>\n\n"
                f"🔗 <b>Ссылка для приглашения:</b>\n"
                f"{invite_link}\n\n"
                f"Отправьте ссылку друзьям!")
        
        await callback.message.answer(text, parse_mode="HTML", reply_markup=get_room_menu_kb(is_owner=True, is_started=False))
        await state.set_state(None)
        logger.info(f"✅ Комната {room_id} успешно создана (пропуск wishlist, исключения: {has_exclusions})")
    except Exception as e:
        logger.error(f"❌ Ошибка при создании комнаты (пропуск): {e}", exc_info=True)
        await callback.message.answer(f"❌ Ошибка: {e}")

# ========== ВХОД В КОМНАТУ (FSM) ==========

@router.message(JoinRoomState.waiting_for_room_id)
async def join_room_id(message: types.Message, state: FSMContext):
    room_id = message.text.strip()
    
    if not room_id.isdigit():
        try:
            await message.delete()
        except:
            pass
        
        data = await state.get_data()
        photo_msg_id = data.get('photo_message_id')
        
        if photo_msg_id:
            await message.bot.edit_message_caption(
                chat_id=message.chat.id,
                message_id=photo_msg_id,
                caption="❌ <b>ID комнаты</b> должен содержать только цифры. Попробуйте снова.",
                parse_mode="HTML"
            )
        return
    
    room = await db.get_room(room_id)
    if not room:
        try:
            await message.delete()
        except:
            pass
        
        data = await state.get_data()
        photo_msg_id = data.get('photo_message_id')
        
        if photo_msg_id:
            await message.bot.edit_message_caption(
                chat_id=message.chat.id,
                message_id=photo_msg_id,
                caption="❌ Комната не найдена. Проверьте <b>ID</b> и попробуйте снова.",
                parse_mode="HTML"
            )
        return
    
    if room['is_started']:
        try:
            await message.delete()
        except:
            pass
        
        data = await state.get_data()
        photo_msg_id = data.get('photo_message_id')
        
        if photo_msg_id:
            await message.bot.edit_message_caption(
                chat_id=message.chat.id,
                message_id=photo_msg_id,
                caption="❌ Игра в этой комнате уже началась, присоединиться нельзя.",
                parse_mode="HTML"
            )
        return

    await set_current_room(state, room_id)
    
    try:
        await message.delete()
    except:
        pass
    
    data = await state.get_data()
    photo_msg_id = data.get('photo_message_id')
    
    if photo_msg_id:
        await message.bot.edit_message_caption(
            chat_id=message.chat.id,
            message_id=photo_msg_id,
            caption="Введите ваше <b>имя</b> или <b>псевдоним</b>:",
            parse_mode="HTML"
        )
    
    await state.set_state(JoinRoomState.waiting_for_name)

@router.message(JoinRoomState.waiting_for_name)
async def join_room_name(message: types.Message, state: FSMContext):
    logger.info(f"📝 Пользователь ввёл имя при входе: {message.text}")
    username = message.from_user.username or "без_username"
    await state.update_data(name=message.text, username=username)
    
    data = await state.get_data()
    room_id = data.get('current_room_id')
    room = await db.get_room(room_id)
    
    try:
        await message.delete()
    except:
        pass
    
    photo_msg_id = data.get('photo_message_id')
    
    if room['has_exclusions']:
        if photo_msg_id:
            await message.bot.edit_message_caption(
                chat_id=message.chat.id,
                message_id=photo_msg_id,
                caption="🚫 <b>Исключения</b>\n\nУкажите <b>@username</b> человека, которому вы НЕ должны дарить подарок.\nНапример: @lena\n\nИли нажмите <b>Пропустить</b>, если исключений нет:",
                reply_markup=get_skip_exclusion_kb(),
                parse_mode="HTML"
            )
        await state.set_state(JoinRoomState.waiting_for_exclusion)
    else:
        if photo_msg_id:
            await message.bot.edit_message_caption(
                chat_id=message.chat.id,
                message_id=photo_msg_id,
                caption="Напишите <b>список желаний</b>\n(или нажмите <b><i>Пропустить</i></b>):",
                reply_markup=get_skip_inline_kb(),
                parse_mode="HTML"
            )
        await state.set_state(JoinRoomState.waiting_for_wishlist)

@router.callback_query(F.data == "skip_exclusion", JoinRoomState.waiting_for_exclusion)
async def join_room_skip_exclusion(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    
    await callback.message.edit_caption(
        caption="Напишите <b>список желаний</b>\n(или нажмите <b><i>Пропустить</i></b>):",
        reply_markup=get_skip_inline_kb(),
        parse_mode="HTML"
    )
    await state.set_state(JoinRoomState.waiting_for_wishlist)

@router.message(JoinRoomState.waiting_for_exclusion)
async def join_room_exclusion(message: types.Message, state: FSMContext):
    excluded_username = message.text.strip()
    if not excluded_username.startswith('@'):
        excluded_username = '@' + excluded_username
    
    excluded_username = excluded_username.replace('@', '')
    
    await state.update_data(exclusion=excluded_username.lower())
    
    try:
        await message.delete()
    except:
        pass
    
    data = await state.get_data()
    photo_msg_id = data.get('photo_message_id')
    
    if photo_msg_id:
        await message.bot.edit_message_caption(
            chat_id=message.chat.id,
            message_id=photo_msg_id,
            caption="Напишите <b>список желаний</b>\n(или нажмите <b><i>Пропустить</i></b>):",
            reply_markup=get_skip_inline_kb(),
            parse_mode="HTML"
        )
    
    await state.set_state(JoinRoomState.waiting_for_wishlist)

@router.message(JoinRoomState.waiting_for_wishlist)
async def join_room_wishlist_message(message: types.Message, state: FSMContext):
    try:
        wishlist = message.text
        data = await state.get_data()
        room_id = data.get('current_room_id')
        
        if not room_id:
            await message.answer(
                "❌ Ошибка: комната не найдена. Попробуйте войти заново.",
                parse_mode="HTML"
            )
            await state.clear()
            return

        await db.add_participant(room_id, message.from_user.id, data['name'], wishlist, data['username'])
        
        if 'exclusion' in data:
            await db.add_exclusion(room_id, message.from_user.id, data['exclusion'])
            logger.info(f"✅ Добавлено исключение для {message.from_user.id}: @{data['exclusion']}")
        
        room = await db.get_room(room_id)
        is_owner = (room['owner_id'] == message.from_user.id)
        
        await message.answer(
            f"✅ Вы успешно присоединились к комнате:\n"
            f"🏠 <b>{room['room_name']}</b>", 
            reply_markup=get_room_menu_kb(is_owner=is_owner, is_started=False),
            parse_mode="HTML"
        )
        
        await notify_participants(message.bot, room_id, data['username'], data['name'], exclude_user_id=message.from_user.id)
        
        await state.set_state(None)
        logger.info(f"✅ Пользователь {message.from_user.id} присоединился к комнате {room_id}")
    except Exception as e:
        logger.error(f"❌ Ошибка в join_room_wishlist_message: {e}", exc_info=True)
        await message.answer(f"❌ Произошла ошибка: {e}")

@router.callback_query(F.data == "skip_wishlist", JoinRoomState.waiting_for_wishlist)
async def join_room_wishlist_skip(callback: types.CallbackQuery, state: FSMContext):
    try:
        await callback.answer()
        wishlist = "Не указано"
        data = await state.get_data()
        room_id = data.get('current_room_id')
        
        if not room_id:
            await callback.message.answer(
                "❌ Ошибка: комната не найдена.",
                parse_mode="HTML"
            )
            await state.clear()
            return

        await db.add_participant(room_id, callback.from_user.id, data['name'], wishlist, data['username'])
        
        if 'exclusion' in data:
            await db.add_exclusion(room_id, callback.from_user.id, data['exclusion'])
            logger.info(f"✅ Добавлено исключение для {callback.from_user.id}: @{data['exclusion']}")
        
        room = await db.get_room(room_id)
        is_owner = (room['owner_id'] == callback.from_user.id)
        
        await callback.message.answer(
            f"✅ Вы успешно присоединились к комнате:\n"
            f"🏠 <b>{room['room_name']}</b>", 
            reply_markup=get_room_menu_kb(is_owner=is_owner, is_started=False),
            parse_mode="HTML"
        )
        
        await notify_participants(callback.bot, room_id, data['username'], data['name'], exclude_user_id=callback.from_user.id)
        
        await state.set_state(None)
        logger.info(f"✅ Пользователь {callback.from_user.id} присоединился к комнате {room_id} (пропуск wishlist)")
    except Exception as e:
        logger.error(f"❌ Ошибка в join_room_wishlist_skip: {e}", exc_info=True)
        await callback.message.answer(f"❌ Ошибка: {e}")

# ========== УПРАВЛЕНИЕ КОМНАТОЙ ==========

@router.callback_query(F.data.startswith("select_room_"))
async def select_room(callback: types.CallbackQuery, state: FSMContext):
    room_id = callback.data.replace("select_room_", "")
    await set_current_room(state, room_id)
    
    room = await db.get_room(room_id)
    is_owner = (room['owner_id'] == callback.from_user.id)
    
    room_link = f"https://t.me/{BOT_USERNAME}?start={room_id}"
    
    await callback.message.edit_caption(
        caption=(
            f"🏠 Вы выбрали комнату:\n"
            f"<b>{room['room_name']}</b>\n\n"
            f"🔗 <b>Ссылка на комнату:</b>\n"
            f"{room_link}"
        ),
        reply_markup=get_room_menu_kb(is_owner=is_owner, is_started=room['is_started']),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "view_participants")
async def view_participants(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    room_id = data.get('current_room_id')
    if not room_id:
        await callback.answer("Сначала выберите комнату через 'Управление комнатой'.", show_alert=True)
        return
    
    participants = await db.get_participants(room_id)
    text = "👥 <b>Участники комнаты:</b>\n\n"
    
    for i, p in enumerate(participants, start=1):
        username = p['username'] if p['username'] else "без_username"
        text += f"{i}. @{username} ({p['name']})\n"
    
    await callback.message.answer(text, parse_mode="HTML", reply_markup=get_back_kb())
    await callback.answer()

@router.callback_query(F.data == "view_my_target")
async def view_my_target(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    room_id = data.get('current_room_id')
    
    if not room_id:
        await callback.answer("Сначала выберите комнату через 'Управление комнатой'.", show_alert=True)
        return
    
    room = await db.get_room(room_id)
    if not room['is_started']:
        await callback.answer("Жребий ещё не брошен!", show_alert=True)
        return
    
    target_id = await db.get_target(room_id, callback.from_user.id)
    
    if not target_id:
        await callback.answer("Вам ещё не назначен получатель!", show_alert=True)
        return
    
    target_name = await db.get_user_name(room_id, target_id)
    target_username = await db.get_user_username(room_id, target_id)
    target_wishlist = await db.get_user_wishlist(room_id, target_id)
    
    if target_wishlist and target_wishlist.lower() != "не указано":
        wishlist_text = target_wishlist
    else:
        wishlist_text = "Отсутствует...\n\nПридётся дарить то, что придумаешь.\nУспехов! 🎁"
    
    text = (f"🎁 <b>Вы дарите подарок для:</b>\n"
            f"👤 @{target_username} ({target_name})\n\n"
            f"📝 <b>Список желаний:</b>\n"
            f"{wishlist_text}\n\n"
            f"Сделайте его счастливым! 🎅")
    
    await callback.message.answer(text, parse_mode="HTML", reply_markup=get_back_kb())
    await callback.answer()

@router.callback_query(F.data == "edit_name")
async def edit_name_start(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer(
        "Введите <b>новое имя</b>:",
        reply_markup=get_back_kb(),
        parse_mode="HTML"
    )
    await state.set_state(EditProfileState.waiting_for_new_name)
    await callback.answer()

@router.message(EditProfileState.waiting_for_new_name)
async def edit_name_proc(message: types.Message, state: FSMContext):
    data = await state.get_data()
    room_id = data.get('current_room_id')
    await db.update_participant(room_id, message.from_user.id, name=message.text)
    await message.answer(
        "✅ <b>Имя</b> обновлено!",
        reply_markup=get_back_kb(),
        parse_mode="HTML"
    )
    await state.set_state(None)

@router.callback_query(F.data == "edit_wishlist")
async def edit_wishlist_start(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer(
        "Введите <b>новый список желаний</b>:",
        reply_markup=get_back_kb(),
        parse_mode="HTML"
    )
    await state.set_state(EditProfileState.waiting_for_new_wishlist)
    await callback.answer()

@router.message(EditProfileState.waiting_for_new_wishlist)
async def edit_wishlist_proc(message: types.Message, state: FSMContext):
    data = await state.get_data()
    room_id = data.get('current_room_id')
    await db.update_participant(room_id, message.from_user.id, wishlist=message.text)
    await message.answer(
        "✅ <b>Список желаний</b> обновлен!",
        reply_markup=get_back_kb(),
        parse_mode="HTML"
    )
    await state.set_state(None)

@router.callback_query(F.data == "leave_room")
async def leave_room(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    room_id = data.get('current_room_id')
    await db.remove_participant(room_id, callback.from_user.id)
    await callback.message.answer(
        "✅ Вы покинули комнату.",
        reply_markup=get_main_keyboard(),
        parse_mode="HTML"
    )
    await state.clear()
    await callback.answer()

# ========== ЖЕРЕБЬЁВКА ==========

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
    
    exclusions = {}
    for user_id in user_ids:
        excluded = await db.get_exclusion(room_id, user_id)
        if excluded:
            excluded_user_id = await db.get_user_id_by_username(room_id, excluded)
            if excluded_user_id:
                exclusions[user_id] = excluded_user_id
                logger.info(f"🚫 Исключение: {user_id} не должен дарить {excluded_user_id}")

    shuffled_ids = user_ids.copy()
    max_attempts = 1000
    attempt = 0
    
    while attempt < max_attempts:
        random.shuffle(shuffled_ids)
        valid = True
        
        for i, user_id in enumerate(user_ids):
            target_id = shuffled_ids[i]
            if user_id == target_id:
                valid = False
                break
            if user_id in exclusions and exclusions[user_id] == target_id:
                valid = False
                break
        
        if valid:
            break
        attempt += 1
    
    if attempt >= max_attempts:
        await callback.message.answer(
            "❌ <b>Ошибка!</b> Невозможно распределить подарки с текущими исключениями.\n\n"
            "Попробуйте убрать некоторые исключения или добавьте больше участников.",
            parse_mode="HTML"
        )
        return

    targets = {user_ids[i]: shuffled_ids[i] for i in range(len(user_ids))}
    await db.assign_targets(room_id, targets)
    await db.set_game_started(room_id)

    await callback.message.answer(
        "🎉 <b>Жребий брошен!</b> Игра началась!",
        parse_mode="HTML"
    )
    
    for user_id, target_id in targets.items():
        try:
            target_name = await db.get_user_name(room_id, target_id)
            target_username = await db.get_user_username(room_id, target_id)
            target_wishlist = await db.get_user_wishlist(room_id, target_id)
            
            if target_wishlist and target_wishlist.lower() != "не указано":
                wishlist_text = target_wishlist
            else:
                wishlist_text = "Отсутствует...\n\nПридётся дарить то, что придумаешь.\nУспехов! 🎁"
            
            message_text = (f"🎁 <b>Готовь подарок для:</b>\n"
                           f"👤 @{target_username} ({target_name})\n\n"
                           f"📝 <b>Список желаний:</b>\n"
                           f"{wishlist_text}\n\n"
                           f"Сделайте его счастливым! 🎅")
            
            await callback.bot.send_message(user_id, message_text, parse_mode="HTML")
            logger.info(f"✅ Личное сообщение отправлено пользователю {user_id}")
            
        except Exception as e:
            logger.error(f"❌ Ошибка при отправке сообщения пользователю {user_id}: {e}")
            try:
                target_name = await db.get_user_name(room_id, target_id)
                simple_text = f"🎁 Готовь подарок для:\n{target_name}\n\nСделайте его счастливым! 🎅"
                await callback.bot.send_message(user_id, simple_text)
                logger.info(f"✅ Упрощённое сообщение отправлено пользователю {user_id}")
            except Exception as e2:
                logger.error(f"❌ Не удалось отправить даже упрощённое сообщение пользователю {user_id}: {e2}")

    await callback.answer("Игра началась!")

# ========== УДАЛЕНИЕ КОМНАТЫ ==========

@router.callback_query(F.data == "delete_room_confirm")
async def delete_room_confirm(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    room_id = data.get('current_room_id')
    
    if not room_id:
        await callback.answer("Сначала выберите комнату.", show_alert=True)
        return
    
    room = await db.get_room(room_id)
    
    if room['owner_id'] != callback.from_user.id:
        await callback.answer("Только владелец может удалить комнату!", show_alert=True)
        return
    
    await callback.message.answer(
        f"⚠️ <b>Вы уверены, что хотите удалить комнату?</b>\n\n"
        f"🏠 <b>{room['room_name']}</b>\n\n"
        f"❗ Это действие нельзя отменить!\n"
        f"Все участники и данные будут удалены.",
        reply_markup=get_delete_confirm_kb(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "delete_room_yes")
async def delete_room_yes(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    room_id = data.get('current_room_id')
    
    if not room_id:
        await callback.answer("Комната не найдена.", show_alert=True)
        return
    
    room = await db.get_room(room_id)
    
    if room['owner_id'] != callback.from_user.id:
        await callback.answer("Только владелец может удалить комнату!", show_alert=True)
        return
    
    room_name = room['room_name']
    
    try:
        await db.delete_room(room_id)
        await state.clear()
        
        await callback.message.answer(
            f"🗑️ Комната <b>{room_name}</b> успешно удалена!",
            reply_markup=get_main_keyboard(),
            parse_mode="HTML"
        )
        logger.info(f"🗑️ Пользователь {callback.from_user.id} удалил комнату {room_id}")
    except Exception as e:
        logger.error(f"❌ Ошибка при удалении комнаты: {e}")
        await callback.message.answer(
            f"❌ Ошибка при удалении комнаты: {e}",
            parse_mode="HTML"
        )
    
    await callback.answer()

@router.callback_query(F.data == "delete_room_no")
async def delete_room_no(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    room_id = data.get('current_room_id')
    
    if not room_id:
        await callback.answer("Комната не найдена.", show_alert=True)
        return
    
    room = await db.get_room(room_id)
    is_owner = (room['owner_id'] == callback.from_user.id)
    
    room_link = f"https://t.me/{BOT_USERNAME}?start={room_id}"
    
    await callback.message.answer(
        f"❌ Удаление отменено.\n\n"
        f"🏠 Вы выбрали комнату:\n"
        f"<b>{room['room_name']}</b>\n\n"
        f"🔗 <b>Ссылка на комнату:</b>\n"
        f"{room_link}",
        reply_markup=get_room_menu_kb(is_owner=is_owner, is_started=room['is_started']),
        parse_mode="HTML"
    )
    logger.info(f"❌ Пользователь {callback.from_user.id} отменил удаление комнаты {room_id}")
    await callback.answer()

# ========== ПОДДЕРЖКА АВТОРА (ЗВЁЗДЫ) ==========

async def send_stars_invoice(callback_or_message, star_amount: int, user_id: int):
    prices = [LabeledPrice(label=f"Поддержка бота ({star_amount} звёзд)", amount=star_amount)]
    
    title = f"Благодарность автору — {star_amount} звёзд"
    description = (
        f"Остался последний шаг! Подтвердите платёж звёздами! 💖"
    )
    
    try:
        if isinstance(callback_or_message, types.CallbackQuery):
            await callback_or_message.bot.send_invoice(
                chat_id=user_id,
                title=title,
                description=description,
                payload=f"support_stars_{star_amount}_{user_id}",
                provider_token="",
                currency="XTR",
                prices=prices,
            )
        else:
            await callback_or_message.bot.send_invoice(
                chat_id=user_id,
                title=title,
                description=description,
                payload=f"support_stars_{star_amount}_{user_id}",
                provider_token="",
                currency="XTR",
                prices=prices,
            )
    except Exception as e:
        logger.error(f"❌ Ошибка при создании инвойса: {e}")
        if isinstance(callback_or_message, types.CallbackQuery):
            await callback_or_message.message.answer(
                "❌ Не удалось создать платёж. Попробуйте позже.",
                reply_markup=get_back_kb(),
                parse_mode="HTML"
            )
        else:
            await callback_or_message.answer(
                "❌ Не удалось создать платёж. Попробуйте позже.",
                reply_markup=get_back_kb(),
                parse_mode="HTML"
            )

@router.callback_query(F.data == "support_stars_50")
async def support_stars_50(callback: types.CallbackQuery):
    await send_stars_invoice(callback, 50, callback.from_user.id)
    await callback.answer()

@router.callback_query(F.data == "support_stars_100")
async def support_stars_100(callback: types.CallbackQuery):
    await send_stars_invoice(callback, 100, callback.from_user.id)
    await callback.answer()

@router.callback_query(F.data == "support_stars_200")
async def support_stars_200(callback: types.CallbackQuery):
    await send_stars_invoice(callback, 200, callback.from_user.id)
    await callback.answer()

@router.callback_query(F.data == "support_stars_500")
async def support_stars_500(callback: types.CallbackQuery):
    await send_stars_invoice(callback, 500, callback.from_user.id)
    await callback.answer()

@router.callback_query(F.data == "support_stars_custom")
async def support_stars_custom(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer(
        "✏️ <b>Введите количество звёзд:</b>\n\n"
        "Минимум: <b>1 звезда</b>\n"
        "Максимум: <b>10000 звёзд</b>\n\n"
        "Напишите число:",
        reply_markup=get_back_kb(),
        parse_mode="HTML"
    )
    await state.set_state(SupportState.waiting_for_stars_amount)
    await callback.answer()

@router.message(SupportState.waiting_for_stars_amount)
async def process_stars_amount(message: types.Message, state: FSMContext):
    try:
        amount = int(message.text.strip())
        
        if amount < 1:
            await message.answer(
                "❌ Минимальное количество — <b>1 звезда</b>.\n\n"
                "Введите число от 1 до 10000:",
                parse_mode="HTML"
            )
            return
        
        if amount > 10000:
            await message.answer(
                "❌ Максимальное количество — <b>10000 звёзд</b>.\n\n"
                "Введите число от 1 до 10000:",
                parse_mode="HTML"
            )
            return
        
        await send_stars_invoice(message, amount, message.from_user.id)
        await state.set_state(None)
        logger.info(f"⭐ Пользователь {message.from_user.id} выбрал поддержку {amount} звёзд")
        
    except ValueError:
        await message.answer(
            "❌ Пожалуйста, введите <b>число</b> (например: 150)\n\n"
            "Введите количество звёзд от 1 до 10000:",
            parse_mode="HTML"
        )

@router.pre_checkout_query()
async def pre_checkout_handler(pre_checkout_query: types.PreCheckoutQuery):
    await pre_checkout_query.answer(ok=True)

@router.message(F.successful_payment)
async def successful_payment(message: types.Message):
    payment = message.successful_payment
    
    if payment.invoice_payload.startswith("support_stars"):
        await message.answer(
            f"⭐ <b>Спасибо за {payment.total_amount} звёзд!</b>\n\n"
            "Автор рад получить от вас презент! 💖\n"
            "Спасибо, что цените его труд! 🙏",
            parse_mode="HTML"
        )
        logger.info(f"⭐ Получены звёзды от {message.from_user.id}: {payment.total_amount} XTR")

# ========== НАЗАД В МЕНЮ ==========

@router.callback_query(F.data == "back_to_menu")
async def back_to_menu(callback: types.CallbackQuery, state: FSMContext):
    logger.info("🔙 Пользователь нажал 'Назад в меню'")
    await state.clear()
    await callback.message.answer(
        "Привет! Я бот <b>Тайный Санта</b> 🎅\n"
        "Выберите действие:",
        reply_markup=get_main_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()
