import os
from aiogram import Bot, Dispatcher, types
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, FSInputFile
from aiogram.filters import CommandStart
import asyncio

TOKEN = os.getenv("BOT_TOKEN")
bot = Bot(token=TOKEN)
dp = Dispatcher()

# Initial reply keyboard setup
def get_initial_keyboard():
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Чаюха ☕️")],
            [KeyboardButton(text="Как добраться 📍")],
            [KeyboardButton(text="Записаться 📝")]
        ],
        resize_keyboard=True
    )
    return keyboard

# Payment method selection keyboard
def get_payment_methods_keyboard():
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Карта 💳"), KeyboardButton(text="ЕРИП 📲")],
            [KeyboardButton(text="Назад ⬅️")]
        ],
        resize_keyboard=True
    )
    return keyboard

@dp.message(CommandStart())
async def send_welcome(message: Message):
    await message.answer(
        "💈 Привет!\n"
        "Я – твой персональный барбер, готов сделать тебе идеальную стрижку!\n"
        "Забронируй удобное время прямо сейчас: [Записаться](https://dikidi.net/1865503)",
        parse_mode="Markdown",
        reply_markup=get_initial_keyboard()
    )

@dp.message(lambda message: message.text == "Чаюха ☕️")
async def ask_payment_method(message: Message):
    await message.answer("Выбери способ оплаты:", reply_markup=get_payment_methods_keyboard())

@dp.message(lambda message: message.text == "Карта 💳")
async def send_card_details(message: Message):
    await message.answer("Оплата по номеру карты Альфа-банк: 5208 1300 0416 9813")

@dp.message(lambda message: message.text == "ЕРИП 📲")
async def send_sbp_details(message: Message):
    await message.answer("Оплата по ЕРИП: Банковские, финансовые услуги → Банки, НКФО → Альфа-Банк → Пополнение счета → Ввести номер телефона → +375292347725")

@dp.message(lambda message: message.text == "Назад ⬅️")
async def go_back_to_main_menu(message: Message):
    await message.answer("Возвращаемся в главное меню.", reply_markup=get_initial_keyboard())

@dp.message(lambda message: message.text == "Как добраться 📍")
async def send_video_instructions(message: Message):
    video_path = "barbershop_direction.mp4"  # Make sure this file exists in your working directory
    if os.path.exists(video_path):
        await message.answer("Уже летит... 🚀")
        video = FSInputFile(video_path)
        await message.answer_video(video, caption="Вот как к нам добраться!\n 👉 [Петра Мстиславца, 8. Цокольный этаж](https://yandex.by/maps/-/CHg6eVp2)", parse_mode="Markdown")
    else:
        await message.answer("Видео, как добраться 📍, скоро будет добавлено!")

# Handler for "Записаться" button
@dp.message(lambda message: message.text == "Записаться 📝" or message.text == "Записаться")
async def book_appointment(message: Message):
    await message.answer(
        "Забронировать удобное время можно тут 👉 [Записаться](https://dikidi.net/1865503)",
        parse_mode="Markdown"
    )

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
