
"""
Laboratory Work No. 5.2
Local Language Model Diagnostics

Evaluates Ollama connectivity, text generation,
inference performance, and native tool calling.
"""

import os
import json
import time
from pathlib import Path

import httpx


# ==================================================
# Configuration
# ==================================================

BASE_URL = os.getenv(
    "LLM_BASE_URL",
    "http://ollama:11434"
).rstrip("/")

MODEL = os.getenv(
    "LLM_MODEL",
    "qwen2.5:3b"
)

RESULTS_DIR = Path(__file__).resolve().parent / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


# ==================================================
# Language model request
# ==================================================

def chat(client, messages, tools=None):

    payload = {
        "model": MODEL,
        "messages": messages,
        "stream": False,
        "keep_alive": "5m",
        "options": {
            "temperature": 0,
            "num_ctx": 2048,
            "num_predict": 128,
            "num_thread": 2
        }
    }

    if tools is not None:
        payload["tools"] = tools

    start = time.perf_counter()

    response = client.post(
        f"{BASE_URL}/api/chat",
        json=payload
    )

    response.raise_for_status()

    elapsed = time.perf_counter() - start

    return response.json(), elapsed


# ==================================================
# Diagnostic experiments
# ==================================================

def main():

    print("=" * 65)
    print("LANGUAGE MODEL DIAGNOSTICS")
    print("AI Marketing Assistant")
    print("=" * 65)

    report = {
        "model": MODEL,
        "runtime": "Ollama",
        "context_length": 2048,
        "max_generated_tokens": 128,
        "cpu_threads": 2,
        "api_available": False,
        "model_available": False,
        "text_generation": False,
        "tool_calling": False
    }

    with httpx.Client(timeout=300.0) as client:

        # Test 1. API connectivity

        response = client.get(
            f"{BASE_URL}/api/tags"
        )

        response.raise_for_status()

        report["api_available"] = True

        print("\n[PASS] Ollama API is available.")

        models = [
            model["name"]
            for model in response.json()["models"]
        ]

        print(f"Available models: {models}")

        report["model_available"] = MODEL in models

        if not report["model_available"]:
            raise RuntimeError(
                f"Model not found: {MODEL}"
            )

        print("[PASS] Required model is installed.")

        # Runtime version

        version_response = client.get(
            f"{BASE_URL}/api/version"
        )

        version_response.raise_for_status()

        report["ollama_version"] = (
            version_response.json()["version"]
        )

        print(
            f"Ollama version: "
            f"{report['ollama_version']}"
        )

        # Test 2. Text generation

        print("\nTEXT GENERATION TEST")
        print("-" * 65)
        print("Generating response...", flush=True)

        response, elapsed = chat(
            client,
            [
                {
                    "role": "system",
                    "content": (
                        "You are a concise marketing "
                        "analytics assistant."
                    )
                },
                {
                    "role": "user",
                    "content": (
                        "Explain the difference between "
                        "website visit rate and purchase "
                        "conversion rate in two short sentences."
                    )
                }
            ]
        )

        answer = response["message"]["content"]

        print(f"\n{answer}")

        report["text_generation"] = bool(
            answer.strip()
        )

        report["generated_text"] = answer

        report["generation_time_seconds"] = elapsed

        token_count = response.get("eval_count", 0)

        evaluation_duration = (
            response.get("eval_duration", 0) / 1e9
        )

        tokens_per_second = (
            token_count / evaluation_duration
            if evaluation_duration > 0
            else None
        )

        report["generated_tokens"] = token_count

        report["tokens_per_second"] = tokens_per_second

        report["model_load_time_seconds"] = (
            response.get("load_duration", 0) / 1e9
        )

        print(f"\nResponse time: {elapsed:.2f} s")
        print(f"Generated tokens: {token_count}")

        if tokens_per_second is not None:

            print(
                f"Generation speed: "
                f"{tokens_per_second:.2f} tokens/s"
            )

        # Test 3. Native tool calling

        print("\nTOOL CALLING TEST")
        print("-" * 65)
        print("Selecting a tool...", flush=True)

        tools = [
            {
                "type": "function",
                "function": {
                    "name": "get_campaign_statistics",
                    "description": (
                        "Retrieve observed statistics "
                        "for a marketing campaign."
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "campaign_id": {
                                "type": "integer",
                                "description": (
                                    "Unique campaign identifier"
                                )
                            }
                        },
                        "required": ["campaign_id"]
                    }
                }
            }
        ]

        response, elapsed = chat(
            client,
            [
                {
                    "role": "system",
                    "content": (
                        "Use the available tool to retrieve "
                        "real campaign statistics. "
                        "Do not invent numerical results."
                    )
                },
                {
                    "role": "user",
                    "content": (
                        "Get the statistics for campaign ID 2."
                    )
                }
            ],
            tools=tools
        )

        tool_calls = (
            response["message"].get("tool_calls", [])
            or []
        )

        print(
            json.dumps(
                tool_calls,
                indent=4,
                ensure_ascii=False
            )
        )

        valid_call = any(
            call.get("function", {}).get("name")
            == "get_campaign_statistics"
            and call.get("function", {}).get(
                "arguments", {}
            ).get("campaign_id") == 2
            for call in tool_calls
        )

        report["tool_calling"] = valid_call
        report["tool_calls"] = tool_calls
        report["tool_response_time_seconds"] = elapsed

        print(f"\nTool selection time: {elapsed:.2f} s")

        if valid_call:

            print("[PASS] Valid tool call generated.")

        else:

            print("[FAIL] Expected tool call not generated.")

            print(
                response["message"].get("content", "")
            )

    # ==================================================
    # Save experimental results
    # ==================================================

    output_path = RESULTS_DIR / "llm_diagnostics.json"

    with open(output_path, "w", encoding="utf-8") as file:

        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\n" + "=" * 65)
    print("DIAGNOSTICS SUMMARY")
    print("=" * 65)

    checks = [
        "api_available",
        "model_available",
        "text_generation",
        "tool_calling"
    ]

    for key in checks:

        status = "PASS" if report[key] else "FAIL"

        print(f"{key:25s}: {status}")

    print(f"\nReport saved: {output_path}")

    if not all(report[key] for key in checks):

        raise SystemExit(1)

    print("=" * 65)
    print("LLM DIAGNOSTICS COMPLETED SUCCESSFULLY")
    print("=" * 65)


if __name__ == "__main__":

    main()
