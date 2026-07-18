"""engine/ai/ai_client.py — AI 客户端

AIClient — 统一 AI API call(OpenAI/Gemini/Claude/local模型)+ auto回退链
support Ollama 作为local保底方案
"""

from __future__ import annotations

import json
import logging
import os
from typing import Any, Callable, Optional

logger = logging.getLogger(__name__)


class AIClient:
    """AI 客户端"""

    PROVIDERS = {
        "openai": {"models": ["gpt-4", "gpt-4-turbo", "gpt-3.5-turbo"], "api_base": "https://api.openai.com/v1"},
        "gemini": {"models": ["gemini-1.5-pro", "gemini-1.5-flash", "gemini-1.0-pro"], "api_base": "https://generativelanguage.googleapis.com"},
        "anthropic": {"models": ["claude-3-opus", "claude-3-sonnet", "claude-3-haiku"], "api_base": "https://api.anthropic.com"},
        "local": {"models": ["llama-2", "mistral", "phi-2"], "api_base": "http://localhost:11434"},
    }

    FALLBACK_CHAIN = [
        ("openai", "gpt-4"),
        ("gemini", "gemini-1.5-pro"),
        ("anthropic", "claude-3-sonnet"),
        ("local", "llama-2"),
    ]

    def __init__(
        self,
        provider: str = "openai",
        api_key: str | None = None,
        model: str | None = None,
        api_base: str | None = None,
        enable_fallback: bool = True,
    ):
        self.provider = provider
        self.api_key = api_key
        self.model = model or self.PROVIDERS.get(provider, {}).get("models", ["gpt-4"])[0]
        self.api_base = api_base or self.PROVIDERS.get(provider, {}).get("api_base", "")
        self.enable_fallback = enable_fallback
        self._usage = {"total_tokens": 0, "requests": 0}
        self._current_chain_index = 0
        self._api_keys = {}
        self._init_providers()

    def _init_providers(self) -> None:
        """初始化各provider客户端(read各provider独立API密钥)"""
        self._providers = {}
        self._api_keys = {
            "openai": os.environ.get("OPENAI_API_KEY", self.api_key),
            "gemini": os.environ.get("GOOGLE_API_KEY"),
            "anthropic": os.environ.get("ANTHROPIC_API_KEY"),
        }

        try:
            import openai
            if self._api_keys["openai"]:
                self._providers["openai"] = openai.OpenAI(
                    api_key=self._api_keys["openai"],
                    base_url=self.PROVIDERS["openai"]["api_base"]
                )
            else:
                self._providers["openai"] = None
        except ImportError:
            logger.warning("openai SDK not installed")
            self._providers["openai"] = None

        try:
            import google.generativeai as genai
            if self._api_keys["gemini"]:
                genai.configure(api_key=self._api_keys["gemini"])
            self._providers["gemini"] = genai
        except ImportError:
            logger.warning("google-generativeai SDK not installed")
            self._providers["gemini"] = None

        try:
            from anthropic import Anthropic
            if self._api_keys["anthropic"]:
                self._providers["anthropic"] = Anthropic(api_key=self._api_keys["anthropic"])
            else:
                self._providers["anthropic"] = None
        except ImportError:
            logger.warning("anthropic SDK not installed")
            self._providers["anthropic"] = None

        try:
            import openai
            self._providers["local"] = openai.OpenAI(api_key="ollama", base_url=self._get_ollama_url())
        except ImportError:
            logger.warning("openai SDK not installed")
            self._providers["local"] = None

    def _call_with_fallback(self, fn: Callable, *args, **kwargs) -> dict:
        """auto回退的call(priority线API, Ollama作为last保底)"""
        errors = []
        start_index = self._current_chain_index

        available_providers = self._get_available_providers()

        if not available_providers:
            logger.warning("No providers available, attempting all configured providers")
            available_providers = list(self.FALLBACK_CHAIN)

        for try_provider, try_model in available_providers:
            if try_provider != self.provider or try_model != self.model:
                self.switch_provider(try_provider)
                self.switch_model(try_model)

            try:
                result = fn(*args, **kwargs)
                try:
                    self._current_chain_index = self.FALLBACK_CHAIN.index((try_provider, try_model))
                except ValueError:
                    self._current_chain_index = len(self.FALLBACK_CHAIN)
                logger.info(f"Successfully used {try_provider}/{try_model}")
                return result
            except Exception as e:
                errors.append(f"{try_provider}/{try_model}: {str(e)}")
                logger.warning(f"AI call failed on {try_provider}/{try_model}: {e}")

        logger.error(f"All providers failed: {errors}")
        return {
            "text": f"""[AIgeneratefailed] allprovider均failed. 

errordetails: {errors}

解决方案:
1. configuration线API密钥:
   - OpenAI: export OPENAI_API_KEY=your_key
   - Google Gemini: export GOOGLE_API_KEY=your_key
   - Anthropic: export ANTHROPIC_API_KEY=your_key

2. uselocalOllama(推荐作为保底):
   - install: curl -fsSL https://ollama.com/install.sh | sh
   - run: ollama serve
   - 拉取模型: ollama pull llama2
   - configuration: export SITECREAT_PROVIDER=local

3. checknetworkconnect和API密钥有效性""",
            "model": self.model,
            "provider": self.provider,
            "usage": {"total_tokens": 0},
            "_fallback_errors": errors,
            "_warning": "allAIprovider均not可",
        }

    def _get_available_providers(self) -> list[tuple[str, str]]:
        """get可providerlist(priority线API, Ollama作为last保底)"""
        available = []
        ollama_available = self._check_ollama_available()

        for provider, model in self.FALLBACK_CHAIN:
            if provider == "local":
                continue
            if self._api_keys.get(provider):
                available.append((provider, model))

        if ollama_available:
            ollama_models = self.list_ollama_models()
            if ollama_models:
                for model_name in ollama_models:
                    available.append(("local", model_name))
            else:
                available.append(("local", "llama-2"))

        return available

    def generate(
        self,
        prompt: str,
        system: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 2000,
    ) -> dict:
        """generate文本"""
        self._usage["requests"] += 1

        if self.enable_fallback:
            return self._call_with_fallback(self._generate_internal, prompt, system, temperature, max_tokens)
        return self._generate_internal(prompt, system, temperature, max_tokens)

    def _generate_internal(
        self,
        prompt: str,
        system: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 2000,
    ) -> dict:
        """内部generate实现"""
        if self.provider == "openai":
            return self._generate_openai(prompt, system, temperature, max_tokens)
        elif self.provider == "gemini":
            return self._generate_gemini(prompt, system, temperature, max_tokens)
        elif self.provider == "anthropic":
            return self._generate_anthropic(prompt, system, temperature, max_tokens)
        elif self.provider == "local":
            return self._generate_local(prompt, system, temperature, max_tokens)

        return self._generate_mock(prompt, system, temperature, max_tokens)

    def _generate_openai(self, prompt: str, system: str | None, temperature: float, max_tokens: int) -> dict:
        """OpenAI generate"""
        if not self._providers.get("openai") or not self.api_key:
            raise Exception("OpenAI not configured")

        client = self._providers["openai"]
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        response = client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        content = response.choices[0].message.content or ""
        usage = response.usage

        self._usage["total_tokens"] += usage.total_tokens
        return {
            "text": content,
            "model": self.model,
            "provider": self.provider,
            "usage": {
                "prompt_tokens": usage.prompt_tokens,
                "completion_tokens": usage.completion_tokens,
                "total_tokens": usage.total_tokens,
            },
        }

    def _generate_gemini(self, prompt: str, system: str | None, temperature: float, max_tokens: int) -> dict:
        """Gemini generate"""
        if not self._providers.get("gemini") or not self.api_key:
            raise Exception("Gemini not configured")

        genai = self._providers["gemini"]
        genai.configure(api_key=self.api_key)

        model = genai.GenerativeModel(self.model)
        full_prompt = (system + "\n\n" if system else "") + prompt

        response = model.generate_content(
            full_prompt,
            generation_config={
                "temperature": temperature,
                "max_output_tokens": max_tokens,
            },
        )

        content = response.text or ""
        prompt_tokens = len(prompt.split())
        completion_tokens = len(content.split())

        self._usage["total_tokens"] += prompt_tokens + completion_tokens
        return {
            "text": content,
            "model": self.model,
            "provider": self.provider,
            "usage": {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": prompt_tokens + completion_tokens,
            },
        }

    def _generate_anthropic(self, prompt: str, system: str | None, temperature: float, max_tokens: int) -> dict:
        """Anthropic generate"""
        if not self._providers.get("anthropic") or not self.api_key:
            raise Exception("Anthropic not configured")

        client = self._providers["anthropic"]
        response = client.messages.create(
            model=self.model,
            system=system or "",
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=max_tokens,
        )

        content = response.content[0].text if response.content else ""
        usage = response.usage

        self._usage["total_tokens"] += usage.input_tokens + usage.output_tokens
        return {
            "text": content,
            "model": self.model,
            "provider": self.provider,
            "usage": {
                "prompt_tokens": usage.input_tokens,
                "completion_tokens": usage.output_tokens,
                "total_tokens": usage.input_tokens + usage.output_tokens,
            },
        }

    def _generate_local(self, prompt: str, system: str | None, temperature: float, max_tokens: int) -> dict:
        """local模型generate(Ollama)"""
        if not self._check_ollama_available():
            raise Exception("Ollama 服务not可, 请ensureinstalledrun: `ollama serve`")

        import openai
        local_client = openai.OpenAI(api_key="ollama", base_url=self.api_base + "/v1")

        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        response = local_client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        content = response.choices[0].message.content or ""
        usage = response.usage

        self._usage["total_tokens"] += usage.total_tokens
        return {
            "text": content,
            "model": self.model,
            "provider": self.provider,
            "usage": {
                "prompt_tokens": usage.prompt_tokens,
                "completion_tokens": usage.completion_tokens,
                "total_tokens": usage.total_tokens,
            },
        }

    def _get_ollama_url(self) -> str:
        """get Ollama 服务地址(priority环境variable, configuration)"""
        return os.environ.get("OLLAMA_HOST", self.PROVIDERS["local"]["api_base"])

    def _check_ollama_available(self) -> bool:
        """check Ollama 服务可(独立于currentprovider)"""
        import urllib.request
        import urllib.error
        try:
            url = self._get_ollama_url() + "/api/tags"
            req = urllib.request.Request(url, method="GET")
            with urllib.request.urlopen(req, timeout=3):
                return True
        except (urllib.error.URLError, urllib.error.HTTPError, ConnectionRefusedError, TimeoutError):
            return False

    def list_ollama_models(self) -> list[str]:
        """listlocal Ollama 可模型(独立于currentprovider)"""
        import urllib.request
        import json
        try:
            url = self._get_ollama_url() + "/api/tags"
            req = urllib.request.Request(url, method="GET")
            with urllib.request.urlopen(req, timeout=3) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return [model["name"] for model in data.get("models", [])]
        except Exception:
            return []

    def _generate_mock(self, prompt: str, system: str | None, temperature: float, max_tokens: int) -> dict:
        """API密钥时的fallbackgenerate"""
        text = f"""[AIgeneratenot可] 需要configurationAPI密钥才能useAIfeature. 

提示: use以下方式configurationAPI密钥:
1. 环境variable: export SITECREAT_API_KEY=your_key
2. config file: siteconfigurationsettings api_key
3. command行: --api-key 参

currentprovider: {self.provider}
current模型: {self.model}

需uselocal模型, 请ensureOllamainstalledrun:
  ollama run llama2

需use线服务, 请configuration相应的API密钥:
  OpenAI: https://platform.openai.com/api-keys
  Google Gemini: https://ai.google.dev/
  Anthropic: https://console.anthropic.com/

输入提示摘要: {prompt[:100]}..."""

        prompt_tokens = len(prompt.split())
        completion_tokens = len(text.split())

        self._usage["total_tokens"] += prompt_tokens + completion_tokens
        return {
            "text": text,
            "model": self.model,
            "provider": self.provider,
            "usage": {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": prompt_tokens + completion_tokens,
            },
            "_warning": "AIgeneratenot可, 需要configurationAPI密钥",
        }

    def chat(self, messages: list[dict], temperature: float = 0.7, max_tokens: int = 2000) -> dict:
        """聊天对话"""
        self._usage["requests"] += 1

        if self.enable_fallback:
            return self._call_with_fallback(self._chat_internal, messages, temperature, max_tokens)
        return self._chat_internal(messages, temperature, max_tokens)

    def _chat_internal(self, messages: list[dict], temperature: float, max_tokens: int) -> dict:
        """内部聊天实现"""
        if self.provider == "openai" and self._providers.get("openai") and self.api_key:
            response = self._providers["openai"].chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return {
                "message": {"role": "assistant", "content": response.choices[0].message.content or ""},
                "model": self.model,
                "usage": {"total_tokens": response.usage.total_tokens},
            }
        elif self.provider == "gemini" and self._providers.get("gemini") and self.api_key:
            genai = self._providers["gemini"]
            genai.configure(api_key=self.api_key)
            model = genai.GenerativeModel(self.model)
            prompt = "\n".join(f"{m['role']}: {m['content']}" for m in messages)
            response = model.generate_content(prompt)
            return {
                "message": {"role": "assistant", "content": response.text or ""},
                "model": self.model,
                "usage": {"total_tokens": len(prompt.split()) + len((response.text or "").split())},
            }
        elif self.provider == "anthropic" and self._providers.get("anthropic") and self.api_key:
            client = self._providers["anthropic"]
            response = client.messages.create(
                model=self.model,
                system=messages[0]["content"] if messages[0]["role"] == "system" else "",
                messages=[m for m in messages if m["role"] != "system"],
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return {
                "message": {"role": "assistant", "content": response.content[0].text if response.content else ""},
                "model": self.model,
                "usage": {"total_tokens": response.usage.input_tokens + response.usage.output_tokens},
            }
        return {
            "message": {"role": "assistant", "content": "[AI聊天not可] 需要configurationAPI密钥. 请settings SITECREAT_API_KEY 环境variableconfig filesettings api_key. "},
            "model": self.model,
            "usage": {"total_tokens": 0},
            "_warning": "AI聊天not可, 需要configurationAPI密钥",
        }

    def stream(self, prompt: str, **kwargs) -> str:
        """流式generate"""
        result = self.generate(prompt, **kwargs)
        for chunk in result["text"].split():
            yield chunk + " "

    def generate_blog_post(
        self,
        topic: str,
        keywords: list[str] | None = None,
        tone: str = "professional",
        length: str = "medium",
        language: str = "en",
    ) -> dict:
        """generateblog文章"""
        lengths = {"short": 500, "medium": 1500, "long": 3000}
        max_tokens = lengths.get(length, 1500)

        prompt = f"Write a {tone} blog post about {topic}"
        if keywords:
            prompt += f" using these keywords: {', '.join(keywords)}"
        prompt += f" in {language} language. Length: {length} ({max_tokens} words)."

        result = self.generate(prompt, system="You are a professional content writer.", max_tokens=max_tokens)

        return {
            "title": f"About {topic}",
            "content": result["text"],
            "keywords": keywords or [],
            "tone": tone,
            "language": language,
            "word_count": len(result["text"].split()),
            "model": result["model"],
        }

    def generate_product_description(
        self,
        product_name: str,
        features: list[str],
        target_audience: str = "general",
        language: str = "en",
    ) -> dict:
        """generateproductdescription"""
        prompt = f"Write a compelling product description for {product_name}. Features: {', '.join(features)}. Target audience: {target_audience}."
        result = self.generate(prompt, system="You are a professional copywriter.")

        return {
            "product_name": product_name,
            "description": result["text"],
            "features": features,
            "language": language,
        }

    def translate(self, text: str, source_lang: str, target_lang: str) -> dict:
        """translation"""
        prompt = f"Translate from {source_lang} to {target_lang}: {text}"
        result = self.generate(prompt, system="You are a professional translator.")

        return {
            "source": text,
            "translation": result["text"],
            "source_lang": source_lang,
            "target_lang": target_lang,
        }

    def optimize_seo(self, content: str, keywords: list[str]) -> dict:
        """SEO optimize"""
        prompt = f"Optimize this content for SEO with keywords: {', '.join(keywords)}\n\nContent: {content}"
        result = self.generate(prompt, system="You are an SEO expert.")

        return {
            "optimized_content": result["text"],
            "keywords": keywords,
            "improvements": [
                "add了keywordstitle",
                "optimize了 meta description",
                "add了内部链接",
            ],
        }

    def usage(self) -> dict:
        """getusestatistics"""
        return {
            "provider": self.provider,
            "model": self.model,
            "total_tokens": self._usage["total_tokens"],
            "total_requests": self._usage["requests"],
            "estimated_cost": self._estimate_cost(),
        }

    def _estimate_cost(self) -> float:
        """估算成本"""
        rates = {
            "gpt-4": 0.03,
            "gpt-4-turbo": 0.01,
            "gpt-3.5-turbo": 0.002,
            "gemini-1.5-pro": 0.007,
            "gemini-1.5-flash": 0.00075,
            "gemini-1.0-pro": 0.0015,
            "claude-3-opus": 0.015,
            "claude-3-sonnet": 0.003,
            "claude-3-haiku": 0.00075,
        }
        rate = rates.get(self.model, 0.01)
        return round(self._usage["total_tokens"] * rate / 1000, 4)

    def list_models(self) -> list[str]:
        """list可模型"""
        return self.PROVIDERS.get(self.provider, {}).get("models", [])

    def switch_model(self, model: str) -> dict:
        """switch模型"""
        self.model = model
        return {"provider": self.provider, "model": model}

    def switch_provider(self, provider: str, api_key: str | None = None) -> dict:
        """switchprovider(autouse对应provider的API密钥)"""
        self.provider = provider
        self.api_key = api_key or self._api_keys.get(provider)

        api_base = self.PROVIDERS.get(provider, {}).get("api_base", "")
        if provider == "local":
            self.api_base = os.environ.get("OLLAMA_HOST", api_base)
        else:
            self.api_base = api_base

        if provider != "local":
            self.model = self.PROVIDERS.get(provider, {}).get("models", [""])[0]
        return {"provider": provider, "model": self.model, "api_base": self.api_base}

    def list_providers(self) -> list[dict]:
        """listallprovider"""
        return [
            {"name": name, "models": info["models"], "api_base": info["api_base"]}
            for name, info in self.PROVIDERS.items()
        ]

    def get_fallback_chain(self) -> list[tuple[str, str]]:
        """get回退链"""
        return self.FALLBACK_CHAIN
