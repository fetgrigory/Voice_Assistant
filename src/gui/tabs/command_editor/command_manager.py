import inspect
import json
import logging
import os
from pathlib import Path


# Works with commands.json without any GUI code, so errors are returned or raised
class CommandManager:
    COMMANDS_FILE = Path(__file__).resolve().parents[3] / "config" / "commands.json"
    HANDLER_ATTRS = {
        "self": None,
        "system_control": "system_control",
        "network_actions": "network_actions",
    }
    VALID_HANDLERS = list(HANDLER_ATTRS)

    def __init__(self, assistant):
        self.assistant = assistant

    def load(self):
        try:
            return self._read()["commands"]
        except Exception as e:
            logging.error("Ошибка загрузки команд: %s", e)
            return []

    def get(self, name):
        return next((cmd for cmd in self._read()["commands"] if cmd.get("command") == name), None)

    def add(self, command):
        data = self._read()
        data["commands"].append(command)
        self._save(data)
        logging.info("Команда '%s' успешно добавлена", command["command"])

    def update(self, old_name, updated):
        data = self._read()
        target = next((cmd for cmd in data["commands"] if cmd.get("command") == old_name), None)
        if target is None:
            raise ValueError(f"Команда '{old_name}' не найдена")

        # update() instead of replacing keeps extra keys the form doesn't know about
        target.update(updated)
        self._save(data)
        logging.info("Команда '%s' успешно обновлена", updated["command"])

    def delete(self, name):
        data = self._read()
        data["commands"] = [cmd for cmd in data["commands"] if cmd.get("command") != name]
        self._save(data)
        logging.info("Команда '%s' удалена", name)

    # Returns an error message, or None if the command is valid
    def validate(self, command, exclude_command=None):
        name = command["command"]
        if not name or not command["triggers"] or not command["make"]:
            return "Заполните обязательные поля: название, триггеры, действие"

        # exclude_command lets an edited command keep its own name
        if name != exclude_command and any(cmd.get("command") == name for cmd in self._read()["commands"]):
            return f"Команда с именем '{name}' уже существует"

        handler = command["handler"]
        if handler not in self.VALID_HANDLERS:
            return f"Некорректный обработчик. Допустимые: {', '.join(self.VALID_HANDLERS)}"

        method_name = command["make"]
        target = self._resolve_handler(handler)
        if target is None or not hasattr(target, method_name):
            return f"Метод '{method_name}' не существует в обработчике '{handler}'"

        # Parameters with defaults may be omitted, so only the rest must match the count
        signature = inspect.signature(getattr(target, method_name))
        required = [
            p for p in signature.parameters.values()
            if p.default is inspect.Parameter.empty
            and p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
        ]
        given = len(command["parameters"])
        if given != len(required):
            return f"Метод '{method_name}' ожидает {len(required)} обязательных параметров, передано {given}"

        return None

    def _resolve_handler(self, handler):
        attr = self.HANDLER_ATTRS[handler]
        return self.assistant if attr is None else getattr(self.assistant, attr, None)

    # A missing file counts as empty, so the first added command creates it
    def _read(self):
        data = {}
        if self.COMMANDS_FILE.exists():
            with open(self.COMMANDS_FILE, "r", encoding="utf-8") as file:
                data = json.load(file)
        data.setdefault("activation", [])
        data.setdefault("commands", [])
        return data

    def _save(self, data):
        self.COMMANDS_FILE.parent.mkdir(parents=True, exist_ok=True)

        # Temp file + replace, so a crash mid-write can't corrupt commands.json
        temp_file = self.COMMANDS_FILE.with_name(self.COMMANDS_FILE.name + ".tmp")
        with open(temp_file, "w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=4)
        os.replace(temp_file, self.COMMANDS_FILE)

        # Syncs the running assistant so changes apply without a restart
        self.assistant.commands = data["commands"]
        self.assistant.activation_words = data["activation"]
