import asyncio
import json
import os
from datetime import datetime
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

# ========== НАСТРОЙКИ (ЗАМЕНИ НА СВОИ!) ==========
BOT_TOKEN = "8059983847:AAGjp013kJ2jqaCi7pCuPDbOFbW8-fWnHJc"
ADMIN_ID = 5772485834
# =================================================

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

DATA_FILE = "tasks_data.json"

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"tasks": [], "users": {}, "next_task_id": 1}

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

data = load_data()
save_data(data)

class CreateTask(StatesGroup):
    waiting_for_text = State()

def main_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📝 Создать задание", callback_data="create_task")],
        [InlineKeyboardButton(text="📋 Список заданий", callback_data="list_tasks")],
        [InlineKeyboardButton(text="⭐ Мой баланс", callback_data="my_balance")]
    ])

def back_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="◀ Назад в меню", callback_data="back_to_menu")]
    ])

@dp.message(Command("start"))
async def start(message: types.Message, state: FSMContext):
    await state.clear()
    user_id = str(message.from_user.id)
    name = message.from_user.full_name
    
    if user_id not in data["users"]:
        data["users"][user_id] = {"name": name, "stars": 0}
        save_data(data)
    
    await message.answer(
        f"⭐ Добро пожаловать, {name}!\n\n"
        "Здесь ты можешь:\n"
        "• Создавать задания за 2 звезды\n"
        "• Выполнять задания и получать 1 звезду\n\n"
        "Выбери действие:",
        reply_markup=main_menu()
    )

@dp.callback_query(F.data == "create_task")
async def create_task_start(callback: CallbackQuery, state: FSMContext):
    user_id = str(callback.from_user.id)
    
    if user_id not in data["users"]:
        data["users"][user_id] = {"name": callback.from_user.full_name, "stars": 0}
        save_data(data)
    
    user = data["users"][user_id]
    
    if user["stars"] < 2:
        await callback.message.edit_text(
            f"❌ У тебя недостаточно звёзд!\nНужно: 2 | У тебя: {user['stars']}\n\nВыполняй задания других, чтобы заработать!",
            reply_markup=back_menu()
        )
        await callback.answer()
        return
    
    await callback.message.edit_text(
        "📝 Опиши задание. Отправь текст или фото/файл.\n\nОтправь /cancel для отмены."
    )
    await state.set_state(CreateTask.waiting_for_text)
    await callback.answer()

@dp.message(CreateTask.waiting_for_text)
async def save_task(message: types.Message, state: FSMContext):
    if not message.text and not message.photo and not message.document:
        await message.answer("❌ Отправь текст, фото или файл. Стикеры и голосовые не поддерживаются.")
        return
    
    user_id = str(message.from_user.id)
    
    if user_id not in data["users"]:
        data["users"][user_id] = {"name": message.from_user.full_name, "stars": 0}
    
    data["users"][user_id]["stars"] -= 2
    
    task_id = data["next_task_id"]
    data["next_task_id"] += 1
    
    task = {
        "id": task_id,
        "creator_id": user_id,
        "creator_name": message.from_user.full_name,
        "status": "open",
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "content": message.text if message.text else (message.caption if message.caption else "Вложение"),
        "has_file": bool(message.photo or message.document),
        "file_id": message.photo[-1].file_id if message.photo else (message.document.file_id if message.document else None),
        "file_type": "photo" if message.photo else "document" if message.document else None
    }
    data["tasks"].append(task)
    save_data(data)
    
    await message.answer(
        f"✅ Задание №{task_id} создано!\nСписано 2 ⭐. Баланс: {data['users'][user_id]['stars']} ⭐",
        reply_markup=main_menu()
    )
    await state.clear()

@dp.callback_query(F.data == "list_tasks")
async def list_tasks(callback: CallbackQuery):
    open_tasks = [t for t in data["tasks"] if t["status"] == "open"]
    
    if not open_tasks:
        await callback.message.edit_text(
            "📭 Свободных заданий нет. Создай своё!",
            reply_markup=main_menu()
        )
        await callback.answer()
        return
    
    text = "📋 *Доступные задания:*\n\n"
    for t in open_tasks[:5]:
        text += f"**№{t['id']}** от {t['creator_name']}\n📝 {t['content'][:100]}\n⭐ Награда: 1 звезда\n👉 /take_{t['id']}\n\n"
    
    await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=main_menu())
    await callback.answer()

