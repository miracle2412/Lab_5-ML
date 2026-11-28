
"""
Laboratory Work No. 5.2
AI Marketing Assistant — MCP Server

Provides database-backed marketing analytics
and customer management tools through MCP.
"""

import math
from typing import Literal

from mcp.server.fastmcp import FastMCP

from sqlalchemy import (
    select,
    func,
    cast,
    Integer
)

from database import get_session

from models import (
    Customer,
    Campaign,
    CampaignResult
)


# ==================================================
# MCP Server Configuration
# ==================================================

mcp = FastMCP("AI Marketing Assistant")


# ==================================================
# Serialization Helpers
# ==================================================

def serialize_customer(customer):

    return {
        "customer_id": customer.customer_id,
        "recency": customer.recency,
        "history": customer.history,
        "mens": customer.mens,
        "womens": customer.womens,
        "zip_code": customer.zip_code,
        "newbie": customer.newbie,
        "channel": customer.channel
    }


def serialize_campaign(campaign):

    return {
        "campaign_id": campaign.campaign_id,
        "name": campaign.name,
        "description": campaign.description,
        "is_control": campaign.is_control
    }


def calculate_rate(numerator, denominator):

    if denominator == 0:
        return None

    return round(
        numerator / denominator * 100,
        4
    )


def calculate_average(total, count):

    if count == 0:
        return None

    return round(float(total) / count, 4)


# ==================================================
# Tool 1. Search Customers
# ==================================================

@mcp.tool()
def search_customers(
    min_history: float = 0,
    max_history: float | None = None,
    channel: Literal[
        "Web", "Phone", "Multichannel"
    ] | None = None,
    zip_code: Literal[
        "Urban", "Suburban", "Rural"
    ] | None = None,
    newbie: bool | None = None,
    limit: int = 10
) -> dict:
    """
    Search customers by historical spending,
    sales channel, geographic segment,
    and new customer status.

    Returns matching customer records ordered
    by historical spending.
    """

    if not 1 <= limit <= 100:
        raise ValueError("Limit must be between 1 and 100.")

    if not math.isfinite(min_history) or min_history < 0:
        raise ValueError("Invalid minimum history.")

    if max_history is not None:

        if (
            not math.isfinite(max_history)
            or max_history < min_history
        ):
            raise ValueError("Invalid maximum history.")

    conditions = [
        Customer.history >= min_history
    ]

    if max_history is not None:
        conditions.append(
            Customer.history <= max_history
        )

    if channel is not None:
        conditions.append(
            Customer.channel == channel
        )

    if zip_code is not None:
        conditions.append(
            Customer.zip_code == zip_code
        )

    if newbie is not None:
        conditions.append(
            Customer.newbie == newbie
        )

    with get_session() as session:

        total = session.scalar(
            select(func.count())
            .select_from(Customer)
            .where(*conditions)
        )

        customers = session.scalars(
            select(Customer)
            .where(*conditions)
            .order_by(
                Customer.history.desc(),
                Customer.customer_id
            )
            .limit(limit)
        ).all()

        return {
            "total_matches": total,
            "returned_customers": len(customers),
            "customers": [
                serialize_customer(customer)
                for customer in customers
            ]
        }


# ==================================================
# Tool 2. Customer Details
# ==================================================

@mcp.tool()
def get_customer_details(
    customer_id: int
) -> dict:
    """
    Retrieve customer characteristics and
    associated marketing campaign outcomes
    using a unique customer ID.
    """

    with get_session() as session:

        customer = session.get(
            Customer,
            customer_id
        )

        if customer is None:

            return {
                "found": False,
                "message": "Customer not found."
            }

        results = session.execute(
            select(CampaignResult, Campaign)
            .join(
                Campaign,
                CampaignResult.campaign_id
                == Campaign.campaign_id
            )
            .where(
                CampaignResult.customer_id
                == customer_id
            )
        ).all()

        campaign_history = []

        for result, campaign in results:

            campaign_history.append({
                "campaign": campaign.name,
                "visited": result.visited,
                "converted": result.converted,
                "revenue": float(result.revenue)
            })

        return {
            "found": True,
            "customer": serialize_customer(customer),
            "campaign_history": campaign_history
        }


