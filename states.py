from aiogram.fsm.state import State, StatesGroup

class CreateRoomState(StatesGroup):
    """Состояния для создания комнаты"""
    waiting_for_name = State()          # Ожидание имени
    waiting_for_room_name = State()     # Ожидание названия комнаты
    waiting_for_wishlist = State()      # Ожидание списка желаний

class JoinRoomState(StatesGroup):
    """Состояния для входа в комнату"""
    waiting_for_room_id = State()       # Ожидание ID комнаты
    waiting_for_name = State()          # Ожидание имени
    waiting_for_wishlist = State()      # Ожидание списка желаний

class EditProfileState(StatesGroup):
    """Состояния для редактирования профиля"""
    waiting_for_new_name = State()      # Ожидание нового имени
    waiting_for_new_wishlist = State()  # Ожидание нового списка желаний

class ManageRoomState(StatesGroup):
    """Состояния для управления комнатой"""
    selecting_room = State()            # Выбор комнаты