@dp.message(lambda msg: msg.text and msg.text.startswith("/take_"))
async def take_task_command(message: types.Message):
    try:
        task_id = int(message.text.split("_")[1])
    except:
        await message.answer("❌ Неверно. Используй /take_номер")
        return
    
    task = None
    for t in data["tasks"]:
        if t["id"] == task_id and t["status"] == "open":
            task = t
            break
    
    if not task:
        await message.answer("❌ Задание уже взято или не существует!")
        return
    
    if str(message.from_user.id) == task["creator_id"]:
        await message.answer("❌ Нельзя брать свои задания!")
        return
    
    task["status"] = "taken"
    task["taken_by"] = str(message.from_user.id)
    task["taken_by_name"] = message.from_user.full_name
    save_data(data)
    
    task_text = f"✅ Вы взяли задание №{task_id}\n\n📝 {task['content']}"
    
    if task["has_file"] and task["file_id"]:
        if task["file_type"] == "photo":
            await bot.send_photo(message.chat.id, task["file_id"], caption=task_text)
        else:
            await bot.send_document(message.chat.id, task["file_id"], caption=task_text)
    else:
        await message.answer(task_text)
    
    await message.answer(
        f"Выполни задание и отправь результат:\n/complete_{task_id} [твой ответ]"
    )
    
    await bot.send_message(
        int(task["creator_id"]),
        f"🔔 Задание №{task_id} взял {message.from_user.full_name}\nКогда выполнит — вы получите уведомление."
    )

@dp.message(lambda msg: msg.text and msg.text.startswith("/complete_"))
async def complete_task(message: types.Message):
    try:
        task_id = int(message.text.split("_")[1])
        answer = message.text.replace(f"/complete_{task_id}", "").strip()
        if not answer:
            answer = "Выполнено (без комментариев)"
    except:
        await message.answer("❌ Используй: /complete_номер ответ")
        return
    
    task = None
    for t in data["tasks"]:
        if t["id"] == task_id and t["status"] == "taken" and t["taken_by"] == str(message.from_user.id):
            task = t
            break
    
    if not task:
        await message.answer("❌ У тебя нет активного задания с таким номером!")
        return
    
    task["status"] = "completed"
    task["completion_answer"] = answer
    save_data(data)
    
    await message.answer(f"✅ Ответ по заданию №{task_id} отправлен создателю!\nОжидай подтверждения.")
    
    await bot.send_message(
        int(task["creator_id"]),
        f"📢 *Задание №{task_id} выполнено!*\n\n"
        f"Исполнитель: {message.from_user.full_name}\n"
        f"Ответ: {answer}\n\n"
        f"Подтвердить: /approve_{task_id}\n"
        f"Отклонить: /reject_{task_id}",
        parse_mode="Markdown"
    )

@dp.message(lambda msg: msg.text and msg.text.startswith("/approve_"))
async def approve_task(message: types.Message):
    try:
        task_id = int(message.text.split("_")[1])
    except:
        await message.answer("❌ /approve_номер")
        return
    
    task = None
    for t in data["tasks"]:
        if t["id"] == task_id and t["status"] == "completed" and t["creator_id"] == str(message.from_user.id):
            task = t
            break
    
    if not task:
        await message.answer("❌ Нет задания на подтверждение!")
        return
    
    executor_id = task["taken_by"]
    
    if executor_id not in data["users"]:
        data["users"][executor_id] = {"name": task["taken_by_name"], "stars": 0}
    
    data["users"][executor_id]["stars"] += 1
    task["status"] = "approved"
    save_data(data)
    
    await message.answer(f"✅ Задание №{task_id} подтверждено! Исполнитель получил +1 ⭐")
    
    await bot.send_message(
        int(executor_id),
        f"🎉 Поздравляем! Твоё выполнение задания №{task_id} подтверждено!\nТы получил +1 ⭐"
    )

@dp.message(lambda msg: msg.text and msg.text.startswith("/reject_"))
async def reject_task(message: types.Message):
    try:
        task_id = int(message.text.split("_")[1])
    except:
        await message.answer("❌ /reject_номер")
        return
    
    task = None
    for t in data["tasks"]:
        if t["id"] == task_id and t["status"] == "completed" and t["creator_id"] == str(message.from_user.id):
            task = t
            break
    
    if not task:
        await message.answer("❌ Нет задания на отклонение!")
        return
    
    task["status"] = "rejected"
    save_data(data)
    
    await message.answer(f"❌ Задание №{task_id} отклонено. Исполнитель не получит звёзд.")
    
    await bot.send_message(
        int(task["taken_by"]),
        f"❌ К сожалению, твоё выполнение задания №{task_id} не подошло создателю. Звёзды не начислены."
    )

@dp.callback_query(F.data == "my_balance")
async def my_balance(callback: CallbackQuery):
    user_id = str(callback.from_user.id)
    
    if user_id not in data["users"]:
        data["users"][user_id] = {"name": callback.from_user.full_name, "stars": 0}
        save_data(data)
    
    user = data["users"][user_id]
    open_count = len([t for t in data["tasks"] if t["status"] == "open"])
    
    await callback.message.edit_text(
        f"⭐ *Твой баланс:* {user['stars']} звёзд\n\n"
        f"Доступно заданий: {open_count}\n\n",
        parse_mode="Markdown",
        reply_markup=main_menu()
    )
    await callback.answer()

@dp.callback_query(F.data == "back_to_menu")
async def back_to_menu(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("⭐ Главное меню:", reply_markup=main_menu())
    await callback.answer()

@dp.message(Command("cancel"))
async def cancel(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer("❌ Действие отменено", reply_markup=main_menu())

async def main():
    print("🤖 Бот запущен!")
    try:
        await dp.start_polling(bot)
    except Exception as e:
        print(f"Ошибка: {e}")

if __name__ == "__main__":
    asyncio.run(main())