"""The AI agent: translates a natural-language question into one SELECT query."""
import re
import time
from pathlib import Path

import openai

from sql_guard import UnsafeQueryError, check_select_only

PROMPT_FILE = Path(__file__).parent / "prompts" / "system_prompt.txt"


class AgentError(Exception):
    """A problem with the agent, with a message that can be shown to the user."""


class SqlAgent:
    def __init__(self, api_key, model):
        self.model = model
        self.client = openai.OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=api_key,
            timeout=90,
            max_retries=1,
        )

    def generate(self, question, schema):
        """Return {"sql": ...} or, when no query is possible, {"message": ...}."""
        prompt = PROMPT_FILE.read_text(encoding="utf-8").replace("{schema}", schema)
        started = time.perf_counter()
        reply, used_model = self._ask(prompt, question)
        info = {"model": used_model, "seconds": round(time.perf_counter() - started, 1)}

        text = remove_code_fence(reply)
        if text.upper().startswith("MESSAGE:"):
            return {"message": text[len("MESSAGE:"):].strip(), **info}
        try:
            check_select_only(text)
        except UnsafeQueryError as error:
            raise AgentError(
                f"The agent did not return a valid SELECT query ({error}) "
                "Try again or rephrase the question.") from error
        return {"sql": text, **info}

    def _ask(self, system_prompt, question):
        """Send one request to OpenRouter and return (answer text, model used)."""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                temperature=0,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": question},
                ],
            )
        except openai.AuthenticationError as error:
            raise AgentError("OpenRouter rejected the API key. "
                             "Check OPENROUTER_API_KEY in the settings.") from error
        except openai.RateLimitError as error:
            raise AgentError("The AI model is busy or the usage limit was reached. "
                             "Wait a moment and try again.") from error
        except openai.NotFoundError as error:
            # OpenRouter also answers 404 when the model exists but no provider can
            # serve it, so its own explanation is shown as well.
            detail = error.body.get("message") if isinstance(error.body, dict) else None
            raise AgentError(f"The model '{self.model}' is not available on OpenRouter"
                             f"{f' ({detail})' if detail else ''}. "
                             "Check MODEL_NAME in the settings.") from error
        except openai.APITimeoutError as error:
            raise AgentError("The AI model took too long to answer. Try again.") from error
        except openai.APIConnectionError as error:
            raise AgentError("Cannot reach OpenRouter. Check your internet connection.") from error
        except openai.APIStatusError as error:
            raise AgentError(f"OpenRouter returned an error (HTTP {error.status_code}). "
                             "Try again later.") from error
        except (openai.OpenAIError, ValueError) as error:
            raise AgentError("OpenRouter sent an unreadable answer. Try again.") from error

        # OpenRouter can also answer HTTP 200 without a usable choice.
        choices = getattr(response, "choices", None)
        content = choices[0].message.content if choices and choices[0].message else None
        if not content or not content.strip():
            raise AgentError("The AI model returned an empty answer. Try again.")
        return content.strip(), response.model or self.model


def remove_code_fence(text):
    """Some models wrap the query in ```sql ... ``` although told not to."""
    match = re.fullmatch(r"```\w*\s*\n(.*?)\n?\s*```", text.strip(), re.DOTALL)
    return match.group(1).strip() if match else text.strip()
