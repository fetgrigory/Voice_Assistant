import logging
import threading

import sounddevice as sd

from piper import PiperVoice
from piper.config import SynthesisConfig

logger = logging.getLogger(__name__)


class TTS:
    def __init__(self):
        model_path = "ru_RU-irina-medium.onnx"

        logger.info("Loading Piper TTS model: %s", model_path)

        self.voice = PiperVoice.load(model_path)

        self.syn_config = SynthesisConfig(
            volume=1.0,
            length_scale=1.0,
        )

        self.enabled = True
        # Called as listener(speaking, text) from the speaking thread
        self.listener = None
        # Set while a phrase is playing, the recognizer checks it
        self.speaking = threading.Event()

        # Overlapping phrases would cut each other off
        self._speak_lock = threading.Lock()
        self._state_lock = threading.Lock()
        # Changes on every stop, so older phrases are dropped
        self._generation = 0
        self._muted_threads = set()

    # Waiting phrases are dropped too, or they would play right after stop
    def stop(self):
        with self._state_lock:
            self._generation += 1
            sd.stop()

    # Silence everything a cancelled request still wants to say
    def mute_thread(self, thread_id):
        with self._state_lock:
            self._muted_threads.add(thread_id)

    def unmute_thread(self, thread_id):
        with self._state_lock:
            self._muted_threads.discard(thread_id)

    def _cancelled(self, generation):
        with self._state_lock:
            return (
                not self.enabled
                or generation != self._generation
                or threading.get_ident() in self._muted_threads
            )

    def _notify(self, speaking, text):
        if self.listener:
            try:
                self.listener(speaking, text)
            except Exception:
                logger.exception("TTS listener error")

    def speak(self, message):
        message_str = str(message)

        if not message_str.strip():
            return

        with self._state_lock:
            generation = self._generation

        with self._speak_lock:
            if self._cancelled(generation):
                return

            logger.info("Speaking: %s", message_str)

            try:
                self.speaking.set()
                self._notify(True, message_str)

                for chunk in self.voice.synthesize(
                    message_str,
                    syn_config=self.syn_config
                ):
                    # Stop must not slip in between the check and the playback
                    with self._state_lock:
                        if (
                            not self.enabled
                            or generation != self._generation
                            or threading.get_ident() in self._muted_threads
                        ):
                            break

                        sd.play(
                            chunk.audio_int16_array,
                            samplerate=chunk.sample_rate
                        )

                    sd.wait()

            except Exception:
                logger.exception("Piper TTS error")

            finally:
                self.speaking.clear()
                self._notify(False, message_str)
