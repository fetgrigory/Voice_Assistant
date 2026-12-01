import json
import logging
import queue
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

    def set_muted(self, state):
        self.is_muted = bool(state)
        if self.is_muted:
            logger.info("Микрофон отключен.")
            with self.audio_queue.mutex:
                self.audio_queue.queue.clear()
        else:
            logger.info("Микрофон включен.")

    # Listen for the activation word
    def listen_for_activation(self, activation_words, callback=None):
        samplerate = self.target_samplerate
        rec = vosk.KaldiRecognizer(self.model, samplerate)

        def stream_callback(indata, frames, time_info, status):
            if status:
                logger.warning("Audio stream status: %s", status)
            self.audio_queue.put(bytes(indata))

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
                if self.is_muted:
                    time.sleep(0.1)
                    continue
                try:
                    data = self.audio_queue.get(timeout=0.1)
                except queue.Empty:
                    continue
                
                if rec.AcceptWaveform(data):
                    result = json.loads(rec.Result())
                    recognized_text = result.get('text', '').lower()

                    logger.info("Recognized: %s", recognized_text)
                    if any(word.lower().strip() in recognized_text for word in activation_words):
                        logger.info("Активационное слово распознано.")
                        if callback:
                            callback()
                        return

    # Recognize a voice command
    def listen_command(self, duration=5):
        if self.is_muted:
            logger.info("Команда не распознана: микрофон отключен.")
            return None
        samplerate = self.target_samplerate
        try:
            audio = sd.rec(
                int(duration * samplerate),
                samplerate=samplerate,
                device=self.input_device,
                channels=1,
                dtype='int16'
            )
            sd.wait()

            rec = vosk.KaldiRecognizer(self.model, samplerate)
            if rec.AcceptWaveform(audio.tobytes()):
                result = json.loads(rec.Result())
                query = result.get('text', '').lower()
                logger.info("Recognized: %s", query)
                return query
            return None
        except Exception as e:
            logger.error("Audio recording error: %s", e)
            return None
