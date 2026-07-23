#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional


class OllamaLanApiError(RuntimeError):
    pass


class OllamaLanClient:
    def __init__(
        self,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        timeout: float = 300,
    ) -> None:
        self.base_url = (base_url or os.environ.get("OLLAMA_LAN_API_URL") or "http://192.168.1.70:5050").rstrip("/")
        self.api_key = api_key or os.environ.get("OLLAMA_LAN_API_KEY") or ""
        self.timeout = timeout

    def health(self) -> Dict[str, Any]:
        return self._request("GET", "/health")

    def models(self) -> List[str]:
        response = self._request("GET", "/models")
        return response.get("models", [])

    def chat(
        self,
        prompt: str,
        data: Any = None,
        user_data: Any = None,
        messages: Optional[List[Dict[str, str]]] = None,
        model: Optional[str] = None,
        system: Optional[str] = None,
        think: Optional[bool] = False,
        temperature: Optional[float] = None,
        options: Optional[Dict[str, Any]] = None,
        raw: bool = False,
    ) -> Any:
        payload: Dict[str, Any] = {"prompt": prompt}

        if messages:
            payload["messages"] = messages
        if data is not None:
            payload["data"] = data
        if user_data is not None:
            payload["user_data"] = user_data
        if model:
            payload["model"] = model
        if system:
            payload["system"] = system
        if think is not None:
            payload["think"] = think
        if temperature is not None:
            payload["temperature"] = temperature
        if options:
            payload["options"] = options

        response = self._request("POST", "/chat", payload)
        if raw:
            return response
        return response.get("response", "")

    def _request(self, method: str, path: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        url = self.base_url + path
        body = None
        headers = {"Accept": "application/json"}

        if payload is not None:
            body = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"

        if self.api_key:
            headers["Authorization"] = "Bearer " + self.api_key

        request = urllib.request.Request(url, data=body, headers=headers, method=method)

        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            message = exc.read().decode("utf-8", errors="replace")
            raise OllamaLanApiError("API returned HTTP {}: {}".format(exc.code, message)) from exc
        except urllib.error.URLError as exc:
            raise OllamaLanApiError("Could not connect to {}: {}".format(url, exc.reason)) from exc


class ChatBot:
    def __init__(
        self,
        client: Optional[OllamaLanClient] = None,
        user_data: Any = None,
        model: Optional[str] = None,
        system: Optional[str] = None,
        think: Optional[bool] = False,
        temperature: Optional[float] = None,
        max_history_messages: int = 20,
    ) -> None:
        self.client = client or OllamaLanClient()
        self.user_data = user_data
        self.model = model
        self.system = system or "You are a helpful chatbot. Use the provided user data when it is relevant."
        self.think = think
        self.temperature = temperature
        self.max_history_messages = max_history_messages
        self.history: List[Dict[str, str]] = []

    def send(self, message: str, data: Any = None, raw: bool = False) -> Any:
        recent_history = self.history[-self.max_history_messages :]
        response = self.client.chat(
            prompt=message,
            data=data,
            user_data=self.user_data,
            messages=recent_history,
            model=self.model,
            system=self.system,
            think=self.think,
            temperature=self.temperature,
            raw=True,
        )

        answer = response.get("response", "")
        self.history.append({"role": "user", "content": message})
        self.history.append({"role": "assistant", "content": answer})

        if raw:
            return response
        return answer

    def clear(self) -> None:
        self.history.clear()

    def set_user_data(self, user_data: Any) -> None:
        self.user_data = user_data


if __name__ == "__main__":
    client = OllamaLanClient()
    print(client.chat("Say hello from Python in one short sentence.", data={"from": "laptop python"}))
