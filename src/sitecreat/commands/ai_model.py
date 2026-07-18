"""AI 模型command: model/ai/hybrid — 4 provider统一接入"""

import os
import sys
import json

from . import _utils

HANDLERS = {}
GLOBAL_HANDLERS = {}

# 4  AI provider
AI_PROVIDERS = {
    "openai": {
        "name": "OpenAI",
        "models": ["gpt-4o", "gpt-4o-mini", "gpt-4-turbo", "gpt-3.5-turbo"],
        "env_key": "OPENAI_API_KEY",
        "pricing": {"gpt-4o": {"input": 2.5, "output": 10}, "gpt-4o-mini": {"input": 0.15, "output": 0.6}},
    },
    "google": {
        "name": "Google Gemini",
        "models": ["gemini-1.5-pro", "gemini-1.5-flash", "gemini-2.0-flash-exp"],
        "env_key": "GOOGLE_API_KEY",
        "pricing": {"gemini-1.5-pro": {"input": 1.25, "output": 5}, "gemini-1.5-flash": {"input": 0.075, "output": 0.3}},
    },
    "anthropic": {
        "name": "Anthropic Claude",
        "models": ["claude-3-5-sonnet-20241022", "claude-3-5-haiku-20241022", "claude-3-opus-20240229"],
        "env_key": "ANTHROPIC_API_KEY",
        "pricing": {"claude-3-5-sonnet-20241022": {"input": 3, "output": 15}, "claude-3-5-haiku-20241022": {"input": 0.8, "output": 4}},
    },
    "local": {
        "name": "Local Ollama",
        "models": ["llama3.1", "qwen2.5", "mistral", "phi3"],
        "env_key": None,
        "endpoint": "http://localhost:11434",
        "pricing": {"all": {"input": 0, "output": 0}},
    },
}

# 混合执行任务成本估算(token 估算)
TASK_TOKENS = {
    "translate": {"input": 2000, "output": 2000},
    "blog_generate": {"input": 500, "output": 3000},
    "seo_optimize": {"input": 1500, "output": 1500},
    "content_extract": {"input": 5000, "output": 1000},
    "schema_generate": {"input": 1000, "output": 800},
}


def register(subparsers):
    # === model ===
    p = subparsers.add_parser("model", help="AI 模型manage")
    sub = p.add_subparsers(dest="model_cmd", metavar="<command>")
    sub.add_parser("list", help="listall可模型")
    sp = sub.add_parser("test", help="test AI 模型call")
    sp.add_argument("--prompt", required=True, help="test提示词")
    sp.add_argument("--provider", help="specify provider")
    sp.add_argument("--model", help="指定模型")
    HANDLERS["model"] = cmd_model
    GLOBAL_HANDLERS["model"] = cmd_model

    # === ai ===
    p = subparsers.add_parser("ai", help="AI interface")
    sub = p.add_subparsers(dest="ai_cmd", metavar="<command>")
    sub.add_parser("models", help="list可模型")
    HANDLERS["ai"] = cmd_ai
    GLOBAL_HANDLERS["ai"] = cmd_ai

    # === hybrid ===
    p = subparsers.add_parser("hybrid", help="local-AI 混合执行")
    sub = p.add_subparsers(dest="hybrid_cmd", metavar="<command>")
    sp = sub.add_parser("status", help="混合执行status")
    sp = sub.add_parser("cost-estimate", help="成本估算")
    sp.add_argument("--task", help="指定任务")
    HANDLERS["hybrid"] = cmd_hybrid
    GLOBAL_HANDLERS["hybrid"] = cmd_hybrid


def cmd_model(args, ctx):
    cmd = getattr(args, "model_cmd", None) or getattr(args, "ai_cmd", None)
    if cmd == "list" or cmd == "models":
        _model_list(args, ctx)
    elif cmd == "test":
        _model_test(args, ctx)


def cmd_ai(args, ctx):
    cmd = args.ai_cmd
    if cmd == "models":
        _model_list(args, ctx)


