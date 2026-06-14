from aiogram.fsm.state import State, StatesGroup

class CreateRoomState(StatesGroup):
    """Состояния для создания комнаты"""
    waiting_for_name = State()
    waiting_for_room_name = State()
    waiting_for_exclusions_choice = State()
    waiting_for_owner_exclusion = State()  # Новое состояние
    waiting_for_wishlist = State()

class JoinRoomState(StatesGroup):
    """Состояния для входа в комнату"""
    waiting_for_room_id = State()
    waiting_for_name = State()
    waiting_for_exclusion = State()
    waiting_for_wishlist = State()

class EditProfileState(StatesGroup):
    """Состояния для редактирования профиля"""
    waiting_for_new_name = State()
    waiting_for_new_wishlist = State()

class ManageRoomState(StatesGroup):
    """Состояния для управления комнатой"""
    selecting_room = State()

class SupportState(StatesGroup):
    """Состояния для поддержки автора"""
    waiting_for_stars_amount = State()
