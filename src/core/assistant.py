import json
import logging
import threading
import time
from pathlib import Path

import pygame

from src.audio.sound_module import SoundPlayer
from src.core.commands.dispatcher import CommandDispatcher
from src.core.settings_manager import SettingsManager
from src.db.database import init_db
from src.gui.main_window import VoiceAssistantApp
from src.integrations.llm_client import LLMClient
from src.network import NetworkActions
from src.planner.reminder.manager import ReminderManager
from src.planner.scheduler import ReminderScheduler
from src.services.interactive_media_service import InteractiveMediaService
from src.speech.speech_module import SpeechRecognizer
from src.speech.tts_module import TTS
from src.system.system_control import SystemControl


logger = logging.getLogger(__name__)

COMMANDS_PATH = (
    Path(__file__).resolve().parents[1]
    / "config"
    / "commands.json"
)


# UI and voice share the same services
class Assistant:
    def __init__(self):
        self._stop_event = threading.Event()
        self._wake_event = threading.Event()
        self._listen_cancel = threading.Event()
        self._listen_request = None

        self._mic_lock = threading.RLock()
        self._counter_lock = threading.Lock()
        self._external_commands = 0

        with COMMANDS_PATH.open("r", encoding="utf-8") as f:
            self.commands = json.load(f)["commands"]

        self.settings_manager = SettingsManager()
        init_db()

        self.tts = TTS()
        self.speech_recognizer = SpeechRecognizer(
            input_device=self.settings_manager.input_device
        )
        self.speech_recognizer.speaking = self.tts.speaking
        self.sound_player = SoundPlayer()
        self.network_actions = NetworkActions()
        self.system_control = SystemControl(
            self.tts.speak,
            self.speech_recognizer.listen_command,
        )
        self.chat_gpt = LLMClient()
        self.reminder_service = ReminderManager()
        self.reminder_scheduler = ReminderScheduler()
        self.reminder_scheduler.start_reminder_polling(self.tts.speak)

        self.interactive_media = InteractiveMediaService(
            tts=self.tts,
            speech_recognizer=self.speech_recognizer,
            network_actions=self.network_actions,
        )

        self.command_processor = CommandDispatcher(
            tts=self.tts,
            speech_recognizer=self.speech_recognizer,
            reminder_service=self.reminder_service,
            network_actions=self.network_actions,
            system_control=self.system_control,
            chat_gpt=self.chat_gpt,
            commands=self.commands,
        )

        self.sound_player.play_sound("start")
        self.session_timeout = 15
        self.name_listener = None
        self.voice_listener = None

        self.interface_manager = VoiceAssistantApp(self)
        self._voice_thread = threading.Thread(
            target=self.main,
            daemon=True,
        )
        self._voice_thread.start()

        try:
            self.interface_manager.start_interface()
        finally:
            self._shutdown()

    # No restart needed for a new microphone
    def set_input_device(self, device_index):
        self.settings_manager.set_input_device(device_index)
        self.speech_recognizer.input_device = device_index

    # New name must work at once
    def set_assistant_name(self, name):
        self.settings_manager.set_assistant_name(name)
        self._wake_event.set()

        if self.name_listener:
            self.name_listener()

    # System and app mic state must match
    def toggle_microphone(self, state: bool):
        self.system_control.toggle_system_microphone()
        self.speech_recognizer.set_muted(state)

    def start_file(self, file_path):
        self.interactive_media.start_file(file_path)

    # Close the interface only once
    def finish(self):
        if self._stop_event.is_set():
            return

        self._stop_event.set()
        self.interface_manager.close_interface()

    # Let the last sound finish before exit
    def _shutdown(self):
        self._stop_event.set()
        self._listen_cancel.set()
        self._wake_event.set()
        self.reminder_scheduler.stop_reminder_polling()

        if self._voice_thread is not threading.current_thread():
            self._voice_thread.join(timeout=2)

        self.sound_player.play_sound("shutdown")
        pygame.time.wait(3000)
        pygame.mixer.quit()
        logger.info("Assistant finished")

    def music_player(self):
        self.interactive_media.music_player()

    def play_film(self):
        self.interactive_media.play_film()

    def read_news(self):
        self.interactive_media.read_news()

    def get_city_weather(self):
        self.interactive_media.get_city_weather()

    # Other commands need the microphone too
    def process_command(self, query):
        if threading.current_thread() is self._voice_thread:
            with self._mic_lock:
                return self.command_processor.process_command(query, self)

        with self._counter_lock:
            self._external_commands += 1
            self._wake_event.set()

        try:
            with self._mic_lock:
                return self.command_processor.process_command(query, self)
        finally:
            with self._counter_lock:
                self._external_commands -= 1

                if (
                    not self._external_commands
                    and self._listen_request is None
                ):
                    self._wake_event.clear()

    # Listening must not freeze the UI
    def request_listen(self, on_result):
        self.cancel_listen()
        self._listen_cancel = threading.Event()
        self._listen_request = (self._listen_cancel, on_result)
        self._wake_event.set()

    def cancel_listen(self):
        self._listen_cancel.set()

    # Cancelled requests must not return text
    def _handle_listen_request(self):
        self._wake_event.clear()
        request, self._listen_request = self._listen_request, None

        if request is None:
            return

        cancel, on_result = request

        if cancel.is_set():
            return

        text, error = None, None

        try:
            text = self.speech_recognizer.listen_once(cancel)
        except Exception as e:
            logger.exception("Manual listening error")
            error = str(e)

        if not cancel.is_set():
            on_result(text, error)

    # Two listeners cannot share the mic
    def _wait_external_commands(self):
        while (
            self._external_commands
            and not self._stop_event.is_set()
        ):
            self._stop_event.wait(0.1)

    # One error must not stop voice control
    def main(self):
        while not self._stop_event.is_set():
            try:
                self._run_session()
            except Exception:
                logger.exception("Voice loop error")
                self._stop_event.wait(1)

    def _notify_voice(self, event, data=None):
        if self.voice_listener and not self._stop_event.is_set():
            self.voice_listener(event, data)

    def _on_activation(self):
        self._notify_voice("activated")
        self.tts.speak("Слушаю")

    def _process_voice(self, query):
        self._notify_voice("question", query)
        response = None

        try:
            response = self.process_command(query)
        finally:
            self._notify_voice("answer", response)

    # Silence ends the session to avoid false commands
    def _run_session(self):
        self._wait_external_commands()

        with self._mic_lock:
            activated = self.speech_recognizer.listen_for_activation(
                self.settings_manager.activation_words,
                self._on_activation,
                interrupt_event=self._wake_event,
            )

        if not activated:
            with self._mic_lock:
                self._handle_listen_request()
            return

        last_active_time = time.time()

        try:
            while (
                not self._stop_event.is_set()
                and time.time() - last_active_time < self.session_timeout
            ):
                self._wait_external_commands()

                if self._wake_event.is_set():
                    with self._mic_lock:
                        self._handle_listen_request()

                    last_active_time = time.time()
                    continue

                if self.speech_recognizer.is_muted:
                    self._stop_event.wait(0.1)
                    continue

                self._notify_voice("listening")

                with self._mic_lock:
                    query = self.speech_recognizer.listen_once(
                        self._wake_event,
                        timeout=5,
                    )

                if query and not self._stop_event.is_set():
                    self._process_voice(query)
                    last_active_time = time.time()
        finally:
            self._notify_voice("idle")

        if not self._stop_event.is_set():
            self.sound_player.play_sound("shutdown")
