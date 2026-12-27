import logging

from src.core.commands.executor import CommandExecutor
from src.core.commands.matcher import CommandMatcher
from src.planner.reminder.conversation import ReminderConversation

logger = logging.getLogger(__name__)


class CommandDispatcher:
    def __init__(
        self,
        tts,
        speech_recognizer,
        reminder_service,
        network_actions,
        system_control,
        chat_gpt,
        commands,
    ):
        self.tts = tts
        self.speech_recognizer = speech_recognizer
        self.reminder_service = reminder_service
        self.network_actions = network_actions
        self.system_control = system_control
        self.chat_gpt = chat_gpt
        self.commands = commands

        self.command_registry = CommandMatcher(commands)

        self.reminder_conversation = ReminderConversation(
            tts,
            speech_recognizer,
            reminder_service,
        )

        # Preserve this reference because commands.json dispatches search_online through this instance
        self.command_executor = CommandExecutor(
            tts=tts,
            system_control=system_control,
            network_actions=network_actions,
            command_processor=self,
            reminder_conversation=self.reminder_conversation,
        )

    def search_online(self):
        self.network_actions.web_search_service.search_online(
            self.tts,
            self.speech_recognizer,
        )

    def process_command(self, query, assistant_instance):
        if not isinstance(query, str) or not query.strip():
            logger.warning("Received an empty or invalid command.")
            return None

        query = query.strip()

        try:
            parsed_reminder = self.command_registry.parse_full_reminder(query)
        except Exception:
            logger.exception("Reminder parsing failed.")
            parsed_reminder = None

        if parsed_reminder:
            try:
                return self.reminder_conversation.save_parsed_reminder(
                    parsed_reminder
                )
            except Exception:
                logger.exception("Failed to save parsed reminder.")
                self.tts.speak("Не удалось сохранить напоминание.")
                return None

        # Ask for missing details instead of sending incomplete reminders to the LLM
        if self.command_registry.is_reminder_intent(query):
            try:
                return self.reminder_conversation.ask_reminder_details()
            except Exception:
                logger.exception("Reminder conversation failed.")
                self.tts.speak("Не удалось создать напоминание.")
                return None

        # The matcher already checks the score threshold and ambiguity margin
        best_match, _ = self.command_registry.find_best_command(query)

        if best_match is not None:
            try:
                executed = self.command_executor.execute_command(
                    best_match,
                    assistant_instance,
                )

                if executed:
                    return "Команда выполнена"

                logger.warning(
                    "Command '%s' could not be executed by handler '%s'.",
                    best_match.get("make"),
                    best_match.get("handler", "self"),
                )
                return None

            except Exception:
                # Keep internal errors in logs to avoid exposing implementation details
                logger.exception(
                    "Command execution failed: %s",
                    best_match.get("make"),
                )
                self.tts.speak(
                    "Произошла ошибка при выполнении команды."
                )
                return "Ошибка выполнения команды"

        try:
            response = self.chat_gpt.ask(query)

            if not isinstance(response, str) or not response.strip():
                logger.warning(
                    "ChatGPT returned an empty or invalid response."
                )
                return None

            response = response.strip()

            self.tts.speak(response)
            return response

        except Exception:
            logger.exception("ChatGPT request failed.")
            self.tts.speak("Не удалось получить ответ.")
            return None
