import logging
import os
from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (ApplicationBuilder, CallbackQueryHandler, CommandHandler,
                          ConversationHandler, ContextTypes, MessageHandler, filters)

from googleapiclient.discovery import build
from google.oauth2 import service_account

# --- Google Sheets setup ---
SPREADSHEET_ID = 'YOUR_SHEET_ID'
SLOTS_RANGE = 'Slots!A2:E'  # Adjust range if needed
USERS_RANGE = 'Users!A2:C'

SCOPES = ['https://www.googleapis.com/auth/spreadsheets']
CREDS = service_account.Credentials.from_service_account_file('service_account.json', scopes=SCOPES)
sheets_service = build('sheets', 'v4', credentials=CREDS)
sheet = sheets_service.spreadsheets()

# --- Telegram bot states ---
SELECT_DATE, SELECT_TIME, REGISTER_PHONE = range(3)
logging.basicConfig(level=logging.DEBUG)

# --- In-memory user map ---
user_registry = {}

# --- Google Sheets operations ---

def get_slots():
    result = sheet.values().get(spreadsheetId=SPREADSHEET_ID, range=SLOTS_RANGE).execute()
    rows = result.get('values', [])
    slots = {}
    slot_ids = {}
    for row in rows:
        slot_id, date_str, time_str, status, user_id = row + [''] * (5 - len(row))
        if status == "Available":
            slots.setdefault(date_str, []).append((time_str, slot_id))
            slot_ids[(date_str, time_str)] = slot_id
    return slots, slot_ids

def book_slot(slot_id, telegram_id):
    all_slots = sheet.values().get(spreadsheetId=SPREADSHEET_ID, range=SLOTS_RANGE).execute().get('values', [])
    for idx, row in enumerate(all_slots):
        if row[0] == slot_id:
            cell_range = f'Slots!D{idx+2}:E{idx+2}'  # D=status, E=user_id
            sheet.values().update(
                spreadsheetId=SPREADSHEET_ID, range=cell_range, valueInputOption='RAW',
                body={'values': [["Booked", str(telegram_id)]]}
            ).execute()
            break

def get_or_create_user(telegram_id, name, phone=None):
    result = sheet.values().get(spreadsheetId=SPREADSHEET_ID, range=USERS_RANGE).execute()
    rows = result.get('values', [])
    for row in rows:
        if row[0] == str(telegram_id):
            return row[0]
    # Register new user
    user_data = [[str(telegram_id), name, phone or ""]]
    sheet.values().append(
        spreadsheetId=SPREADSHEET_ID, range='Users!A2', valueInputOption='RAW',
        body={'values': user_data}
    ).execute()
    return str(telegram_id)

# --- Telegram bot handlers ---

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id not in user_registry:
        await update.message.reply_text("Добро пожаловать! Введите ваш номер телефона для регистрации:")
        return REGISTER_PHONE
    context.user_data.clear()
    context.user_data['week_offset'] = 0
    slots, slot_ids = get_slots()
    context.user_data['slots'] = slots
    context.user_data['slot_ids'] = slot_ids
    return await send_date_keyboard(update, context)

async def register_phone(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    phone = update.message.text.strip()
    name = update.effective_user.first_name or "Пользователь"
    get_or_create_user(user_id, name, phone)
    user_registry[user_id] = user_id
    await update.message.reply_text("Спасибо! Теперь выберите дату для записи:")
    return await start(update, context)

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

async def handle_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    if data.startswith("date:"):
        selected_date = data.split(":")[1]
        context.user_data['selected_date'] = selected_date
        time_slots = context.user_data['slots'][selected_date]
        keyboard = [[InlineKeyboardButton(t, callback_data=f"time:{context.user_data['slot_ids'][(selected_date, t)]}")]
                    for t, _ in time_slots]
        keyboard.append([InlineKeyboardButton("🔙 Назад к датам", callback_data="nav:back")])
        await query.edit_message_text(f"Выберите время на {selected_date}:", reply_markup=InlineKeyboardMarkup(keyboard))
        return SELECT_TIME

    elif data.startswith("time:"):
        slot_id = data.split(":")[1]
        user_id = query.from_user.id
        book_slot(slot_id, user_id)
        await query.edit_message_text("Вы успешно записаны! До встречи ✂️")
        return ConversationHandler.END

    elif data == "nav:next":
        context.user_data['week_offset'] += 1
        return await send_date_keyboard(update, context)
    elif data == "nav:prev":
        context.user_data['week_offset'] -= 1
        return await send_date_keyboard(update, context)
    elif data == "nav:back":
        return await send_date_keyboard(update, context)

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Запись отменена.")
    return ConversationHandler.END

def main():
    app = ApplicationBuilder().token("YOUR_TELEGRAM_TOKEN").build()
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
