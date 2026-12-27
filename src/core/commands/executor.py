import logging

logger = logging.getLogger(__name__)

HOTKEY_METHOD = "hotkey"


class CommandExecutor:
    def __init__(
        self,
        tts,
        system_control,
        network_actions,
        command_processor=None,
        reminder_conversation=None,
    ):
        self.tts = tts
        self.system_control = system_control
        self.network_actions = network_actions
        self.command_processor = command_processor
        self.reminder_conversation = reminder_conversation

    # Runs the command, returns False if its handler has no such method
    def execute_command(self, command, assistant_instance):
        if not isinstance(command, dict):
            logger.warning("Invalid command configuration.")
            return False

        # Restrict dispatch to explicitly registered application components
        handler_map = {
            "self": assistant_instance,
            "system_control": self.system_control,
            "network_actions": self.network_actions,
            "command_processor": self.command_processor,
            "reminder_conversation": self.reminder_conversation,
        }

        handler_name = command.get("handler", "self")
        method_name = command.get("make")

        if (
            not isinstance(handler_name, str)
            or not handler_name.strip()
            or not isinstance(method_name, str)
            or not method_name.strip()
        ):
            logger.warning("Invalid command handler or method name.")
            return False

        handler_name = handler_name.strip()
        method_name = method_name.strip()

        if method_name.startswith("_"):
            logger.warning(
                "Private methods cannot be used as command handlers: %s",
                method_name,
            )
            return False

        handler = handler_map.get(handler_name)

        if handler is None:
            logger.warning(
                "Unknown or unavailable command handler: %s",
                handler_name,
            )
            return False

        method = getattr(handler, method_name, None)

        # Check callability because existing attributes are not always executable
        if not callable(method):
            logger.warning(
                "Method '%s' not found or not callable on handler '%s'.",
                method_name,
                handler_name,
            )
            return False

        parameters = command.get("parameters", [])
        say_text = command.get("say", "")

        if not isinstance(parameters, list):
            logger.warning(
                "Invalid parameters for command '%s'.",
                method_name,
            )
            return False

        if not isinstance(say_text, str):
            logger.warning(
                "Invalid speech text for command '%s'.",
                method_name,
            )
            return False

        # Let the dispatcher handle execution exceptions and log their tracebacks
        if say_text.strip():
            self.tts.speak(say_text)

        if method_name == HOTKEY_METHOD:
            # Pass the full configuration because hotkey reads its parameters directly
            method(command)
        else:
            method(*parameters)

        return True
