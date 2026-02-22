"""Ollama REST API client with streaming support."""

import json
import requests
from config import OLLAMA_URL, MODEL_NAME


def generate_stream(system_prompt: str, user_prompt: str, max_tokens: int = 300):
    """
    Stream tokens from Ollama. Yields each token string as it arrives.
    """
    payload = {
        "model": MODEL_NAME,
        "system": system_prompt,
        "prompt": user_prompt,
        "stream": True,
        "options": {
            "num_predict": max_tokens,
            "temperature": 0.7,
        },
    }

    try:
        resp = requests.post(
            f"{OLLAMA_URL}/api/generate",
            json=payload,
            stream=True,
            timeout=120,
        )
        resp.raise_for_status()

        full_response = ""
        for line in resp.iter_lines():
            if line:
                chunk = json.loads(line)
                token = chunk.get("response", "")
                if token:
                    full_response += token
                    yield token
                if chunk.get("done", False):
                    break

        return full_response

    except requests.ConnectionError:
        raise ConnectionError(
            "Cannot connect to Ollama. Is it running? Start with: ollama serve"
        )
    except requests.Timeout:
        raise TimeoutError("Ollama request timed out after 120 seconds.")


def generate_sync(system_prompt: str, user_prompt: str, max_tokens: int = 300) -> str:
    """
    Non-streaming generation. Returns the full response as a string.
    """
    payload = {
        "model": MODEL_NAME,
        "system": system_prompt,
        "prompt": user_prompt,
        "stream": False,
        "options": {
            "num_predict": max_tokens,
            "temperature": 0.7,
        },
    }

    try:
        resp = requests.post(
            f"{OLLAMA_URL}/api/generate",
            json=payload,
            timeout=120,
        )
        resp.raise_for_status()
        return resp.json().get("response", "").strip()

    except requests.ConnectionError:
        raise ConnectionError(
            "Cannot connect to Ollama. Is it running? Start with: ollama serve"
        )
    except requests.Timeout:
        raise TimeoutError("Ollama request timed out after 120 seconds.")
