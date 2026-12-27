import json
import logging
import queue
import threading
import time

import sounddevice as sd
import vosk

logger = logging.getLogger(__name__)


class SpeechRecognizer:
    def __init__(self, model_path="src/assets/vosk-model-small-ru-0.22", input_device=None):
        self.model = vosk.Model(model_path)
        self.input_device = input_device or sd.default.device[0]
        self.audio_queue = queue.Queue()
        self.target_samplerate = 16000
        self.is_muted = False
        # A placeholder, so the recognizer also works without TTS
        self.speaking = threading.Event()

    def set_muted(self, state):
        self.is_muted = bool(state)
        if self.is_muted:
            logger.info("Микрофон отключен.")
            with self.audio_queue.mutex:
                self.audio_queue.queue.clear()
        else:
            logger.info("Микрофон включен.")

    # False tells the caller that the name was not heard, only interrupted
    def listen_for_activation(self, activation_words, callback=None, interrupt_event=None):
        samplerate = self.target_samplerate
        rec = vosk.KaldiRecognizer(self.model, samplerate)

        def stream_callback(indata, frames, time_info, status):
            if status:
                logger.warning("Audio stream status: %s", status)
            self.audio_queue.put(bytes(indata))

        # Drop the audio left from the previous session
        with self.audio_queue.mutex:
            self.audio_queue.queue.clear()

        with sd.RawInputStream(
            samplerate=samplerate,
            blocksize=8000,
            device=self.input_device,
            dtype='int16',
            channels=1,
            callback=stream_callback
        ):
            logger.info("Ожидание активационного слова...")
            while True:
                if interrupt_event and interrupt_event.is_set():
                    return False
                if self.is_muted:
                    time.sleep(0.1)
                    continue
                try:
                    data = self.audio_queue.get(timeout=0.1)
                except queue.Empty:
                    continue

                # Do not recognize our own voice
                if self.speaking.is_set():
                    rec.Reset()
                    continue

                if rec.AcceptWaveform(data):
                    result = json.loads(rec.Result())
                    recognized_text = result.get('text', '').lower()

                    logger.info("Recognized: %s", recognized_text)
                    if any(word.lower().strip() in recognized_text for word in activation_words):
                        logger.info("Активационное слово распознано.")
                        if callback:
                            callback()
                        return True

    # Streams instead of recording a fixed length, so it can be cancelled
    def listen_once(self, stop_event, timeout=8):
        chunks = queue.Queue()
        rec = vosk.KaldiRecognizer(self.model, self.target_samplerate)

        def stream_callback(indata, frames, time_info, status):
            chunks.put(bytes(indata))

        with sd.RawInputStream(
            samplerate=self.target_samplerate,
            blocksize=4000,
            device=self.input_device,
            dtype='int16',
            channels=1,
            callback=stream_callback
        ):
            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                if stop_event.is_set() or self.is_muted:
                    return None
                try:
                    data = chunks.get(timeout=0.1)
                except queue.Empty:
                    continue

                # Do not recognize our own voice
                if self.speaking.is_set():
                    rec.Reset()
                    deadline = time.monotonic() + timeout
                    continue

                if rec.AcceptWaveform(data):
                    text = json.loads(rec.Result()).get('text', '')
                    if text:
                        return text.lower()

        return json.loads(rec.FinalResult()).get('text', '').lower() or None

    # Errors become None, because the callers only expect text or nothing
    def listen_command(self, duration=5):
        if self.is_muted:
            logger.info("Команда не распознана: микрофон отключен.")
            return None
        try:
            query = self.listen_once(threading.Event(), timeout=duration)
            logger.info("Recognized: %s", query)
            return query
        except Exception as e:
            logger.error("Audio recording error: %s", e)
            return None
