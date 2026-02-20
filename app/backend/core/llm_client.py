import json
import re
from collections.abc import Generator

import anthropic


class LLMAuthError(Exception):
    pass


class LLMRateLimitError(Exception):
    def __init__(self, retry_after: int) -> None:
        super().__init__(f"Rate limited. Retry after {retry_after}s.")
        self.retry_after = retry_after


class LLMClient:
    def __init__(self, api_key: str, model: str = "claude-opus-4-6") -> None:
        self._client = anthropic.Anthropic(api_key=api_key)
        self._model = model

    def complete_message(
        self,
        messages: list[dict],
        system: str = "",
        max_tokens: int = 4096,
    ) -> str:
        try:
            kwargs: dict = {
                "model": self._model,
                "max_tokens": max_tokens,
                "messages": messages,
            }
            if system:
                kwargs["system"] = system

            response = self._client.messages.create(**kwargs)
            return response.content[0].text
        except anthropic.AuthenticationError as exc:
            raise LLMAuthError("Invalid API key.") from exc
        except anthropic.RateLimitError as exc:
            retry_after = 30
            if hasattr(exc, "response") and exc.response is not None:
                header_val = exc.response.headers.get("retry-after")
                if header_val is not None:
                    try:
                        retry_after = int(header_val)
                    except ValueError:
                        pass
            raise LLMRateLimitError(retry_after=retry_after) from exc

    def stream_message(
        self,
        messages: list[dict],
        system: str = "",
        max_tokens: int = 4096,
    ) -> Generator[str, None, None]:
        try:
            kwargs: dict = {
                "model": self._model,
                "max_tokens": max_tokens,
                "messages": messages,
            }
            if system:
                kwargs["system"] = system

            with self._client.messages.stream(**kwargs) as stream:
                for text_chunk in stream.text_stream:
                    yield text_chunk
        except anthropic.AuthenticationError as exc:
            raise LLMAuthError("Invalid API key.") from exc
        except anthropic.RateLimitError as exc:
            retry_after = 30
            if hasattr(exc, "response") and exc.response is not None:
                header_val = exc.response.headers.get("retry-after")
                if header_val is not None:
                    try:
                        retry_after = int(header_val)
                    except ValueError:
                        pass
            raise LLMRateLimitError(retry_after=retry_after) from exc

    @staticmethod
    def parse_structured_response(text: str) -> dict | None:
        # Try ```json ... ``` block first
        json_block = re.search(r"```json\s*([\s\S]*?)```", text)
        if json_block:
            try:
                return json.loads(json_block.group(1).strip())
            except json.JSONDecodeError:
                pass

        # Try raw {...} block (outermost braces)
        brace_match = re.search(r"\{[\s\S]*\}", text)
        if brace_match:
            try:
                return json.loads(brace_match.group(0))
            except json.JSONDecodeError:
                pass

        return None
