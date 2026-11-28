
"""
Populate PostgreSQL with the
Hillstrom Email Marketing dataset.
"""

from pathlib import Path
from decimal import Decimal

import pandas as pd

from sqlalchemy import select, func, insert

from database import get_session

from models import (
    Customer,
    Campaign,
    CampaignResult,
    initialize_database
)


DATA_PATH = Path(
    "/dataset/hillstrom_email_marketing.csv"
)

BATCH_SIZE = 5000


CAMPAIGNS = [
    {
        "campaign_id": 1,
        "name": "No E-Mail",
        "description": "Experimental control group.",
        "is_control": True
    },
    {
        "campaign_id": 2,
        "name": "Mens E-Mail",
        "description": "Men's merchandise email campaign.",
        "is_control": False
    },
    {
        "campaign_id": 3,
        "name": "Womens E-Mail",
        "description": "Women's merchandise email campaign.",
        "is_control": False
    }
]


def seed_database():

    initialize_database()

    if not DATA_PATH.exists():

        raise FileNotFoundError(
            f"Dataset not found: {DATA_PATH}"
        )

    df = pd.read_csv(DATA_PATH)

    required_columns = [
        "recency",
        "history",
        "mens",
        "womens",
        "zip_code",
        "newbie",
        "channel",
        "segment",
        "visit",
        "conversion",
        "spend"
    ]

    missing = set(required_columns) - set(df.columns)

    if missing:

        raise ValueError(
            f"Missing columns: {sorted(missing)}"
        )

    if df[required_columns].isna().any().any():

        raise ValueError(
            "Missing values detected."
        )

    campaign_mapping = {
        item["name"]: item["campaign_id"]
        for item in CAMPAIGNS
    }

    if not df["segment"].isin(campaign_mapping).all():

        raise ValueError("Unknown campaign labels.")

    print("=" * 65)
    print("DATABASE SEEDING")
    print("=" * 65)

    print(f"Dataset records: {len(df):,}")

    with get_session() as session:

        existing_customers = session.scalar(
            select(func.count())
            .select_from(Customer)
        )

        existing_campaigns = session.scalar(
            select(func.count())
            .select_from(Campaign)
        )

        existing_results = session.scalar(
            select(func.count())
            .select_from(CampaignResult)
        )

        if any([
            existing_customers,
            existing_campaigns,
            existing_results
        ]):

            if (
                existing_customers == len(df)
                and existing_campaigns == len(CAMPAIGNS)
                and existing_results == len(df)
            ):

                print("Dataset appears to be already imported.")
                return

            raise RuntimeError(
                "Database is not empty. "
                "Seeding stopped to prevent duplicates."
            )

        # Insert experimental campaigns

        session.execute(
            insert(Campaign),
            CAMPAIGNS
        )

        # Insert customers and campaign results

        for start in range(0, len(df), BATCH_SIZE):

            batch = df.iloc[
                start:start + BATCH_SIZE
            ]

            customers = []
            results = []

            for offset, row in enumerate(
                batch.itertuples(index=False),
                start=start + 1
            ):

                customers.append({
                    "customer_id": offset,
                    "recency": int(row.recency),
                    "history": float(row.history),
                    "mens": bool(row.mens),
                    "womens": bool(row.womens),
                    "zip_code": str(row.zip_code),
                    "newbie": bool(row.newbie),
                    "channel": str(row.channel)
                })

                results.append({
                    "result_id": offset,
                    "customer_id": offset,
                    "campaign_id": campaign_mapping[
                        row.segment
                    ],
                    "visited": bool(row.visit),
                    "converted": bool(row.conversion),
                    "revenue": Decimal(
                        str(row.spend)
                    ).quantize(Decimal("0.01"))
                })

            session.execute(
                insert(Customer),
                customers
            )

            session.execute(
                insert(CampaignResult),
                results
            )

            print(
                f"Processed: "
                f"{min(start + BATCH_SIZE, len(df)):,}"
                f"/{len(df):,}",
                flush=True
            )

        # Synchronize ID sequences after explicit ID insertion

        from sqlalchemy import text

        for table, column in [
            ("customers", "customer_id"),
            ("campaigns", "campaign_id"),
            ("campaign_results", "result_id")
        ]:

            session.execute(
                text(
                    f"SELECT setval("
                    f"pg_get_serial_sequence('{table}', '{column}'), "
                    f"(SELECT MAX({column}) FROM {table})"
                    f")"
                )
            )

    print("=" * 65)
    print("DATABASE SEEDING COMPLETED")
    print("=" * 65)

    print(f"Customers:        {len(df):,}")
    print(f"Campaigns:        {len(CAMPAIGNS)}")
    print(f"Campaign results: {len(df):,}")


if __name__ == "__main__":

    seed_database()
