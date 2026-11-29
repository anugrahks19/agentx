"""Multi-Provider & Offline LLM Router for VERITAS-M2M (Zero External Dependencies).

Verified Live Model Defaults (Nov 2026):
  1. gemini      : gemini-3-flash-preview (Google Gemini API via GEMINI_API_KEY / GOOGLE_API_KEY)
  2. groq        : qwen/qwen3.8-27b (Groq LPU API via GROQ_API_KEY — ~200ms/turn!)
  3. openrouter  : nvidia/nemotron-3.5-lightning:free (OpenRouter API via OPENROUTER_API_KEY)
  4. ollama      : Offline local Ollama server at http://127.0.0.1:11434 (VERITAS_OLLAMA_MODEL)
  5. local_http  : Offline OpenAI-compatible local server (LM Studio / llama.cpp / vLLM via LOCAL_LLM_URL)
  6. offline     : Deterministic zero-latency symbolic engine (no network, no GPU, <1.5ms/turn)
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, Optional

HERE = Path(__file__).resolve().parent

DEPRECATED_MODEL_MIGRATIONS = {
    "gemini-2.5-flash": "gemini-3-flash-preview",
    "gemini-2.0-flash": "gemini-3-flash-preview",
    "gemini-1.5-flash": "gemini-3-flash-preview",
    "llama-3.3-70b-versatile": "qwen/qwen3.8-27b",
    "llama-3.1-8b-instant": "qwen/qwen3.8-27b",
    "google/gemini-2.0-flash-001": "nvidia/nemotron-3.5-lightning:free",
}


def load_dotenv_safe(force_reload: bool = False) -> None:
    """Load key=value pairs from .env files and auto-upgrade retired model IDs."""
    candidates = [
        HERE / ".env",
        HERE.parent / ".env",
        HERE.parent.parent / ".env",
        Path.home() / ".env",
    ]
    for path in candidates:
        if not path.is_file():
            continue
        try:
            for raw_line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                if line.startswith("export "):
                    line = line[7:].strip()
                key, _, val = line.partition("=")
                key = key.strip()
                val = val.strip().strip('"').strip("'")
                if val in DEPRECATED_MODEL_MIGRATIONS:
                    val = DEPRECATED_MODEL_MIGRATIONS[val]
                if key and val and (force_reload or key not in os.environ):
                    os.environ[key] = val
        except OSError:
            continue

    # Also sanitize already-exported env vars if they hold a retired slug
    for env_k in ("VERITAS_GEMINI_MODEL", "VERITAS_GROQ_MODEL", "VERITAS_OPENROUTER_MODEL"):
        cur = os.environ.get(env_k, "")
        if cur in DEPRECATED_MODEL_MIGRATIONS:
            os.environ[env_k] = DEPRECATED_MODEL_MIGRATIONS[cur]


load_dotenv_safe()


class LLMRouter:
    """Unified, fault-tolerant JSON/text LLM client with automatic provider failover."""

    _ollama_checked: Optional[str] = None
    _ollama_probed: bool = False

    def __init__(self, backend: Optional[str] = None, timeout: float = 8.0):
        load_dotenv_safe()
        self.requested_backend = (backend or os.environ.get("VERITAS_LLM_BACKEND", "auto")).strip().lower()
        self.timeout = float(os.environ.get("VERITAS_LLM_TIMEOUT", timeout))
        self.calls = 0
        self.failures = 0
        self.last_provider_used = "offline"
        self.last_model_used = "symbolic"
        self.last_error: Optional[str] = None

    @classmethod
    def detect_ollama_model(cls, timeout: float = 0.5) -> Optional[str]:
        explicit = os.environ.get("VERITAS_OLLAMA_MODEL", "").strip()
        if explicit:
            return explicit
        if cls._ollama_probed:
            return cls._ollama_checked
        cls._ollama_probed = True
        base = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
        req = urllib.request.Request(f"{base}/api/tags", method="GET")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                models = [m.get("name") for m in data.get("models", []) if m.get("name")]
                preferred = ("qwen", "llama3", "gemma", "mistral", "phi")
                for pref in preferred:
                    for m in models:
                        if pref in m.lower():
                            cls._ollama_checked = m
                            return m
                cls._ollama_checked = models[0] if models else None
        except Exception:
            cls._ollama_checked = None
        return cls._ollama_checked

    def resolve_provider(self, allow_auto_cloud: bool = True) -> str:
        b = self.requested_backend
        if b in ("offline", "symbolic", "none"):
            return "offline"
        if b in ("gemini", "groq", "openrouter", "ollama", "local_http"):
            return b
        if allow_auto_cloud:
            # Prefer Groq first in auto mode when available (~200ms ultra-low latency!), then Gemini, then OpenRouter
            if os.environ.get("GROQ_API_KEY"):
                return "groq"
            if os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"):
                return "gemini"
            if os.environ.get("OPENROUTER_API_KEY"):
                return "openrouter"
        if os.environ.get("LOCAL_LLM_URL"):
            return "local_http"
        if self.detect_ollama_model() is not None:
            return "ollama"
        return "offline"

    def active_model_label(self, provider: Optional[str] = None) -> str:
        p = provider or self.resolve_provider()
        if p == "gemini":
            return f"gemini/{os.environ.get('VERITAS_GEMINI_MODEL', 'gemini-3-flash-preview')}"
        if p == "groq":
            return f"groq/{os.environ.get('VERITAS_GROQ_MODEL', 'qwen/qwen3.8-27b')}"
        if p == "openrouter":
            return f"openrouter/{os.environ.get('VERITAS_OPENROUTER_MODEL', 'nvidia/nemotron-3.5-lightning:free')}"
        if p == "ollama":
            return f"ollama/{self.detect_ollama_model() or 'local'}"
        if p == "local_http":
            return f"local_http/{os.environ.get('LOCAL_LLM_MODEL', 'local')}"
        return "offline/symbolic-vault"

    def status_summary(self) -> Dict[str, Any]:
        ollama_model = self.detect_ollama_model()
        resolved = self.resolve_provider()
        return {
            "configured_backend": self.requested_backend,
            "resolved_provider": resolved,
            "active_model": self.active_model_label(resolved),
            "available_providers": {
                "gemini": bool(os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")),
                "gemini_model": os.environ.get("VERITAS_GEMINI_MODEL", "gemini-3-flash-preview"),
                "groq": bool(os.environ.get("GROQ_API_KEY")),
                "groq_model": os.environ.get("VERITAS_GROQ_MODEL", "qwen/qwen3.8-27b"),
                "openrouter": bool(os.environ.get("OPENROUTER_API_KEY")),
                "openrouter_model": os.environ.get("VERITAS_OPENROUTER_MODEL", "nvidia/nemotron-3.5-lightning:free"),
                "ollama_offline": ollama_model is not None,
                "ollama_model": ollama_model,
                "local_http_offline": bool(os.environ.get("LOCAL_LLM_URL")),
                "symbolic_offline": True,
            },
            "calls": self.calls,
            "failures": self.failures,
            "last_provider_used": self.last_provider_used,
            "last_model_used": self.last_model_used,
            "last_error": self.last_error,
        }

    def complete_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.25,
        max_tokens: int = 320,
    ) -> Optional[Dict[str, Any]]:
        provider = self.resolve_provider()
        if provider == "offline":
            self.last_provider_used = "offline"
            self.last_model_used = "symbolic"
            return None

        self.calls += 1
        chain = [provider] + [p for p in ("groq", "gemini", "openrouter", "ollama") if p != provider]
        for cand in chain:
            if cand != provider and not self._provider_ready(cand):
                continue
            try:
                raw_text = self._dispatch(cand, system_prompt, user_prompt, temperature, max_tokens, json_mode=True)
                parsed = _extract_json_object(raw_text) if raw_text else None
                if parsed is not None:
                    self.last_provider_used = cand
                    self.last_model_used = self.active_model_label(cand)
                    self.last_error = None
                    return parsed
            except urllib.error.HTTPError as e:
                body = e.read().decode("utf-8", errors="ignore")[:180]
                self.last_error = f"{cand} HTTP {e.code}: {body}"
                continue
            except Exception as e:
                self.last_error = f"{cand} {type(e).__name__}: {str(e)[:140]}"
                continue

        self.failures += 1
        self.last_provider_used = "offline_fallback"
        self.last_model_used = "symbolic"
        return None

    def _provider_ready(self, provider: str) -> bool:
        if provider == "gemini":
            return bool(os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"))
        if provider == "groq":
            return bool(os.environ.get("GROQ_API_KEY"))
        if provider == "openrouter":
            return bool(os.environ.get("OPENROUTER_API_KEY"))
        if provider == "ollama":
            return self.detect_ollama_model() is not None
        if provider == "local_http":
            return bool(os.environ.get("LOCAL_LLM_URL"))
        return False

    def _dispatch(
        self,
        provider: str,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        max_tokens: int,
        json_mode: bool = True,
    ) -> Optional[str]:
        if provider == "gemini":
            return self._call_gemini(system_prompt, user_prompt, temperature, max_tokens, json_mode)
        if provider == "groq":
            key = os.environ.get("GROQ_API_KEY", "")
            model = os.environ.get("VERITAS_GROQ_MODEL", "qwen/qwen3.8-27b")
            if model in DEPRECATED_MODEL_MIGRATIONS:
                model = DEPRECATED_MODEL_MIGRATIONS[model]
            use_json_fmt = "gpt-oss" not in model.lower()
            return self._call_openai_compat(
                "https://api.groq.com/openai/v1/chat/completions",
                key,
                model,
                system_prompt,
                user_prompt,
                temperature,
                max_tokens,
                json_mode=json_mode and use_json_fmt,
            )
        if provider == "openrouter":
            key = os.environ.get("OPENROUTER_API_KEY", "")
            model = os.environ.get("VERITAS_OPENROUTER_MODEL", "nvidia/nemotron-3.5-lightning:free")
            if model in DEPRECATED_MODEL_MIGRATIONS:
                model = DEPRECATED_MODEL_MIGRATIONS[model]
            return self._call_openai_compat(
                "https://openrouter.ai/api/v1/chat/completions",
                key,
                model,
                system_prompt,
                user_prompt,
                temperature,
                max_tokens,
                json_mode=False,
            )
        if provider == "local_http":
            url = os.environ.get("LOCAL_LLM_URL", "http://127.0.0.1:1234/v1").rstrip("/")
            if not url.endswith("/chat/completions"):
                url = f"{url}/chat/completions"
            model = os.environ.get("LOCAL_LLM_MODEL", "local-model")
            return self._call_openai_compat(
                url,
                os.environ.get("LOCAL_LLM_API_KEY", "not-needed"),
                model,
                system_prompt,
                user_prompt,
                temperature,
                max_tokens,
                json_mode=False,
            )
        if provider == "ollama":
            return self._call_ollama(system_prompt, user_prompt, temperature, max_tokens, json_mode)
        return None

    def _call_gemini(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        max_tokens: int,
        json_mode: bool,
    ) -> Optional[str]:
        key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        if not key:
            return None
        model = os.environ.get("VERITAS_GEMINI_MODEL", "gemini-3-flash-preview")
        if model in DEPRECATED_MODEL_MIGRATIONS:
            model = DEPRECATED_MODEL_MIGRATIONS[model]
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
        gen_cfg: Dict[str, Any] = {
            "temperature": temperature,
            "maxOutputTokens": max(380, max_tokens),
            "thinkingConfig": {"thinkingBudget": 0},
        }
        if json_mode:
            gen_cfg["responseMimeType"] = "application/json"
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": gen_cfg,
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        candidates = data.get("candidates") or []
        if not candidates:
            return None
        parts = candidates[0].get("content", {}).get("parts") or []
        return "".join(p.get("text", "") for p in parts if "text" in p)

    def _call_openai_compat(
        self,
        url: str,
        api_key: str,
        model: str,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        max_tokens: int,
        json_mode: bool,
    ) -> Optional[str]:
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
            "User-Agent": "VERITAS-M2M/1.0",
        }
        body: Dict[str, Any] = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
            "max_tokens": max(250, max_tokens),
        }
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        req = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        choices = data.get("choices") or []
        if not choices:
            return None
        return choices[0].get("message", {}).get("content")

    def _call_ollama(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        max_tokens: int,
        json_mode: bool,
    ) -> Optional[str]:
        model = self.detect_ollama_model()
        if not model:
            return None
        base = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
        body: Dict[str, Any] = {
            "model": model,
            "stream": False,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }
        if json_mode:
            body["format"] = "json"
        req = urllib.request.Request(
            f"{base}/api/chat",
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data.get("message", {}).get("content")


def _extract_json_object(text: str) -> Optional[Dict[str, Any]]:
    text = text.strip()
    if text.startswith("```"):
        lines = [ln for ln in text.splitlines() if not ln.strip().startswith("```")]
        text = "\n".join(lines).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    try:
        obj = json.loads(text[start : end + 1])
        return obj if isinstance(obj, dict) else None
    except json.JSONDecodeError:
        return None
