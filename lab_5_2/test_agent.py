
"""
Laboratory Work No. 5.2

AI agent integration and write-operation
confirmation tests.
"""

import asyncio

import pytest

from agent import MarketingAgent


# ==========================================
# Test 1. Tool schema conversion
# ==========================================

def test_tool_conversion():

    tools = [
        {
            "name": "list_campaigns",
            "description": "List marketing campaigns.",
            "input_schema": {
                "type": "object",
                "properties": {}
            }
        }
    ]

    converted = MarketingAgent.convert_tools(tools)

    assert len(converted) == 1
    assert converted[0]["type"] == "function"

    assert (
        converted[0]["function"]["name"]
        == "list_campaigns"
    )

    assert (
        converted[0]["function"]["parameters"]
        == tools[0]["input_schema"]
    )


# ==========================================
# Test 2. Unconfirmed database modification
# ==========================================

def test_unconfirmed_write():

    agent = MarketingAgent()

    action = {
        "tool": "create_campaign",
        "arguments": {
            "name": "Safety Test Campaign",
            "description": "Unconfirmed test operation."
        }
    }

    result = asyncio.run(
        agent.execute_confirmed_action(
            action,
            confirmed=False
        )
    )

    assert result["status"] == "cancelled"


# ==========================================
# Test 3. Unsupported write operation
# ==========================================

def test_unsupported_write_tool():

    agent = MarketingAgent()

    action = {
        "tool": "delete_database",
        "arguments": {}
    }

    with pytest.raises(ValueError):

        asyncio.run(
            agent.execute_confirmed_action(
                action,
                confirmed=True
            )
        )


# ==========================================
# Test 4. Agent confirmation requirement
# ==========================================

def test_agent_requires_confirmation(monkeypatch):

    agent = MarketingAgent()

    async def mock_llm(client, messages, tools):

        return {
            "role": "assistant",
            "content": "",
            "tool_calls": [
                {
                    "function": {
                        "name": "create_campaign",
                        "arguments": {
                            "name": "Safety Test Campaign",
                            "description": "Test campaign."
                        }
                    }
                }
            ]
        }

    async def forbidden_execution(*args, **kwargs):

        pytest.fail(
            "Write tool executed without confirmation."
        )

    monkeypatch.setattr(
        agent,
        "request_llm",
        mock_llm
    )

    monkeypatch.setattr(
        "agent.execute_tool",
        forbidden_execution
    )

    result = asyncio.run(
        agent.run("Create a new marketing campaign.")
    )

    assert result["status"] == "confirmation_required"

    assert (
        result["pending_action"]["tool"]
        == "create_campaign"
    )

    assert result["tool_calls"] == []


# ==========================================
# Test 5. Unknown tool protection
# ==========================================

def test_unknown_tool_protection(monkeypatch):

    agent = MarketingAgent()

    async def mock_llm(client, messages, tools):

        return {
            "role": "assistant",
            "content": "",
            "tool_calls": [
                {
                    "function": {
                        "name": "unknown_tool",
                        "arguments": {}
                    }
                }
            ]
        }

    monkeypatch.setattr(
        agent,
        "request_llm",
        mock_llm
    )

    result = asyncio.run(
        agent.run("Execute an unsupported operation.")
    )

    assert result["status"] == "failed"
    assert result["tool_calls"] == []
