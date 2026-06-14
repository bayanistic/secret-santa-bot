from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

def get_main_keyboard():
    """Главная клавиатура с пятью кнопками"""
    kb = ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text="🛠️ Создать комнату")],
        [KeyboardButton(text="🚪 Войти в комнату")],
        [KeyboardButton(text="⚙️ Управление комнатой")],
        [KeyboardButton(text="💰 Поддержать автора")],
        [KeyboardButton(text="❓ Помощь")]
    ], resize_keyboard=True)
    return kb

def get_skip_inline_kb():
    """Кнопка 'Пропустить' для списка желаний"""
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⏭️ Пропустить", callback_data="skip_wishlist")]
    ])
    return kb

def get_exclusion_yes_no_kb():
    """Кнопки Да/Нет для вопроса об исключениях"""
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Да, нужны", callback_data="exclusions_yes"),
            InlineKeyboardButton(text="❌ Нет", callback_data="exclusions_no")
        ]
    ])
    return kb

def get_skip_exclusion_kb():
    """Кнопка 'Пропустить' для исключения"""
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⏭️ Пропустить (без исключений)", callback_data="skip_exclusion")]
    ])
    return kb

def get_support_kb():
    """Клавиатура выбора количества звёзд для поддержки"""
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⭐ 50 звёзд", callback_data="support_stars_50")],
        [InlineKeyboardButton(text="⭐ 100 звёзд", callback_data="support_stars_100")],
        [InlineKeyboardButton(text="⭐ 200 звёзд", callback_data="support_stars_200")],
        [InlineKeyboardButton(text="⭐ 500 звёзд", callback_data="support_stars_500")],
        [InlineKeyboardButton(text="✏️ Ввести своё количество", callback_data="support_stars_custom")],
        [InlineKeyboardButton(text="🔙 Назад в меню", callback_data="back_to_menu")]
    ])
    return kb

def get_room_menu_kb(is_owner: bool, is_started: bool):
    """Меню комнаты"""
    kb = InlineKeyboardMarkup(inline_keyboard=[])
    
    if is_started:
        kb.inline_keyboard.append([
            InlineKeyboardButton(text="👀 Кому я дарю подарок?", callback_data="view_my_target")
        ])
    
    kb.inline_keyboard.append([
        InlineKeyboardButton(text="👥 Участники", callback_data="view_participants")
    ])
    kb.inline_keyboard.append([
        InlineKeyboardButton(text="✏️ Изменить имя", callback_data="edit_name")
    ])
    kb.inline_keyboard.append([
        InlineKeyboardButton(text=" Изменить желания", callback_data="edit_wishlist")
    ])
    kb.inline_keyboard.append([
        InlineKeyboardButton(text="🚪 Покинуть комнату", callback_data="leave_room")
    ])
    
    if is_owner and not is_started:
        kb.inline_keyboard.append([
            InlineKeyboardButton(text="🎮 Начать игру (Жребий)", callback_data="start_game")
        ])
        kb.inline_keyboard.append([
            InlineKeyboardButton(text="️ Удалить комнату", callback_data="delete_room_confirm")
        ])
    
    return kb

def get_back_kb():
    """Кнопка 'Назад в меню'"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 Назад в меню", callback_data="back_to_menu")]
    ])

def get_rooms_list_kb(rooms):
    """Клавиатура со списком комнат пользователя"""
    kb = InlineKeyboardMarkup(inline_keyboard=[])
    for room in rooms:
        kb.inline_keyboard.append([
            InlineKeyboardButton(
                text=f"🏠 {room['room_name']}",
                callback_data=f"select_room_{room['room_id']}"
            )
        ])
    kb.inline_keyboard.append([
        InlineKeyboardButton(text="🔙 Назад в меню", callback_data="back_to_menu")
    ])
    return kb

def get_delete_confirm_kb():
    """Клавиатура подтверждения удаления комнаты"""
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Да, удалить", callback_data="delete_room_yes"),
            InlineKeyboardButton(text="❌ Отмена", callback_data="delete_room_no")
        ]
    ])
    return kb

def get_help_kb():
    """Клавиатура с разделами помощи"""
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎁 Как создать комнату", callback_data="help_create")],
        [InlineKeyboardButton(text="🚪 Как войти в комнату", callback_data="help_join")],
        [InlineKeyboardButton(text="🎮 Как начать игру", callback_data="help_start_game")],
        [InlineKeyboardButton(text="🚫 Что такое исключения", callback_data="help_exclusions")],
        [InlineKeyboardButton(text="💰 Как поддержать автора", callback_data="help_donate")],
        [InlineKeyboardButton(text="🔙 Назад в меню", callback_data="back_to_menu")]
    ])
    return kb

def get_back_to_help_kb():
    """Кнопка назад к помощи"""
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=" Назад к помощи", callback_data="help_main")]
    ])
    return kb
