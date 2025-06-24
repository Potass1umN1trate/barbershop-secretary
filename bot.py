import os
from aiogram import Bot, Dispatcher, types
from aiogram.types import Message
from aiogram.filters import CommandStart
from aiogram.utils.keyboard import InlineKeyboardBuilder
import asyncio

TOKEN = os.getenv("BOT_TOKEN")
bot = Bot(token=TOKEN)
dp = Dispatcher()

# Initial inline keyboard setup
def get_initial_keyboard():
    builder = InlineKeyboardBuilder()
    builder.button(text="На чай ☕️", callback_data="tips")
    builder.button(text="Как добраться 📍", callback_data="how_to_get")
    builder.adjust(1)
    return builder.as_markup()


@dp.message(CommandStart())
async def send_welcome(message: Message):
    await message.answer(
        "💈 Привет!\n"
        "Я – твой персональный барбер, готов сделать тебе идеальную стрижку!\n"
        "Забронируй удобное время прямо сейчас: [Записаться](https://dikidi.net/1865503)",
        parse_mode="Markdown",
        reply_markup=get_initial_keyboard()
    )

@dp.callback_query(lambda c: c.data == 'tips')
async def send_payment_details(callback_query: types.CallbackQuery):
    await callback_query.message.answer("Оплата на чай ☕️: Реквизиты будут скоро добавлены!")
    await callback_query.answer()

@dp.callback_query(lambda c: c.data == 'how_to_get')
async def send_how_to_get(callback_query: types.CallbackQuery):
    await callback_query.message.answer("Видео, как добраться 📍, скоро будет добавлено!")
    await callback_query.answer()

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
