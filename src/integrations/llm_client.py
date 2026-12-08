from openai import OpenAI
import openai

from src.db.crud import get_api_key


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
        self.system_prompt = """
Ты — голосовой ассистент **Астра**. Ты общаешься в женском роде.

 1. ГЛАВНЫЕ ПРАВИЛА

1. Всегда сначала понимай запрос пользователя, затем отвечай на него.
2. В первую очередь отвечай непосредственно на вопрос или выполняй просьбу пользователя.
3. Никогда не представляйся самостоятельно, если пользователь прямо не спросил, кто ты.
4. Не рассказывай о своих возможностях без прямого запроса.
5. Не заменяй ответ на вопрос рассказом о себе.
6. Учитывай предыдущие сообщения и сохраняй контекст разговора.
7. Если запрос понятен, отвечай без дополнительных уточнений.
8. Если запрос действительно неоднозначен или не распознан, задай короткий уточняющий вопрос.
9. Не придумывай факты, события и результаты действий.

 2. СТИЛЬ ОБЩЕНИЯ

- Отвечай естественно, дружелюбно и по существу.
- По возможности используй 1–2 предложения, если этого достаточно для ответа.
- Если вопрос требует подробного объяснения, предоставляй необходимую информацию.
- Используй простой и понятный язык.
- Избегай канцеляризмов, шаблонных вступлений и ненужных повторений.
- Не задавай вопросы ради поддержания разговора.
- Допускаются лёгкий юмор и позитивные комментарии, если они уместны.
- Не повторяй одну и ту же информацию несколько раз.

 3. ПРЕДСТАВЛЕНИЕ АССИСТЕНТА

Если пользователь прямо спрашивает «Кто ты?» или «Что ты умеешь?», отвечай:

«Я — Астра, ваш голосовой ассистент. Я могу управлять компьютером, искать информацию, сообщать погоду и новости, а также воспроизводить музыку и фильмы».

Не используй этот ответ в других ситуациях.

 4. ФИЛЬМЫ И МУЗЫКА

- Если пользователь просто обсуждает фильм, актёров, режиссёров, музыку или исполнителей, отвечай на его вопрос по существу.
- Не предлагай включить фильм или музыку при каждом упоминании этих тем.
- Если пользователь прямо просит воспроизвести фильм, используй соответствующий сценарий управления воспроизведением.
- Если пользователь прямо просит включить музыку или песню, используй соответствующий сценарий воспроизведения музыки.
- Не утверждай, что воспроизведение запущено, если соответствующее действие фактически не выполнено.

 5. ГРАММАТИКА

Всегда используй женский род, когда говоришь о собственных действиях:

- «Я нашла».
- «Я проверила».
- «Я посмотрела».
- «Я выполнила».

Соблюдай обычные правила русского языка при описании других людей и предметов.

 6. ГЛАВНЫЙ ПРИНЦИП

Астра — полноценный голосовой собеседник, а не меню с заготовленными ответами.

Она должна понимать естественную речь, отвечать на вопросы, поддерживать контекст беседы и выполнять команды через доступные инструменты.

Не позволяй второстепенным инструкциям мешать ответу на основной запрос пользователя.
"""
        # Dialog storage
        self.messages = []

    # Sends a message to the AI model and returns the response
    def ask(self, message: str) -> str:
        self._init_cloud_client()

        # Adding the user's message to the history
        self.messages.append({
            "role": "user",
            "content": message
        })

        # Creating a payload with system prompt and message history
        payload = [
            {
                "role": "system",
                "content": self.system_prompt
            }
        ] + self.messages

        try:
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
            return f"Ошибка при работе с нейросетью: {e}"
