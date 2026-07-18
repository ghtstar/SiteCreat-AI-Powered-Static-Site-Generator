"""engine/cmds_ai.py — ai command group

AI model management, health checks, cost statistics, and fallback chain management.
"""

from __future__ import annotations

from datetime import datetime

import click

from .ai.ai_client import AIClient
from .cmds_base import emit, make_group, require_site


def _get_client(ctx):
    return AIClient()


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "ai", "AI model management")

    @group.command(name="list-models", help="List all available models")
    @click.pass_obj
    def list_models(ctx):
        require_site(ctx)
        client = _get_client(ctx)
        available = client._get_available_providers()
        all_models = []
        for provider, models in client.PROVIDERS.items():
            for model in models.get("models", []):
                all_models.append({
                    "provider": provider,
                    "model": model,
                    "available": (provider, model) in available,
                })
        emit(ctx, {
            "models": all_models,
            "available": len(available),
            "total": len(all_models),
            "timestamp": datetime.now().isoformat(timespec="seconds"),
        })

    @group.command(name="test", help="Test model availability")
    @click.option("--model", required=True)
    @click.pass_obj
    def test(ctx, model):
        require_site(ctx)
        client = _get_client(ctx)
        for provider, models in client.PROVIDERS.items():
            if model in models.get("models", []):
                client.switch_provider(provider)
                client.switch_model(model)
                break
        try:
            result = client.generate("Hello, test message")
            status = "ok" if "_warning" not in result else "warning"
            emit(ctx, {
                "provider": client.provider,
                "model": client.model,
                "status": status,
                "response_length": len(result.get("text", "")),
                "timestamp": datetime.now().isoformat(timespec="seconds"),
            })
        except Exception as e:
            emit(ctx, {
                "provider": client.provider,
                "model": client.model,
                "status": "error",
                "error": str(e),
                "timestamp": datetime.now().isoformat(timespec="seconds"),
            })

    @group.command(name="health", help="All models health status")
    @click.pass_obj
    def health(ctx):
        require_site(ctx)
        import os
        import socket
        client = _get_client(ctx)
        results = []
        
        api_keys = {
            "openai": os.environ.get("OPENAI_API_KEY"),
            "gemini": os.environ.get("GOOGLE_API_KEY"),
            "anthropic": os.environ.get("ANTHROPIC_API_KEY"),
        }
        
        def check_ollama():
            try:
                with socket.create_connection(("localhost", 11434), timeout=2):
                    return True
            except Exception:
                return False
        
        ollama_available = check_ollama()
        
        for provider, config in client.PROVIDERS.items():
            for model in config.get("models", []):
                if provider in ("openai", "gemini", "anthropic"):
                    if api_keys.get(provider):
                        status = "configured"
                    else:
                        status = "api_key_missing"
                elif provider == "local":
                    status = "available" if ollama_available else "not_running"
                
                results.append({
                    "provider": provider,
                    "model": model,
                    "status": status,
                })
                if len(results) >= 5:
                    break
            if len(results) >= 5:
                break
        
        emit(ctx, {
            "health": results,
            "summary": {
                "configured": sum(1 for r in results if r["status"] == "configured"),
                "available": sum(1 for r in results if r["status"] == "available"),
                "api_key_missing": sum(1 for r in results if r["status"] == "api_key_missing"),
                "not_running": sum(1 for r in results if r["status"] == "not_running"),
            },
            "timestamp": datetime.now().isoformat(timespec="seconds"),
        })

    @group.command(name="cost", help="Usage and cost statistics")
    @click.option("--period")
    @click.option("--by-model", is_flag=True)
    @click.pass_obj
    def cost(ctx, period, by_model):
        require_site(ctx)
        client = _get_client(ctx)
        emit(ctx, {
            "period": period or "all_time",
            "by_model": by_model,
            "usage": client._usage,
            "estimate": {
                "total_cost_usd": 0,
                "requests": client._usage.get("requests", 0),
                "tokens": client._usage.get("total_tokens", 0),
            },
            "timestamp": datetime.now().isoformat(timespec="seconds"),
        })

    @group.command(name="budget", help="Set budget")
    @click.option("--set", "set_", nargs=2)
    @click.pass_obj
    def budget(ctx, set_):
        require_site(ctx)
        emit(ctx, {
            "action": "budget_set",
            "currency": set_[0] if set_ else "USD",
            "amount": float(set_[1]) if set_ else 0,
            "timestamp": datetime.now().isoformat(timespec="seconds"),
        })

    @group.command(name="fallback", help="Fallback chain")
    @click.option("--show", is_flag=True)
    @click.option("--set", "set_", nargs=2)
    @click.pass_obj
    def fallback(ctx, show, set_):
        require_site(ctx)
        client = _get_client(ctx)
        if show:
            emit(ctx, {
                "fallback_chain": client.FALLBACK_CHAIN,
                "current_provider": client.provider,
                "current_model": client.model,
                "available_providers": client._get_available_providers(),
                "timestamp": datetime.now().isoformat(timespec="seconds"),
            })
        elif set_:
            provider, model = set_
            client.switch_provider(provider)
            client.switch_model(model)
            emit(ctx, {
                "action": "fallback_set",
                "provider": provider,
                "model": model,
                "timestamp": datetime.now().isoformat(timespec="seconds"),
            })

    @group.command(name="provider", help="Provider management")
    @click.option("--add")
    @click.pass_obj
    def provider(ctx, add):
        require_site(ctx)
        client = _get_client(ctx)
        if add:
            provider_name = add
            if provider_name in client.PROVIDERS:
                client.switch_provider(provider_name)
                emit(ctx, {
                    "action": "provider_add",
                    "provider": provider_name,
                    "models": client.PROVIDERS.get(provider_name, {}).get("models", []),
                    "timestamp": datetime.now().isoformat(timespec="seconds"),
                })
            else:
                emit(ctx, {"error": f"Unknown provider: {provider_name}"})
        else:
            emit(ctx, {
                "providers": list(client.PROVIDERS.keys()),
                "current": client.provider,
                "timestamp": datetime.now().isoformat(timespec="seconds"),
            })

    @group.command(name="models", help="List available models (legacy API)")
    @click.pass_obj
    def models(ctx):
        require_site(ctx)
        client = _get_client(ctx)
        available = client._get_available_providers()
        all_models = []
        for provider, models_list in client.PROVIDERS.items():
            for model in models_list.get("models", []):
                all_models.append({
                    "provider": provider,
                    "model": model,
                    "available": (provider, model) in available,
                })
        emit(ctx, {
            "models": all_models,
            "available": len(available),
            "total": len(all_models),
            "timestamp": datetime.now().isoformat(timespec="seconds"),
        })
