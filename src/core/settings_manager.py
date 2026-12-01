import json
import logging
import os
import sounddevice as sd

logger = logging.getLogger(__name__)

SETTINGS_PATH = 'src/config/settings.json'
DEFAULT_ASSISTANT_NAME = 'астра'


class SettingsManager:
    def __init__(self):
        self.input_device = None
        self.assistant_name = None
        self.activation_words = []
        self.load_settings()

    # Set the input device and save the settings
    def set_input_device(self, device_index):
        self.input_device = device_index
        self.save_settings()
        logging.info("Устройство ввода обновлено на %s", device_index)

    # The assistant name is also the activation word, so both are updated together
    def set_assistant_name(self, name):
        name = name.strip()
        if not name:
            return
        self.apply_assistant_name(name)
        self.save_settings()
        logging.info("Имя ассистента изменено на: %s", name)

    def apply_assistant_name(self, name):
        self.assistant_name = name
        self.activation_words = [name.lower()]

    def save_settings(self):
        settings = {
            'input_device': self.input_device,
            'assistant_name': self.assistant_name
        }
        os.makedirs(os.path.dirname(SETTINGS_PATH), exist_ok=True)
        with open(SETTINGS_PATH, 'w', encoding='utf-8') as f:
            json.dump(settings, f, ensure_ascii=False, indent=4)

    def load_settings(self):
        settings = {}
        try:
            with open(SETTINGS_PATH, 'r', encoding='utf-8') as f:
                settings = json.load(f)
        except Exception:
            pass

        self.input_device = settings.get('input_device', sd.default.device[0])
        self.apply_assistant_name(settings.get('assistant_name') or DEFAULT_ASSISTANT_NAME)