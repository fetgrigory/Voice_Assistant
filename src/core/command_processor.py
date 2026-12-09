import logging
import re
from rapidfuzz import fuzz
from src.planner.reminder.parsing import parse_reminder
from src.planner.reminder.message import build_create_message, build_list_message

logger = logging.getLogger(__name__)

REMINDER_INTENT_RE = re.compile(r"напомн|напомин")
REMINDER_MAX_ATTEMPTS = 3
REMINDER_PROMPT = "О чём и когда напомнить?"
REMINDER_RETRY_PROMPT = "Не удалось разобрать. Скажите, например: выпить чаю в шесть вечера."
REMINDER_NOT_HEARD_PROMPT = "Не расслышал. Повторите, о чём и когда напомнить?"


class CommandProcessor:
    def __init__(self, tts, speech_recognizer, reminder_service, network_actions, system_control, chat_gpt, commands):
        self.tts = tts
        self.speech_recognizer = speech_recognizer
        self.reminder_service = reminder_service
        self.network_actions = network_actions
        self.system_control = system_control
        self.chat_gpt = chat_gpt
        self.commands = commands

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

    # Search the web
    def search_online(self):
        self.network_actions.web_search_service.search_online(self.tts, self.speech_recognizer)

    # Process the user's command
    def process_command(self, query, assistant_instance):
        # Full reminder in one phrase
        parsed_reminder = parse_reminder(query)
        if parsed_reminder:
            return self.save_parsed_reminder(parsed_reminder)

        # Reminder intent without details
        if REMINDER_INTENT_RE.search(query.lower()):
            return self.ask_reminder_details()

        # Match the query against commands.json triggers
        best_match, best_score = None, 0
        for cmd in self.commands:
            for trigger in cmd['triggers']:
                score = fuzz.ratio(query, trigger)
                if score > best_score:
                    best_match, best_score = cmd, score

        if best_match and best_score > 75:
            try:
                handler_map = {
                    "self": assistant_instance,
                    "system_control": self.system_control,
                    "network_actions": self.network_actions,
                    "command_processor": self
                }
                handler = handler_map.get(best_match.get('handler', 'self'))
                method = getattr(handler, best_match['make'], None)
                if method:
                    if best_match['say']:
                        self.tts.speak(best_match['say'])
                    if best_match['parameters']:
                        if best_match['make'] == "hotkey":
                            method(best_match)
                        else:
                            method(*best_match['parameters'])
                    else:
                        method()
                    return "Команда выполнена"
            except Exception as e:
                self.tts.speak("Произошла ошибка при выполнении команды.")
                logger.error("Command execution error: %s", e)
                return f"Ошибка выполнения команды: {e}"
            return

        # Fall back to the LLM
        response = self.chat_gpt.ask(query)
        self.tts.speak(response)
        return response
