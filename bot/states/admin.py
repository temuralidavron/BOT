from aiogram.fsm.state import State, StatesGroup


class AdminBroadcast(StatesGroup):
    text = State()
    confirm = State()


class AdminCancel(StatesGroup):
    reason = State()
