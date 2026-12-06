
import json
import os
import re
import urllib.error
import urllib.request


LLAMA_URL = os.getenv(
    "JOB_AGENT_LLM_URL",
    "http://127.0.0.1:11437/v1/chat/completions"
)

MODEL = os.getenv(
    "JOB_AGENT_MODEL",
    "qwen2.5-coder-3b-instruct-q4_k_m"
)

TIMEOUT = int(os.getenv("JOB_AGENT_LLM_TIMEOUT", "600"))


def parse_json_response(content):
    """Parse JSON even if the model wraps it in Markdown fences."""

    if not isinstance(content, str) or not content.strip():
        raise ValueError("LLM returned empty content")

    content = content.strip()

    # Remove Markdown code fences.
    content = re.sub(
        r"^\s*```(?:json)?\s*",
        "",
        content,
        flags=re.IGNORECASE
    )
    content = re.sub(r"\s*```\s*$", "", content)

    try:
        return json.loads(content)
    except json.JSONDecodeError:
        # Recover a JSON object from surrounding text.
        start = content.find("{")
        end = content.rfind("}")

        if start == -1 or end <= start:
            raise ValueError(
                f"No valid JSON object found: {content[:300]}"
            )

        return json.loads(content[start:end + 1])


def chat_json(system_prompt, user_prompt, max_tokens=2048):
    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": user_prompt
            }
        ],
        "response_format": {
            "type": "json_object"
        },
        "temperature": 0.1,
        "max_tokens": max_tokens
    }

    request = urllib.request.Request(
        LLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(
            request,
            timeout=TIMEOUT
        ) as response:
            result = json.loads(
                response.read().decode("utf-8")
            )

    except urllib.error.HTTPError as exc:
        error_body = exc.read().decode(
            "utf-8", errors="replace"
        )
        raise RuntimeError(
            f"LLM HTTP error {exc.code}: {error_body[:1000]}"
        ) from exc

    except urllib.error.URLError as exc:
        raise RuntimeError(
            f"Cannot connect to llama.cpp at {LLAMA_URL}: {exc}"
        ) from exc

    choices = result.get("choices", [])

    if not choices:
        raise ValueError("LLM response contains no choices")

    choice = choices[0]
    message = choice.get("message", {})
    content = message.get("content", "")

    finish_reason = choice.get("finish_reason")

    print("LLM model:", result.get("model", MODEL))
    print("LLM finish_reason:", finish_reason)
    print("LLM response length:", len(content))

    if finish_reason == "length":
        raise ValueError(
            "LLM response was truncated. Increase max_tokens."
        )

    parsed = parse_json_response(content)

    if not isinstance(parsed, dict):
        raise ValueError("LLM response must be a JSON object")

    return parsed