# ==================================================
# Tool 3. List Campaigns
# ==================================================

@mcp.tool()
def list_campaigns() -> dict:
    """
    List all available marketing campaigns,
    including the experimental control group.
    """

    with get_session() as session:

        campaigns = session.scalars(
            select(Campaign)
            .order_by(Campaign.campaign_id)
        ).all()

        return {
            "total_campaigns": len(campaigns),
            "campaigns": [
                serialize_campaign(campaign)
                for campaign in campaigns
            ]
        }


# ==================================================
# Tool 4. Campaign Statistics
# ==================================================

@mcp.tool()
def get_campaign_statistics(
    campaign_id: int
) -> dict:
    """
    Calculate campaign performance metrics,
    including customer count, website visits,
    conversions, revenue, and average spending.
    """

    with get_session() as session:

        campaign = session.get(
            Campaign,
            campaign_id
        )

        if campaign is None:

            return {
                "found": False,
                "message": "Campaign not found."
            }

        count, visits, conversions, revenue = (
            session.execute(
                select(
                    func.count(
                        CampaignResult.result_id
                    ),
                    func.coalesce(
                        func.sum(
                            cast(
                                CampaignResult.visited,
                                Integer
                            )
                        ),
                        0
                    ),
                    func.coalesce(
                        func.sum(
                            cast(
                                CampaignResult.converted,
                                Integer
                            )
                        ),
                        0
                    ),
                    func.coalesce(
                        func.sum(CampaignResult.revenue),
                        0
                    )
                )
                .where(
                    CampaignResult.campaign_id
                    == campaign_id
                )
            ).one()
        )

        return {
            "found": True,
            "campaign": serialize_campaign(campaign),
            "customers": count,
            "website_visits": visits,
            "conversions": conversions,
            "visit_rate_pct": calculate_rate(
                visits, count
            ),
            "conversion_rate_pct": calculate_rate(
                conversions, count
            ),
            "total_revenue_usd": float(revenue),
            "average_spending_usd": calculate_average(
                revenue, count
            )
        }


# ==================================================
# Tool 5. Compare Campaigns
# ==================================================

@mcp.tool()
def compare_campaigns(
    sort_by: Literal[
        "visit_rate_pct",
        "conversion_rate_pct",
        "total_revenue_usd",
        "average_spending_usd"
    ] = "visit_rate_pct"
) -> dict:
    """
    Compare marketing campaigns by a selected
    performance metric.

    Includes descriptive differences in
    website visit rates relative to the
    experimental control group.
    """

    campaigns = list_campaigns()["campaigns"]

    statistics = [
        get_campaign_statistics(
            campaign["campaign_id"]
        )
        for campaign in campaigns
    ]

    control = next(
        (
            item for item in statistics
            if item["campaign"]["is_control"]
        ),
        None
    )

    control_rate = (
        control["visit_rate_pct"]
        if control else None
    )

    for item in statistics:

        rate = item["visit_rate_pct"]

        item["visit_lift_pp"] = (
            round(rate - control_rate, 4)
            if rate is not None
            and control_rate is not None
            else None
        )

    statistics.sort(
        key=lambda item: (
            item[sort_by] is not None,
            item[sort_by]
            if item[sort_by] is not None
            else 0
        ),
        reverse=True
    )

    eligible = [
        item for item in statistics
        if item["customers"] > 0
        and not item["campaign"]["is_control"]
    ]

    return {
        "ranking_metric": sort_by,
        "campaigns": statistics,
        "best_email_campaign": (
            eligible[0]["campaign"]["name"]
            if eligible else None
        )
    }


# ==================================================
# Tool 6. Customer Segment Analytics
# ==================================================

