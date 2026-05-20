import aiohttp
import asyncio
import logging
import random
import re
from bot import config

logger = logging.getLogger(__name__)

TASKS_DATABASE = [
    {
        "description": "Найди ВСЕ цифры в тексте",
        "sample_text": "У меня есть 3 яблока, 5 груш и 12 апельсинов. Всего 20 фруктов.",
        "hint": "Используй \\d+ для поиска последовательностей цифр",
        "regex_type": "digits"
    },
    {
        "description": "Найди ВСЕ слова, которые начинаются с заглавной буквы",
        "sample_text": "Иван и Мария пошли в Московский парк. Анна тоже пришла.",
        "hint": "Используй [А-ЯA-Z][а-яa-z]+ для поиска слов с заглавной буквы",
        "regex_type": "capitalized"
    },
    {
        "description": "Найди ВСЕ email-адреса в тексте",
        "sample_text": "Мои контакты: john@example.com, mary@gmail.com и support@company.org",
        "hint": "Используй [\\w\\.-]+@[\\w\\.-]+\\.\\w+ для поиска email",
        "regex_type": "email"
    },
    {
        "description": "Найди ВСЕ телефонные номера (формат: +7 XXX XXX-XX-XX)",
        "sample_text": "Позвони мне: +7 123 456-78-90 или +7 987 654-32-10",
        "hint": "Используй \\+7\\s\\d{3}\\s\\d{3}-\\d{2}-\\d{2} для поиска номеров",
        "regex_type": "phone"
    },
    {
        "description": "Найди ВСЕ слова из 5 букв",
        "sample_text": "Мама мыла раму котик спал сладко солнце светит ярко",
        "hint": "Используй \\b\\w{5}\\b для поиска слов из 5 букв",
        "regex_type": "words_5"
    },
    {
        "description": "Найди ВСЕ даты в формате ДД.ММ.ГГГГ",
        "sample_text": "Важные даты: 15.03.2024, 01.01.2025 и 31.12.2023",
        "hint": "Используй \\d{2}\\.\\d{2}\\.\\d{4} для поиска дат",
        "regex_type": "dates"
    },
    {
        "description": "Найди ВСЕ шестизначные числа",
        "sample_text": "Коды: 123456, 789012, 345678. И еще 999999",
        "hint": "Используй \\b\\d{6}\\b для поиска шестизначных чисел",
        "regex_type": "six_digits"
    },
    {
        "description": "Найди ВСЕ слова, которые начинаются на букву 'п' (русская)",
        "sample_text": "Петя пошел погулять в парк. Потом пришел Петр.",
        "hint": "Используй \\b[пП][а-яА-Я]*\\b для поиска слов на букву 'п'",
        "regex_type": "starts_with_p"
    },
    {
        "description": "Найди ВСЕ слова, которые заканчиваются на 'ing' (английские)",
        "sample_text": "Running, jumping, coding и swimming - мои любимые занятия",
        "hint": "Используй \\b\\w+ing\\b для поиска слов с окончанием 'ing'",
        "regex_type": "ending_ing"
    },
    {
        "description": "Найди ВСЕ URL-адреса в тексте",
        "sample_text": "Посетите https://example.com или http://test.ru/page",
        "hint": "Используй https?://[\\w\\.-]+/?\\S* для поиска ссылок",
        "regex_type": "urls"
    },
    {
        "description": "Найди ВСЕ время в формате ЧЧ:ММ",
        "sample_text": "Встреча в 14:30, обед в 12:00, звонок в 18:45",
        "hint": "Используй \\b\\d{2}:\\d{2}\\b для поиска времени",
        "regex_type": "time"
    },
    {
        "description": "Найди ВСЕ хэштеги в тексте",
        "sample_text": "#Python #программирование #regex #telegram #бот",
        "hint": "Используй #\\w+ для поиска хэштегов",
        "regex_type": "hashtags"
    }
]


async def get_new_task():

    try:
        task = random.choice(TASKS_DATABASE)

        task_description = task["description"]
        sample_text = task["sample_text"]
        task_type = task["regex_type"]
        hint = task["hint"]

        logger.info(f"Выбрано задание типа: {task_type}")

        return task_description, sample_text, hint

    except Exception as e:
        logger.error(f"Ошибка при получении задания: {e}")
        return (
            "Найди ВСЕ цифры в тексте",
            "В тексте есть числа: 42, 7 и 100500",
            "Используй \\d+ для поиска цифр"
        )


async def check_regex(user_regex: str, test_string: str):

    try:

        regex = re.compile(user_regex)

        matches = regex.findall(test_string)

        if matches:
            formatted_matches = []
            for m in matches:
                if isinstance(m, tuple):
                    m = next((item for item in m if item), m[0]) if m else m
                formatted_matches.append(str(m))

            if len(formatted_matches) <= 5:
                matches_text = ", ".join(formatted_matches)
            else:
                first_five = ", ".join(formatted_matches[:5])
                matches_text = f"{first_five} ... и ещё {len(formatted_matches) - 5}"

            longest = max(formatted_matches, key=len)
            shortest = min(formatted_matches, key=len)

            if len(formatted_matches) == 1:
                result_message = (
                    f"✅ Найдено совпадение: {matches_text}\n\n"
                    f"📊 Статистика:\n"
                    f"• Длина совпадения: {len(formatted_matches[0])} символов\n\n"
                    f"Твоё регулярное выражение {user_regex} работает правильно!"
                )
            else:
                result_message = (
                    f"✅ Найдено совпадений: {len(formatted_matches)}\n"
                    f"📝 Примеры: {matches_text}\n\n"
                    f"📊 Статистика:\n"
                    f"• Самое длинное: {longest} ({len(longest)} симв.)\n"
                    f"• Самое короткое: {shortest} ({len(shortest)} симв.)\n\n"
                    f"Твоё регулярное выражение {user_regex} работает правильно!"
                )
            return True, result_message, formatted_matches
        else:
            result_message = (
                f"❌ Совпадений не найдено\n\n"
                f"Твоё выражение: {user_regex}\n\n"
                f"📄 Текст для проверки:\n{test_string[:300]}{'...' if len(test_string) > 300 else ''}\n\n"
                f"🔍 Возможные причины:\n"
                f"• Выражение не соответствует тексту\n"
                f"• Нужно экранировать специальные символы\n\n"
                f"💡 Попробуй использовать другие метасимволы."
            )
            return False, result_message, []

    except re.error as e:
        error_msg = str(e)
        result_message = (
            f"❌ Ошибка в регулярном выражении!\n\n"
            f"{error_msg}\n\n"
            f"💡 Примеры правильных выражений:\n"
            f"• \\d+ - найти все цифры\n"
            f"• [A-Z]\\w+ - найти слова с заглавной буквы\n"
            f"• \\w+@\\w+\\.\\w+ - найти email"
        )
        return False, result_message, []