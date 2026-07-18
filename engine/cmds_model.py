"""engine/cmds_model.py — model command group

AI model management: List available models, test model calls, check Ollama status
"""

from __future__ import annotations

import click
import os

from .cmds_base import emit, make_group, require_site
from .ai.ai_client import AIClient


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "model", "AI model management")

    @group.command(name="list", help="List all available AI models")
    @click.option("--local/--no-local", default=True, help="Show local Ollama models")
    @click.pass_obj
    def list_(ctx, local):
        require_site(ctx)

        client = _get_client(ctx)
        providers = client.list_providers()

        result = {
            "providers": [],
            "local_models": [],
            "total_providers": len(providers),
        }

        for provider in providers:
            result["providers"].append({
                "name": provider["name"],
                "models": provider["models"],
                "api_base": provider["api_base"],
            })

        if local:
            ollama_models = client.list_ollama_models()
            result["local_models"] = ollama_models
            result["ollama_available"] = len(ollama_models) > 0

        emit(ctx, result)

    @group.command(name="test", help="Test AI model calls")
    @click.option("--prompt", required=True)
    @click.option("--provider")
    @click.option("--model")
    @click.pass_obj
    def test(ctx, prompt, provider, model):
        require_site(ctx)

        client = _get_client(ctx)
        if provider:
            client.switch_provider(provider)
        if model:
            client.switch_model(model)

        try:
            result = client.generate(prompt, max_tokens=100)
            emit(ctx, {
                "success": True,
                "provider": result["provider"],
                "model": result["model"],
                "response": result["text"][:500],
                "usage": result["usage"],
            })
        except Exception as e:
            emit(ctx, {
                "success": False,
                "provider": client.provider,
                "model": client.model,
                "error": str(e),
            })

    @group.command(name="ollama-status", help="Check Ollama service status")
    @click.pass_obj
    def ollama_status(ctx):
        require_site(ctx)

        client = _get_client(ctx)
        available = client._check_ollama_available()
        models = client.list_ollama_models()

        emit(ctx, {
            "available": available,
            "models": models,
            "model_count": len(models),
            "api_base": client._get_ollama_url(),
            "recommendation": _get_ollama_recommendation(available, models),
        })

    @group.command(name="fallback-chain", help="View fallback chain configuration")
    @click.pass_obj
    def fallback_chain(ctx):
        require_site(ctx)

        client = _get_client(ctx)
        chain = client.get_fallback_chain()
        available = client._get_available_providers()

        emit(ctx, {
            "fallback_chain": chain,
            "available_providers": available,
            "current_provider": client.provider,
            "current_model": client.model,
        })

    @group.command(name="select", help="Select AI model")
    @click.option("--provider", type=click.Choice(["openai", "gemini", "anthropic", "local"]), required=True)
    @click.option("--model", help="Model name")
    @click.pass_obj
    def select(ctx, provider, model):
        require_site(ctx)

        client = _get_client(ctx)
        client.switch_provider(provider)
        if model:
            client.switch_model(model)

        emit(ctx, {
            "provider": client.provider,
            "model": client.model,
            "api_base": client.api_base,
            "success": True,
        })


def _get_client(ctx) -> AIClient:
    """Get configured AI client"""
    api_key = os.environ.get("SITECREAT_API_KEY") or os.environ.get("OPENAI_API_KEY")
    provider = os.environ.get("SITECREAT_PROVIDER", "openai")
    model = os.environ.get("SITECREAT_MODEL")

    return AIClient(
        provider=provider,
        api_key=api_key,
        model=model,
        enable_fallback=True,
    )


def _get_ollama_recommendation(available: bool, models: list) -> str:
    """Get Ollama usage recommendation"""
    if not available:
        return "Ollama service not running. Please execute: ollama serve"
    if not models:
        return "Ollama running but no models. Please execute: ollama pull llama2"
    if "llama2" in [m.split(":")[0] for m in models]:
        return "Ollama configured, can be used as AI fallback"
    return f"Ollama running, {len(models)} models installed"