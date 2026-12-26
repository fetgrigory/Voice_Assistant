import threading
from pathlib import Path

from openai import OpenAI
import openai

from src.db.crud import get_api_key

# Path to the system prompt file
PROMPT_PATH = Path(__file__).resolve().parent / "system_prompt.md"


class LLMClient:
    FALLBACK_ERRORS = (
        openai.InternalServerError,
        openai.APIConnectionError,
        openai.APITimeoutError,
        openai.AuthenticationError,
        openai.PermissionDeniedError,
        openai.RateLimitError,
    )

    # Creates cloud client if API key is available
    def _init_cloud_client(self):
        if self.cloud_client is None:
            api_key = get_api_key("z.ai")
            if api_key:
                self.cloud_client = OpenAI(
                    api_key=api_key,
                    base_url="https://api.z.ai/api/paas/v4/",
                    timeout=15.0,
                    max_retries=0
                )

    def __init__(
        self,
        cloud_model_name: str = "glm-4.5-flash",
        local_model_name: str = "hf.co/ai-sage/GigaChat3.1-10B-A1.8B-GGUF:Q6_K",
    ):
        # 1st: cloud model (Z.AI)
        self.cloud_model_name = cloud_model_name
        self.cloud_client = None
        self._init_cloud_client()

        # 2nd: local model (Ollama) - fallback
        self.local_model_name = local_model_name
        self.client = OpenAI(
            base_url="http://localhost:11434/v1",
            api_key="ollama"
        )

        # System prompt
        self.system_prompt = PROMPT_PATH.read_text(encoding="utf-8").strip()

        # Dialog storage
        self.messages = []

        # Voice, chat and HUD share one history, so requests go one by one
        self._lock = threading.Lock()

    # Sends a message to the AI model and returns the response
    def ask(self, message: str) -> str:
        with self._lock:
            return self._ask(message)

    def _ask(self, message: str) -> str:
        # Adding the user's message to the history
        self.messages.append({
            "role": "user",
            "content": message
        })

        try:
            self._init_cloud_client()

            # Creating a payload with system prompt and message history
            payload = [
                {
                    "role": "system",
                    "content": self.system_prompt
                }
            ] + self.messages

            # First: cloud model (Z.AI), if API key is available
            if self.cloud_client is not None:
                try:
                    result = self.cloud_client.chat.completions.create(
                        model=self.cloud_model_name,
                        messages=payload
                    )

                except self.FALLBACK_ERRORS:
                    # Cloud error -> switch to Ollama
                    result = self.client.chat.completions.create(
                        model=self.local_model_name,
                        messages=payload
                    )

            else:
                # No API key -> use Ollama directly
                result = self.client.chat.completions.create(
                    model=self.local_model_name,
                    messages=payload
                )

            # Getting the response text
            response_text = (
                result.choices[0].message.content or ""
            ).strip()

            # Saving assistant response in history
            self.messages.append({
                "role": "assistant",
                "content": response_text
            })

            return response_text

        except Exception as e:
            self.messages.pop()
            return f"Ошибка при работе с нейросетью: {e}"
