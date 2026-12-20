"""One interface for opt-in completion services. No automatic cloud fallback."""

import httpx

from ..config import cfg


def complete(system: str, prompt: str) -> tuple[str, int | None]:
    messages = [{"role": "system", "content": system}, {"role": "user", "content": prompt}]
    if cfg.provider == "ollama":
        r = httpx.post(
            cfg.ollama_url.rstrip("/") + "/api/chat",
            json={
                "model": cfg.llm_model,
                "messages": messages,
                "stream": False,
                "options": {"temperature": 0, "num_predict": 900},
            },
            timeout=90,
        )
        data = r.raise_for_status().json()
        return data["message"]["content"], data.get("eval_count", 0) + data.get(
            "prompt_eval_count", 0
        )
    if cfg.provider == "gemini":
        r = httpx.post(
            "https://generativelanguage.googleapis.com/v1beta/models/"
            + cfg.llm_model
            + ":generateContent",
            headers={"x-goog-api-key": cfg.gemini_api_key},
            json={
                "system_instruction": {"parts": [{"text": system}]},
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0, "maxOutputTokens": 900},
            },
            timeout=60,
        )
        data = r.raise_for_status().json()
        return data["candidates"][0]["content"]["parts"][0]["text"], data.get(
            "usageMetadata", {}
        ).get("totalTokenCount")
    if cfg.provider == "openai":
        r = httpx.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": "Bearer " + cfg.openai_api_key},
            json={"model": cfg.llm_model, "messages": messages, "max_completion_tokens": 900},
            timeout=60,
        )
        data = r.raise_for_status().json()
        return data["choices"][0]["message"]["content"], data.get("usage", {}).get("total_tokens")
    raise ValueError("No generation provider enabled")
