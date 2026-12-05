"""Default stock universe for the screener.

A deliberately small, diversified set of large/mid-cap US stocks spanning
multiple sectors, so a default run is fast and doesn't hammer the free
Yahoo Finance endpoint. Users can pass their own ticker list in the
dashboard instead.
"""

DEFAULT_UNIVERSE = [
    # Mega-cap tech / platform
    "AAPL", "MSFT", "GOOGL", "META", "AMZN", "NVDA", "AVGO", "CRM", "ORCL", "ADBE",
    # Consumer staples / defensive
    "KO", "PG", "PEP", "WMT", "COST", "CL", "MDLZ", "KMB",
    # Healthcare
    "JNJ", "UNH", "LLY", "ABBV", "MRK", "PFE", "ABT", "TMO",
    # Financials / insurance (Buffett's own favorite sector)
    "BRK-B", "V", "MA", "JPM", "BAC", "AXP", "MMC", "PGR", "TRV",
    # Industrials
    "HON", "UNP", "CAT", "DE", "GE", "LMT",
    # Energy
    "XOM", "CVX", "OXY",
    # Consumer discretionary
    "MCD", "SBUX", "HD", "LOW", "NKE", "TJX",
    # Telecom / media
    "DIS", "CMCSA", "VZ", "T",
]
