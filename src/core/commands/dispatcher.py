import logging

from src.core.commands.executor import CommandExecutor
from src.core.commands.matcher import COMMAND_MATCH_THRESHOLD, CommandMatcher
from src.planner.reminder.conversation import ReminderConversation

logger = logging.getLogger(__name__)


class CommandDispatcher:
    def __init__(self, tts, speech_recognizer, reminder_service, network_actions, system_control, chat_gpt, commands):
        self.tts = tts
        self.speech_recognizer = speech_recognizer
        self.reminder_service = reminder_service
        self.network_actions = network_actions
        self.system_control = system_control
        self.chat_gpt = chat_gpt
        self.commands = commands
        self.command_registry = CommandMatcher(commands)
        self.reminder_conversation = ReminderConversation(tts, speech_recognizer, reminder_service)
        self.command_executor = CommandExecutor(
            tts, system_control, network_actions,
            command_processor=self,
            reminder_conversation=self.reminder_conversation,
        )

    # Search the web
    def search_online(self):
        self.network_actions.web_search_service.search_online(self.tts, self.speech_recognizer)

    # Process the user's command
    def process_command(self, query, assistant_instance):
        parsed_reminder = self.command_registry.parse_full_reminder(query)
        if parsed_reminder:
            return self.reminder_conversation.save_parsed_reminder(parsed_reminder)

        # Reminder intent without details
        if self.command_registry.is_reminder_intent(query):
            return self.reminder_conversation.ask_reminder_details()

        # Match the query against commands.json triggers
        best_match, best_score = self.command_registry.find_best_command(query)

        if best_match and best_score > COMMAND_MATCH_THRESHOLD:
            try:
                if self.command_executor.execute_command(best_match, assistant_instance):
                    return "Команда выполнена"
            except Exception as e:
                self.tts.speak("Произошла ошибка при выполнении команды.")
                logger.exception("Command execution error: %s", e)
                return f"Ошибка выполнения команды: {e}"

            logger.warning(
                "Метод '%s' не найден у обработчика '%s'",
                best_match['make'],
                best_match.get('handler', 'self'),
            )
            return None

        # Fall back to the LLM
        response = self.chat_gpt.ask(query)
        self.tts.speak(response)
        return response