@mcp.tool()
def get_top_segments(
    group_by: Literal[
        "channel",
        "zip_code",
        "newbie"
    ] = "channel",
    campaign_id: int | None = None,
    min_customers: int = 100
) -> dict:
    """
    Compare customer segments by observed
    website visit rates and conversions.

    Results describe observed responses,
    not individual causal treatment effects.
    """

    if min_customers < 1:
        raise ValueError("Minimum customers must be positive.")

    allowed_columns = {
        "channel": Customer.channel,
        "zip_code": Customer.zip_code,
        "newbie": Customer.newbie
    }

    segment_column = allowed_columns[group_by]

    statement = (
        select(
            segment_column,
            func.count(CampaignResult.result_id),
            func.sum(
                cast(CampaignResult.visited, Integer)
            ),
            func.sum(
                cast(CampaignResult.converted, Integer)
            ),
            func.sum(CampaignResult.revenue)
        )
        .select_from(Customer)
        .join(
            CampaignResult,
            Customer.customer_id
            == CampaignResult.customer_id
        )
    )

    if campaign_id is not None:

        statement = statement.where(
            CampaignResult.campaign_id == campaign_id
        )

    statement = (
        statement
        .group_by(segment_column)
        .having(
            func.count(CampaignResult.result_id)
            >= min_customers
        )
    )

    with get_session() as session:

        rows = session.execute(statement).all()

        segments = []

        for segment, count, visits, conversions, revenue in rows:

            segments.append({
                "segment": segment,
                "observations": count,
                "website_visits": visits,
                "conversions": conversions,
                "visit_rate_pct": calculate_rate(
                    visits, count
                ),
                "conversion_rate_pct": calculate_rate(
                    conversions, count
                ),
                "average_spending_usd": calculate_average(
                    revenue, count
                )
            })

        segments.sort(
            key=lambda item: item["visit_rate_pct"],
            reverse=True
        )

        return {
            "group_by": group_by,
            "campaign_id": campaign_id,
            "segments": segments,
            "interpretation": (
                "Observed response rates, "
                "not causal uplift estimates."
            )
        }


# ==================================================
# Tool 7. Add Customer
# ==================================================

@mcp.tool()
def add_customer(
    recency: int,
    history: float,
    mens: bool,
    womens: bool,
    zip_code: Literal[
        "Urban", "Suburban", "Rural"
    ],
    newbie: bool,
    channel: Literal[
        "Web", "Phone", "Multichannel"
    ]
) -> dict:
    """
    Create a new customer record.

    This tool modifies the database and must
    only be invoked after user authorization.
    """

    if not 1 <= recency <= 12:
        raise ValueError("Recency must be between 1 and 12.")

    if not math.isfinite(history) or history < 0:
        raise ValueError("Invalid purchase history.")

    with get_session() as session:

        customer = Customer(
            recency=recency,
            history=history,
            mens=mens,
            womens=womens,
            zip_code=zip_code,
            newbie=newbie,
            channel=channel
        )

        session.add(customer)
        session.flush()

        return {
            "status": "created",
            "customer": serialize_customer(customer)
        }


# ==================================================
# Tool 8. Create Campaign
# ==================================================

@mcp.tool()
def create_campaign(
    name: str,
    description: str
) -> dict:
    """
    Create a new marketing campaign.

    This tool modifies the database and must
    only be invoked after user authorization.
    """

    name = name.strip()
    description = description.strip()

    if not name or len(name) > 100:
        raise ValueError("Invalid campaign name.")

    if not description or len(description) > 2000:
        raise ValueError("Invalid campaign description.")

    with get_session() as session:

        existing = session.scalar(
            select(Campaign)
            .where(Campaign.name == name)
        )

        if existing is not None:

            return {
                "status": "already_exists",
                "campaign": serialize_campaign(existing)
            }

        campaign = Campaign(
            name=name,
            description=description,
            is_control=False
        )

        session.add(campaign)
        session.flush()

        return {
            "status": "created",
            "campaign": serialize_campaign(campaign)
        }


# ==================================================
# Server Entry Point
# ==================================================

if __name__ == "__main__":

    mcp.run(transport="stdio")
