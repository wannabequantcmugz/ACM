from enum import StrEnum


class MarketDataField(StrEnum):
    # Price fields
    OPEN = "OPEN"
    HIGH = "HIGH"
    LOW = "LOW"
    CLOSE = "CLOSE"
    ADJUSTED_CLOSE = "ADJUSTED_CLOSE"
    VOLUME = "VOLUME"

    # Fundamental fields
    MARKET_CAP = "MARKET_CAP"
    PE_RATIO = "PE_RATIO"
    EPS = "EPS"
    BOOK_VALUE = "BOOK_VALUE"
    DIVIDEND_YIELD = "DIVIDEND_YIELD"
    REVENUE = "REVENUE"
    NET_INCOME = "NET_INCOME"

    # Macro / risk
    RISK_FREE_RATE = "RISK_FREE_RATE"
    VOLATILITY_INDEX = "VOLATILITY_INDEX"
