import json
import os
import urllib.request


LLAMA_URL = os.getenv(
    "JOB_AGENT_LLM_URL",
    "http://127.0.0.1:11437/v1/chat/completions"
)

MODEL = os.getenv(
    "JOB_AGENT_MODEL",
    "qwen2.5-coder-3b-instruct-q4_k_m"
)


def chat_json(system_prompt, user_prompt, max_tokens=2048):
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "chat_template_kwargs": {
            "enable_thinking": False
        },
        "response_format": {
            "type": "json_object"
        },
        "temperature": 0.1,
        "max_tokens": max_tokens
    }

    request = urllib.request.Request(
        LLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=600) as response:
        result = json.loads(response.read().decode("utf-8"))

    content = result["choices"][0]["message"].get("content", "")
#This is START a new inserts for monitoring and debugging
    choice = result["choices"][0]

    print("LLM finish_reason:", choice.get("finish_reason"))
    print("LLM response length:", len(content))
    print("LLM response ending:", repr(content[-300:]))
#This is END a new inserts for monitoring and debugging
    if not content:
        raise ValueError("llama.cpp returned empty message content")

    return json.loads(content)
