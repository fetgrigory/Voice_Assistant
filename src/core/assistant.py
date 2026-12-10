import json
import logging
import os
import threading
import time
from pathlib import Path

import pygame

from src.core.settings_manager import SettingsManager
from src.core.commands.dispatcher import CommandDispatcher
from src.integrations.llm_client import LLMClient
from src.gui.main_window import VoiceAssistantApp
from src.db.database import init_db
from src.network import NetworkActions
from src.planner.reminder.manager import ReminderManager
from src.planner.scheduler import ReminderScheduler
from src.audio.sound_module import SoundPlayer
from src.speech.speech_module import SpeechRecognizer
from src.system.system_control import SystemControl
from src.speech.tts_module import TTS

logger = logging.getLogger(__name__)


class Assistant:
    def __init__(self):
        with open('src/config/commands.json', 'r', encoding='utf-8') as f:
            self.commands = json.load(f)['commands']

        # Initialize settings
        self.settings_manager = SettingsManager()

        # Initialize database
        init_db()

        self.tts = TTS()
        self.speech_recognizer = SpeechRecognizer(input_device=self.settings_manager.input_device)
        self.sound_player = SoundPlayer()
        self.network_actions = NetworkActions()
        self.system_control = SystemControl(self.tts.speak, self.speech_recognizer.listen_command)
        self.chat_gpt = LLMClient()
        self.reminder_service = ReminderManager()
        self.reminder_scheduler = ReminderScheduler()
        self.reminder_scheduler.start_reminder_polling(self.tts.speak)

        # Initialize command dispatcher
        self.command_processor = CommandDispatcher(
            tts=self.tts,
            speech_recognizer=self.speech_recognizer,
            reminder_service=self.reminder_service,
            network_actions=self.network_actions,
            system_control=self.system_control,
            chat_gpt=self.chat_gpt,
            commands=self.commands
        )

        self.sound_player.play_sound('start')
        self.session_timeout = 15

        self.interface_manager = VoiceAssistantApp(self)
        threading.Thread(target=self.main, daemon=True).start()
        self.interface_manager.start_interface()

    # Set the input device and save the settings
    def set_input_device(self, device_index):
        self.settings_manager.set_input_device(device_index)
        self.speech_recognizer.input_device = device_index

    # The assistant name is also the activation word, so both are updated together
    def set_assistant_name(self, name):
        self.settings_manager.set_assistant_name(name)

    # Toggle microphone
    def toggle_microphone(self, state: bool):
        self.system_control.toggle_system_microphone()
        self.speech_recognizer.set_muted(state)

    # Open the specified file
    def start_file(self, file_path):
        project_root = Path(__file__).resolve().parents[2]

        path = Path(file_path)
        if not path.is_absolute():
            path = project_root / path

        if path.is_file():
            try:
                logger.info("Попытка открыть файл: %s", path)
                os.startfile(str(path))
                logger.info("Файл успешно открыт: %s", path)
            except Exception as e:
                error_msg = f"Ошибка при открытии файла: {e}"
                logger.error(error_msg, exc_info=True)
                self.tts.speak(error_msg)
        else:
            error_msg = f"Файл не найден: {path}"
            logger.warning(error_msg)
            self.tts.speak(error_msg)

    # Stop the assistant
    def finish(self):
        if hasattr(self, 'reminder_scheduler') and self.reminder_scheduler:
            self.reminder_scheduler.stop_reminder_polling()
        self.sound_player.play_sound('shutdown')
        pygame.time.wait(3000)
        logger.info("Assistant finished")
        exit()

    def music_player(self):
        self.tts.speak("Что будем слушать?")
        query = self.speech_recognizer.listen_command()
        if query:
            result = self.network_actions.music_player.play_music_request(query)
            self.tts.speak(result)
        else:
            self.tts.speak("Не удалось распознать запрос.")

    def play_film(self):
        self.tts.speak("Что будем смотреть?")
        query = self.speech_recognizer.listen_command()
        if query:
            result = self.network_actions.film_player.play_film_request(query)
            self.tts.speak(result)
        else:
            self.tts.speak("Не удалось распознать запрос.")

    # Get and announce the latest news
    def read_news(self):
        try:
            news_items = self.network_actions.get_latest_news()
            if not news_items:
                self.tts.speak("Не удалось получить новости. Попробуйте позже.")
                return

            self.tts.speak("Вот последние новости:")
            for idx, item in enumerate(news_items, 1):
                self.tts.speak(f"Новость {idx}. {item['title']}")
                time.sleep(0.3)
                if item.get('summary'):
                    self.tts.speak(item['summary'])
                time.sleep(0.5)
        except Exception as e:
            logger.error("Error in news handling: %s", e)

    # Get the weather for the specified city
    def get_city_weather(self):
        self.tts.speak("Укажите город:")
        city = self.speech_recognizer.listen_command()
        if city:
            result = self.network_actions.get_weather(city)
            self.tts.speak(result)
        else:
            self.tts.speak("Не удалось распознать город.")

    # Process the user's command
    def process_command(self, query):
        return self.command_processor.process_command(query, self)

    # Run the assistant's main loop
    def main(self):
        while True:
            self.speech_recognizer.listen_for_activation(
                self.settings_manager.activation_words,
                lambda: self.tts.speak("Слушаю")
            )
            last_active_time = time.time()
            while time.time() - last_active_time < self.session_timeout:
                query = self.speech_recognizer.listen_command()
                if query:
                    self.process_command(query)
                    last_active_time = time.time()
            self.sound_player.play_sound('shutdown')
