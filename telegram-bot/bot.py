# Telegram bot for haircut registration using SuiteCRM API
# Features: 
# - Show available dates (2 weeks)
# - Paginate weeks
# - Show time slots
# - Back button
# - Book slot (set status to Booked)
# - Register and store user in SuiteCRM Contacts

import logging
import yaml
import requests
from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (ApplicationBuilder, CallbackQueryHandler, CommandHandler,
                          ConversationHandler, ContextTypes, MessageHandler, filters)

# Conversation states
SELECT_DATE, SELECT_TIME, REGISTER_PHONE = range(3)

# Load config
def load_config():
    with open("config.yaml", "r") as f:
        return yaml.safe_load(f)

cfg = load_config()
logging.basicConfig(level=logging.DEBUG)

# In-memory user ID to Contact ID map
user_registry = {}

# Get SuiteCRM token
def get_token():
    url = f"{cfg['suitecrm']['url']}/Api/access_token"
    data = {
        "grant_type": "password",
        "client_id": cfg['suitecrm']['client_id'],
        "client_secret": cfg['suitecrm']['client_secret'],
        "username": cfg['suitecrm']['username'],
        "password": cfg['suitecrm']['password'],
        "platform": "base"
    }
    res = requests.post(url, data=data)
    return res.json()["access_token"]

# Fetch meetings grouped by date
def get_available_dates(token):
    url = f"{cfg['suitecrm']['url']}/Api/V8/module/Meetings"
    headers = {"Authorization": f"Bearer {token}"}
    params = {
        "filter[0][status]": "Available",
        "fields": "id,date_start",
        "max_num": 100
    }
    res = requests.get(url, headers=headers, params=params).json()
    dates = {}
    for item in res['data']:
        date_str = item['attributes']['date_start']
        dt = datetime.strptime(date_str, "%Y-%m-%dT%H:%M:%S%z")
        day = dt.date().isoformat()
        dates.setdefault(day, []).append((dt.strftime("%H:%M"), item['id']))
    return dates

# Book a meeting slot
def book_meeting(token, meeting_id, contact_id):
    url = f"{cfg['suitecrm']['url']}/Api/V8/module/Meetings/{meeting_id}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    data = {
        "data": {
            "type": "Meetings",
            "id": meeting_id,
            "attributes": {
                "status": "Booked",
                "contact_id_c": contact_id
            }
        }
    }
    requests.patch(url, headers=headers, json=data)

# Create contact in SuiteCRM
def create_contact(token, name, phone):
    url = f"{cfg['suitecrm']['url']}/Api/V8/module/Contacts"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    data = {
        "data": {
            "type": "Contacts",
            "attributes": {
                "first_name": name,
                "phone_mobile": phone,
                "description": "Зарегистрирован через Telegram"
            }
        }
    }
    r = requests.post(url, headers=headers, json=data)
    r.raise_for_status()
    return r.json()['data']['id']

# Start command
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id not in user_registry:
        await update.message.reply_text("Добро пожаловать! Пожалуйста, введите ваш номер телефона для регистрации:")
        return REGISTER_PHONE

    context.user_data.clear()
    context.user_data['week_offset'] = 0
    token = get_token()
    context.user_data['slots'] = get_available_dates(token)
    return await send_date_keyboard(update, context)

# Register phone and create contact
async def register_phone(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    phone = update.message.text.strip()
    name = update.effective_user.first_name or "Пользователь"
    token = get_token()
    contact_id = create_contact(token, name, phone)
    user_registry[user_id] = contact_id
    await update.message.reply_text("Спасибо! Теперь вы можете выбрать дату для записи:")
    return await start(update, context)

# Helper: build date buttons
async def send_date_keyboard(update, context):
    offset = context.user_data['week_offset']
    slots = context.user_data['slots']
    today = datetime.today().date()
    days = sorted(slots.keys())
    days_in_range = [d for d in days if today <= datetime.strptime(d, "%Y-%m-%d").date() < today + timedelta(weeks=offset+2)]
    days_to_show = days_in_range[offset*7:(offset+2)*7]
    keyboard = [[InlineKeyboardButton(d, callback_data=f"date:{d}")] for d in days_to_show]
    nav_buttons = []
    if offset > 0:
        nav_buttons.append(InlineKeyboardButton("⬅️ Назад", callback_data="nav:prev"))
    if len(days_in_range) > (offset+2)*7:
        nav_buttons.append(InlineKeyboardButton("➡️ Следующая неделя", callback_data="nav:next"))
    if nav_buttons:
        keyboard.append(nav_buttons)
    reply_markup = InlineKeyboardMarkup(keyboard)
    if update.message:
        await update.message.reply_text("Выберите дату:", reply_markup=reply_markup)
    else:
        await update.callback_query.edit_message_text("Выберите дату:", reply_markup=reply_markup)
    return SELECT_DATE

# Handle button clicks
async def handle_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    if data.startswith("date:"):
        selected_date = data.split(":")[1]
        context.user_data['selected_date'] = selected_date
        time_slots = context.user_data['slots'][selected_date]
        keyboard = [[InlineKeyboardButton(t, callback_data=f"time:{tid}")] for t, tid in time_slots]
        keyboard.append([InlineKeyboardButton("🔙 Назад к датам", callback_data="nav:back")])
        await query.edit_message_text(f"Выберите время на {selected_date}:", reply_markup=InlineKeyboardMarkup(keyboard))
        return SELECT_TIME

    elif data.startswith("time:"):
        context.user_data['selected_meeting_id'] = data.split(":")[1]
        user_id = query.from_user.id
        contact_id = user_registry.get(user_id)
        if contact_id:
            token = get_token()
            book_meeting(token, context.user_data['selected_meeting_id'], contact_id)
            await query.edit_message_text("Вы успешно записаны! До встречи ✂️")
        else:
            await query.edit_message_text("Ошибка: контакт не найден.")
        return ConversationHandler.END

    elif data == "nav:next":
        context.user_data['week_offset'] += 1
        return await send_date_keyboard(update, context)

    elif data == "nav:prev":
        context.user_data['week_offset'] -= 1
        return await send_date_keyboard(update, context)

    elif data == "nav:back":
        return await send_date_keyboard(update, context)

# Отмена
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Запись отменена.")
    return ConversationHandler.END

# Main
def main():
    app = ApplicationBuilder().token(cfg['telegram_token']).build()
    conv = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            SELECT_DATE: [CallbackQueryHandler(handle_buttons)],
            SELECT_TIME: [CallbackQueryHandler(handle_buttons)],
            REGISTER_PHONE: [MessageHandler(filters.TEXT & ~filters.COMMAND, register_phone)]
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )
    app.add_handler(conv)
    app.run_polling()

if __name__ == '__main__':
    main()