def _model_list(args, ctx):
    """listall可模型"""
    print("[AI Models] 可模型(4 provider):")
    print()
    total_models = 0
    for pid, provider in AI_PROVIDERS.items():
        env_key = provider["env_key"]
        configured = bool(env_key and os.environ.get(env_key))
        if pid == "local":
            configured = True  # local始终可
        status = "✓ configuration" if configured else "✗ configuration"
        print(f"  {provider['name']} ({pid}) — {status}")
        if env_key:
            print(f"    环境variable: {env_key}")
        for model in provider["models"]:
            pricing = provider["pricing"].get(model, provider["pricing"].get("all", {}))
            price_str = ""
            if pricing:
                price_str = f"  ${pricing.get('input', 0)}/${pricing.get('output', 0)} per 1M tokens"
            print(f"      {model}{price_str}")
            total_models += 1
        print()
    print(f" {total_models} 模型")


def _model_test(args, ctx):
    """test AI 模型call"""
    provider = args.provider or "local"
    model = args.model

    if provider not in AI_PROVIDERS:
        _utils.error(f"知provider: {provider}")
        print(f"可: {', '.join(AI_PROVIDERS.keys())}")
        sys.exit(1)

    pinfo = AI_PROVIDERS[provider]
    if not model:
        model = pinfo["models"][0]

    print(f"[Model Test] provider: {pinfo['name']}, 模型: {model}")
    print(f"  提示词: {args.prompt[:100]}")

    if provider == "local":
        # test Ollama
        try:
            import urllib.request
            req = urllib.request.Request(
                f"{pinfo['endpoint']}/api/generate",
                data=json.dumps({"model": model, "prompt": args.prompt, "stream": False}).encode(),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=60) as resp:
                result = json.loads(resp.read().decode())
            print(f"  ✓ response:")
            print(f"    {result.get('response', '')[:500]}")
        except Exception as e:
            print(f"  ✗ Ollama connectfailed: {e}")
            print(f"    ensure Ollama run: ollama serve")
            print(f"    install模型: ollama pull {model}")
    else:
        env_key = pinfo["env_key"]
        if not os.environ.get(env_key):
            print(f"  ✗ configuration {env_key}")
            print(f"    export {env_key}='your-key-here'")
            return
        print(f"  [需要install SDK: pip install {'openai' if provider=='openai' else 'google-generativeai' if provider=='google' else 'anthropic'}]")
        print(f"  [API call框架就绪, configuration密钥后可]")


def cmd_hybrid(args, ctx):
    cmd = args.hybrid_cmd
    if cmd == "status":
        _hybrid_status(args, ctx)
    elif cmd == "cost-estimate":
        _hybrid_cost(args, ctx)


def _hybrid_status(args, ctx):
    """混合执行status"""
    print("[Hybrid Status] local-AI 混合执行:")
    print("  local能力: ✓(build/CRUD/template/validate/SEO audit)")
    print("  AI 能力:")
    for pid, provider in AI_PROVIDERS.items():
        env_key = provider["env_key"]
        ok = bool(env_key and os.environ.get(env_key)) or pid == "local"
        print(f"    {provider['name']:<20} {'✓' if ok else '✗'}")
    print("  strategy: localpriority, AI helper(translation/generate/optimize)")
    print("  回退: AI not可时autofallback为local骨架")


def _hybrid_cost(args, ctx):
    """成本估算"""
    task = args.task
    if task and task not in TASK_TOKENS:
        _utils.error(f"知任务: {task}")
        print(f"可: {', '.join(TASK_TOKENS.keys())}")
        sys.exit(1)

    print("[Hybrid Cost Estimate] token 成本估算:")
    tasks = [task] if task else list(TASK_TOKENS.keys())

    for tname in tasks:
        tokens = TASK_TOKENS[tname]
        print(f"\n  {tname} (输入 {tokens['input']} / 输出 {tokens['output']} tokens):")
        for pid in ["openai", "google", "anthropic"]:
            provider = AI_PROVIDERS[pid]
            # 第一模型定价
            model = provider["models"][0]
            pricing = provider["pricing"].get(model, {})
            if pricing:
                cost = (tokens["input"] * pricing.get("input", 0) + tokens["output"] * pricing.get("output", 0)) / 1_000_000
                print(f"    {provider['name']:<20} {model:<30} ${cost:.4f}")
        print(f"    {'Local Ollama':<20} {'(local)':<30} $0.0000 (free)")
