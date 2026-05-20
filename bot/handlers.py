from aiogram import Router, F, Bot
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from bot import api_service
import logging

logger = logging.getLogger(__name__)

router = Router()


class TaskStates(StatesGroup):
    waiting_for_regex = State()


user_tasks = {}
user_attempts = {}


def get_main_keyboard():
    buttons = [
        [KeyboardButton(text="/task"), KeyboardButton(text="/help")],
        [KeyboardButton(text="📊 Моя статистика"), KeyboardButton(text="💡 Подсказка")]
    ]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)


@router.message(Command("start"))
async def cmd_start(message: Message):
    user_name = message.from_user.first_name
    welcome_text = (
        f"🎉 Привет, {user_name}!\n\n"
        f"Я бот для тренировки регулярных выражений!\n\n"
        f"📚 Что я умею:\n"
        f"• Даю разные типы заданий (цифры, email, даты и т.д.)\n"
        f"• Проверяю твои регулярные выражения\n"
        f"• Показываю найденные совпадения\n"
        f"• Даю подсказки\n\n"
        f"🚀 Отправь /task для первого задания!"
    )
    await message.answer(welcome_text, reply_markup=get_main_keyboard())


@router.message(Command("help"))
async def cmd_help(message: Message):
    help_text = (
        "📖 Как пользоваться ботом:\n\n"
        "1️⃣ Отправь /task - получить задание\n"
        "2️⃣ Напиши регулярное выражение\n"
        "3️⃣ Бот покажет найденные совпадения\n\n"
        "Примеры заданий:\n"
        "• Найти все цифры: \\d+\n"
        "• Найти email: \\w+@\\w+\\.\\w+\n"
        "• Найти даты: \\d{2}\\.\\d{2}\\.\\d{4}\n\n"
        "Команды:\n"
        "/start - Начать\n"
        "/help - Помощь\n"
        "/task - Новое задание\n"
        "/stats - Статистика\n"
        "/cancel - Отменить задание"
    )
    await message.answer(help_text)


@router.message(Command("task"))
async def cmd_task(message: Message, state: FSMContext):
    await message.answer("🔄 Получаю задание...")

    task_description, sample_text, hint = await api_service.get_new_task()

    if not task_description:
        await message.answer("😕 Не удалось получить задание. Попробуй позже.")
        return

    user_id = message.from_user.id
    user_tasks[user_id] = sample_text
    user_tasks[f"hint_{user_id}"] = hint

    if user_id not in user_attempts:
        user_attempts[user_id] = {"total": 0, "success": 0}

    task_message = (
        f"📝 {task_description}\n\n"
        f"📄 Текст:\n{sample_text}\n\n"
        f"💡 Подсказка: {hint}\n\n"
        f"✏️ Отправь регулярное выражение:"
    )
    await message.answer(task_message)
    await state.set_state(TaskStates.waiting_for_regex)


@router.message(Command("stats"))
async def cmd_stats(message: Message):
    user_id = message.from_user.id

    if user_id in user_attempts:
        stats = user_attempts[user_id]
        success_rate = (stats["success"] / stats["total"] * 100) if stats["total"] > 0 else 0
        stats_text = (
            f"📊 Твоя статистика:\n\n"
            f"• Попыток: {stats['total']}\n"
            f"• Успехов: {stats['success']}\n"
            f"• Точность: {success_rate:.1f}%"
        )
    else:
        stats_text = "📊 Статистика пуста. Отправь /task для начала!"

    await message.answer(stats_text)


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext):
    user_id = message.from_user.id
    if user_id in user_tasks:
        del user_tasks[user_id]
    await state.clear()
    await message.answer("✅ Задание отменено. Отправь /task для нового.")


@router.message(F.text == "💡 Подсказка")
async def handle_hint(message: Message):
    user_id = message.from_user.id
    hint = user_tasks.get(f"hint_{user_id}", "Пока нет активного задания. Отправь /task!")
    await message.answer(f"💡 Подсказка: {hint}")


@router.message(TaskStates.waiting_for_regex)
async def handle_regex_solution(message: Message, state: FSMContext, bot: Bot):
    user_regex = message.text.strip()
    user_id = message.from_user.id

    if not user_regex:
        await message.answer("❌ Отправь непустое выражение")
        return

    if user_regex.startswith("/"):
        await message.answer("ℹ️ Отправь /cancel для отмены задания")
        return

    await bot.send_chat_action(chat_id=message.chat.id, action="typing")

    test_string = user_tasks.get(user_id, "")

    if not test_string:
        await message.answer("❌ Нет активного задания. Отправь /task")
        await state.clear()
        return

    if user_id not in user_attempts:
        user_attempts[user_id] = {"total": 0, "success": 0}
    user_attempts[user_id]["total"] += 1

    is_correct, feedback, matches = await api_service.check_regex(user_regex, test_string)

    await message.answer(feedback)

    if is_correct and matches:
        user_attempts[user_id]["success"] += 1
        await message.answer("🎉 Отлично! Отправь /task для нового задания!")
        if user_id in user_tasks:
            del user_tasks[user_id]
        await state.clear()


@router.message(F.text == "📊 Моя статистика")
async def handle_stats_button(message: Message):
    await cmd_stats(message)


@router.message()
async def handle_unknown(message: Message, state: FSMContext):
    current_state = await state.get_state()
    if current_state == TaskStates.waiting_for_regex:
        await message.answer("⚠️ Отправь регулярное выражение или /cancel")
    else:
        await message.answer("❓ Неизвестная команда. Отправь /help")