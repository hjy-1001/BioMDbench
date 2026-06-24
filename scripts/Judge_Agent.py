import requests


def Judge_Agent(
    prompt: str,
    model: str = None,
    api_key: str = None,
    base_url: str = None,
) -> str:
    """
    Evaluate an answer with a configurable OpenAI-compatible API.
    """
    from config import Judge_model, requesty_api, requesty_base_url

    resolved_model = model or Judge_model
    resolved_api_key = api_key or requesty_api
    resolved_base_url = base_url or requesty_base_url

    url = resolved_base_url.rstrip("/") + "/chat/completions"
    headers = {
        "Authorization": f"Bearer {resolved_api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": resolved_model,
        "messages": [{
            "role": "system",
            "content": [
                {"type": "text", "text": prompt}
            ],
        }],
        "max_tokens": 16384,
    }

    response = requests.post(url, headers=headers, json=payload, timeout=300)
    response.raise_for_status()
    data = response.json()
    return data["choices"][0]["message"]["content"]


if __name__ == "__main__":
    test = Judge_Agent("hello")
    print(test)
