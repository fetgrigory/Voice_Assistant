import logging

logger = logging.getLogger(__name__)

HOTKEY_METHOD = "hotkey"


class CommandExecutor:
    def __init__(self, tts, system_control, network_actions, command_processor=None, reminder_conversation=None):
        self.tts = tts
        self.system_control = system_control
        self.network_actions = network_actions
        self.command_processor = command_processor
        self.reminder_conversation = reminder_conversation

    # Runs the command, returns False if its handler has no such method
    def execute_command(self, command, assistant_instance):
        handler_map = {
            "self": assistant_instance,
            "system_control": self.system_control,
            "network_actions": self.network_actions,
            "command_processor": self.command_processor,
            "reminder_conversation": self.reminder_conversation,
        }

        handler_name = command.get('handler', 'self')
        handler = handler_map.get(handler_name)

        if handler is None:
            logger.warning("Неизвестный обработчик команды: %s", handler_name)
            return False

        method = getattr(handler, command['make'], None)
        if not method:
            return False

        if command['say']:
            self.tts.speak(command['say'])
        if command['parameters']:
            if command['make'] == HOTKEY_METHOD:
                method(command)
            else:
                method(*command['parameters'])
        else:
            method()
        return True
