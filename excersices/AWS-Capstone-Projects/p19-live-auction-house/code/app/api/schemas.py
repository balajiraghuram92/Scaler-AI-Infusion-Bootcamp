"""Pydantic v2 request and response contracts. Amounts are integers in minor units (paise)."""

from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CreateAuctionIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    starting_price_minor: int = Field(gt=0)
    increment_minor: int | None = Field(default=None, gt=0)  # None means the configured default
    ends_at: datetime

    @field_validator("ends_at")
    @classmethod
    def _to_naive_utc(cls, value: datetime) -> datetime:
        # The database stores naive UTC. Aware input is converted, so comparisons never mix types.
        if value.tzinfo is not None:
            return value.astimezone(timezone.utc).replace(tzinfo=None)
        return value


class AuctionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    seller_id: str
    status: str
    starting_price_minor: int
    current_price_minor: int
    min_increment_minor: int
    highest_bidder_id: str | None
    version: int
    ends_at: datetime
    winner_id: str | None
    winning_amount_minor: int | None


class BidIn(BaseModel):
    amount_minor: int = Field(gt=0)
    expected_version: int = Field(ge=0)  # the auction version the bidder saw


class BidOut(BaseModel):
    auction_id: int
    version: int
    amount_minor: int


class BidHistoryOut(BaseModel):
    bidder_id: str
    amount_minor: int
    created_at: datetime


class OrderOut(BaseModel):
    order_id: int
    status: str
    amount_minor: int
    provider_charge_id: str | None
    provider_called: bool
