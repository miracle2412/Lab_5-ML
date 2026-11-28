
"""
Relational database models for the
AI Marketing Assistant.
"""

from decimal import Decimal

from sqlalchemy import (
    Integer,
    String,
    Float,
    Boolean,
    Text,
    Numeric,
    ForeignKey,
    CheckConstraint,
    UniqueConstraint
)

from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base, engine


# ==========================================
# Customer table
# ==========================================

class Customer(Base):

    __tablename__ = "customers"

    __table_args__ = (
        CheckConstraint(
            "recency BETWEEN 1 AND 12",
            name="check_customer_recency"
        ),
        CheckConstraint(
            "history >= 0",
            name="check_customer_history"
        ),
    )

    customer_id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    recency: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    history: Mapped[float] = mapped_column(
        Float,
        nullable=False
    )

    mens: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False
    )

    womens: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False
    )

    zip_code: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        index=True
    )

    newbie: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False
    )

    channel: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        index=True
    )

    results: Mapped[list["CampaignResult"]] = relationship(
        back_populates="customer"
    )


# ==========================================
# Marketing campaign table
# ==========================================

class Campaign(Base):

    __tablename__ = "campaigns"

    campaign_id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        unique=True
    )

    description: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    is_control: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False
    )

    results: Mapped[list["CampaignResult"]] = relationship(
        back_populates="campaign"
    )


# ==========================================
# Campaign results table
# ==========================================

class CampaignResult(Base):

    __tablename__ = "campaign_results"

    __table_args__ = (
        UniqueConstraint(
            "customer_id",
            "campaign_id",
            name="unique_customer_campaign"
        ),
        CheckConstraint(
            "revenue >= 0",
            name="check_campaign_revenue"
        ),
    )

    result_id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    customer_id: Mapped[int] = mapped_column(
        ForeignKey("customers.customer_id"),
        nullable=False,
        index=True
    )

    campaign_id: Mapped[int] = mapped_column(
        ForeignKey("campaigns.campaign_id"),
        nullable=False,
        index=True
    )

    visited: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False
    )

    converted: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False
    )

    revenue: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        default=Decimal("0.00")
    )

    customer: Mapped["Customer"] = relationship(
        back_populates="results"
    )

    campaign: Mapped["Campaign"] = relationship(
        back_populates="results"
    )


# ==========================================
# Schema initialization
# ==========================================

def initialize_database():

    Base.metadata.create_all(bind=engine)

    print("Database schema successfully initialized.")

    for table in Base.metadata.sorted_tables:

        print(f"Created or verified table: {table.name}")


if __name__ == "__main__":

    initialize_database()
