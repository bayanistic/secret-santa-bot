from aiogram.fsm.state import State, StatesGroup

class CreateRoomState(StatesGroup):
    waiting_for_name = State()
    waiting_for_room_name = State()
    waiting_for_wishlist = State()

class JoinRoomState(StatesGroup):
    waiting_for_room_id = State()
    waiting_for_wishlist = State()
    waiting_for_name = State()

class EditProfileState(StatesGroup):
    waiting_for_new_name = State()
    waiting_for_new_wishlist = State()
