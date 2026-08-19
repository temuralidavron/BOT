from aiogram.fsm.state import State, StatesGroup


class Registration(StatesGroup):
    name = State()
    phone = State()


class Checkout(StatesGroup):
    phone = State()
    location = State()
    comment = State()
    payment = State()
    confirm = State()


class Profile(StatesGroup):
    name = State()
    phone = State()
