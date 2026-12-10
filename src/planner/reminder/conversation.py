import logging

from src.planner.reminder.parsing import parse_reminder
from src.planner.reminder.message import build_create_message, build_list_message

logger = logging.getLogger(__name__)

REMINDER_MAX_ATTEMPTS = 3
REMINDER_PROMPT = "О чём и когда напомнить?"
REMINDER_RETRY_PROMPT = "Не удалось разобрать. Скажите, например: выпить чаю в шесть вечера."
REMINDER_NOT_HEARD_PROMPT = "Не расслышал. Повторите, о чём и когда напомнить?"


class ReminderConversation:
    def __init__(self, tts, speech_recognizer, reminder_service):
        self.tts = tts
        self.speech_recognizer = speech_recognizer
        self.reminder_service = reminder_service

    # Saves a parsed reminder and speaks the confirmation
    def save_parsed_reminder(self, parsed):
        logger.info("Распознано напоминание: текст='%s', время=%s", parsed.text, parsed.when)
        result = self.reminder_service.create_reminder(
            description=parsed.text,
            when=parsed.when,
        )
        self.tts.speak(build_create_message(result))
        return "Напоминание обработано" if result["success"] else "Ошибка создания напоминания"

    # Asks for the reminder details, retrying a few times if they can't be parsed
    def ask_reminder_details(self):
        prompt = REMINDER_PROMPT
        for _ in range(REMINDER_MAX_ATTEMPTS):
            self.tts.speak(prompt)
            answer = self.speech_recognizer.listen_command()
            if not answer:
                prompt = REMINDER_NOT_HEARD_PROMPT
                continue

            full_query = f"напомни мне {answer}"
            logger.info("Объединенный запрос для напоминания: %s", full_query)
            parsed = parse_reminder(full_query)
            if parsed:
                return self.save_parsed_reminder(parsed)
            prompt = REMINDER_RETRY_PROMPT

        self.tts.speak("Не получилось создать напоминание. Отменяю.")
        return "Напоминание отменено"

    # Entry point for the reminder handler in commands.json
    def create_reminder(self):
        return self.ask_reminder_details()

    # Displays all saved reminders
    def show_all_reminders(self):
        result = self.reminder_service.get_all_reminders()
        self.tts.speak(build_list_message(result))
