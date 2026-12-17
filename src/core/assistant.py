import json
import logging
import threading
import time
from pathlib import Path

import pygame

from src.core.settings_manager import SettingsManager
from src.core.commands.dispatcher import CommandDispatcher
from src.services.interactive_media_service import InteractiveMediaService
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

# Path to the commands file
COMMANDS_PATH = Path(__file__).resolve().parents[1] / 'config' / 'commands.json'


class Assistant:
    def __init__(self):
        # Flag that tells the voice loop to stop
        self._stop_event = threading.Event()

        with COMMANDS_PATH.open('r', encoding='utf-8') as f:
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

        # Initialize interactive media service
        self.interactive_media = InteractiveMediaService(
            tts=self.tts,
            speech_recognizer=self.speech_recognizer,
            network_actions=self.network_actions
        )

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
        self._voice_thread = threading.Thread(target=self.main, daemon=True)
        self._voice_thread.start()

        # Release resources even if the interface fails
        try:
            self.interface_manager.start_interface()
        finally:
            self._shutdown()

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
        self.interactive_media.start_file(file_path)

    # Stop the assistant
    def finish(self):
        if self._stop_event.is_set():
            return
        self._stop_event.set()
        self.interface_manager.close_interface()

    # Release resources after the interface has closed
    def _shutdown(self):
        self._stop_event.set()
        self.reminder_scheduler.stop_reminder_polling()
        if self._voice_thread is not threading.current_thread():
            self._voice_thread.join(timeout=2)
        self.sound_player.play_sound('shutdown')
        pygame.time.wait(3000)
        pygame.mixer.quit()
        logger.info("Assistant finished")

    def music_player(self):
        self.interactive_media.music_player()

    def play_film(self):
        self.interactive_media.play_film()

    # Get and announce the latest news
    def read_news(self):
        self.interactive_media.read_news()

    # Get the weather for the specified city
    def get_city_weather(self):
        self.interactive_media.get_city_weather()

    # Process the user's command
    def process_command(self, query):
        return self.command_processor.process_command(query, self)

    # Run the assistant's main loop
    def main(self):
        while not self._stop_event.is_set():
            try:
                self._run_session()
            except Exception:
                logger.exception("Voice loop error")
                # Pause so a persistent error does not spin the loop
                self._stop_event.wait(1)

    # Run one voice session
    def _run_session(self):
        self.speech_recognizer.listen_for_activation(
            self.settings_manager.activation_words,
            lambda: self.tts.speak("Слушаю")
        )
        last_active_time = time.time()
        while not self._stop_event.is_set() and time.time() - last_active_time < self.session_timeout:
            query = self.speech_recognizer.listen_command()
            if query and not self._stop_event.is_set():
                self.process_command(query)
                last_active_time = time.time()

        if not self._stop_event.is_set():
            self.sound_player.play_sound('shutdown')
