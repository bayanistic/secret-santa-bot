from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

def get_main_keyboard():
    kb = ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text="🛠️ Создать комнату")],
        [KeyboardButton(text="🚪 Войти в комнату")]
    ], resize_keyboard=True)
    return kb

def get_skip_inline_kb():
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⏭️ Пропустить", callback_data="skip_wishlist")]
    ])
    return kb

def get_room_menu_kb(is_owner: bool, is_started: bool):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👥 Участники", callback_data="view_participants")],
        [InlineKeyboardButton(text="✏️ Изменить имя", callback_data="edit_name"),
         InlineKeyboardButton(text="🎁 Изменить желания", callback_data="edit_wishlist")],
        [InlineKeyboardButton(text="🚪 Покинуть комнату", callback_data="leave_room")]
    ])
    if is_owner and not is_started:
        kb.inline_keyboard.append([InlineKeyboardButton(text="🎮 Начать игру (Жребий)", callback_data="start_game")])
    return kb

def get_back_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 Назад в меню", callback_data="back_to_menu")]
    ])
