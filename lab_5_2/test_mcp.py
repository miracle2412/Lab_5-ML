
"""
Laboratory Work No. 5.2

Integration tests for the AI Marketing Assistant.
All tool calls are executed through the MCP protocol.
"""

import asyncio

import pytest

from mcp_client import (
    connect_to_server,
    discover_tools,
    execute_tool
)


EXPECTED_TOOLS = {
    "search_customers",
    "get_customer_details",
    "list_campaigns",
    "get_campaign_statistics",
    "compare_campaigns",
    "get_top_segments",
    "add_customer",
    "create_campaign"
}


# ==================================================
# Test Helpers
# ==================================================


def call_tool(name, arguments=None):
    """
    Execute an MCP tool within an asynchronous session.

    Handle expected tool execution errors before
    closing the MCP transport and client session.
    """

    async def run():

        result = None
        tool_error = None

        async with connect_to_server() as session:

            try:

                result = await execute_tool(
                    session,
                    name,
                    arguments
                )

            except RuntimeError as error:

                tool_error = error

        # Raise the original tool execution error
        # after the asynchronous session is closed.
        if tool_error is not None:

            raise tool_error

        return result

    return asyncio.run(run())


# ==================================================
# Test 1. Tool Discovery
# ==================================================

def test_tool_discovery():

    async def run():

        async with connect_to_server() as session:

            tools = await discover_tools(session)

            names = {
                tool["name"]
                for tool in tools
            }

            assert names == EXPECTED_TOOLS

    asyncio.run(run())


# ==================================================
# Test 2. Campaign Listing
# ==================================================

def test_list_campaigns():

    result = call_tool("list_campaigns")

    names = {
        campaign["name"]
        for campaign in result["campaigns"]
    }

    assert {
        "No E-Mail",
        "Mens E-Mail",
        "Womens E-Mail"
    }.issubset(names)


# ==================================================
# Test 3. Customer Search
# ==================================================

def test_search_customers():

    result = call_tool(
        "search_customers",
        {
            "min_history": 500,
            "channel": "Web",
            "limit": 5
        }
    )

    assert len(result["customers"]) == 5

    assert all(
        customer["history"] >= 500
        and customer["channel"] == "Web"
        for customer in result["customers"]
    )


# ==================================================
# Test 4. Customer Details
# ==================================================

def test_customer_details():

    result = call_tool(
        "get_customer_details",
        {"customer_id": 1}
    )

    assert result["found"] is True
    assert result["customer"]["customer_id"] == 1
    assert len(result["campaign_history"]) >= 1


# ==================================================
# Test 5. Unknown Customer
# ==================================================

def test_unknown_customer():

    result = call_tool(
        "get_customer_details",
        {"customer_id": -1}
    )

    assert result["found"] is False


# ==================================================
# Tests 6-8. Campaign Statistics
# ==================================================

@pytest.mark.parametrize(
    "campaign_id,expected_rate",
    [
        (1, 10.62),
        (2, 18.28),
        (3, 15.14)
    ]
)
def test_campaign_statistics(
    campaign_id,
    expected_rate
):

    result = call_tool(
        "get_campaign_statistics",
        {"campaign_id": campaign_id}
    )

    assert result["found"] is True
    assert result["customers"] > 0

    assert result["visit_rate_pct"] == pytest.approx(
        expected_rate,
        abs=0.02
    )

    assert 0 <= result["conversion_rate_pct"] <= 100
    assert result["total_revenue_usd"] >= 0


# ==================================================
# Test 9. Campaign Comparison
# ==================================================

def test_campaign_comparison():

    result = call_tool(
        "compare_campaigns",
        {"sort_by": "visit_rate_pct"}
    )

    assert (
        result["best_email_campaign"]
        == "Mens E-Mail"
    )

    control = next(
        campaign
        for campaign in result["campaigns"]
        if campaign["campaign"]["is_control"]
    )

    assert control["visit_lift_pp"] == pytest.approx(0)


# ==================================================
# Test 10. Segment Analytics
# ==================================================

def test_segment_analytics():

    result = call_tool(
        "get_top_segments",
        {"group_by": "channel"}
    )

    assert len(result["segments"]) == 3

    rates = [
        segment["visit_rate_pct"]
        for segment in result["segments"]
    ]

    assert rates == sorted(
        rates,
        reverse=True
    )


# ==================================================
# Tests 11-13. Input Validation
# ==================================================

@pytest.mark.parametrize(
    "arguments",
    [
        {"limit": 0},
        {"limit": 1000},
        {"min_history": -100}
    ]
)
def test_invalid_search_arguments(arguments):

    with pytest.raises(RuntimeError):

        call_tool(
            "search_customers",
            arguments
        )


# ==================================================
# Test 14. Unknown Campaign
# ==================================================

def test_unknown_campaign():

    result = call_tool(
        "get_campaign_statistics",
        {"campaign_id": -1}
    )

    assert result["found"] is False


# ==================================================
# Test 15. Invalid Segment Type
# ==================================================

def test_invalid_segment_type():

    with pytest.raises(RuntimeError):

        call_tool(
            "get_top_segments",
            {"group_by": "invalid_field"}
        )


# ==================================================
# Test 16. Invalid Customer Creation
# ==================================================

def test_invalid_customer_creation():

    with pytest.raises(RuntimeError):

        call_tool(
            "add_customer",
            {
                "recency": -1,
                "history": 250,
                "mens": True,
                "womens": False,
                "zip_code": "Urban",
                "newbie": False,
                "channel": "Web"
            }
        )


# ==================================================
# Test 17. Invalid Campaign Creation
# ==================================================

def test_invalid_campaign_creation():

    with pytest.raises(RuntimeError):

        call_tool(
            "create_campaign",
            {
                "name": "",
                "description": "Invalid test campaign"
            }
        )
