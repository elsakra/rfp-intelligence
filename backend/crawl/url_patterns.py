"""
Known procurement URL patterns to probe on company domains.
"""

PROCUREMENT_PATHS: list[str] = [
    "/suppliers",
    "/supplier",
    "/vendors",
    "/vendor",
    "/procurement",
    "/sourcing",
    "/doing-business-with-us",
    "/become-a-supplier",
    "/supplier-registration",
    "/partner",
    "/partners",
    "/rfp",
    "/rfps",
    "/rfq",
    "/bids",
    "/solicitations",
    "/purchasing",
    "/supply-chain",
    "/supplier-diversity",
    "/supplier-portal",
    "/vendor-portal",
    "/business-opportunities",
    "/opportunities",
    "/open-bids",
    "/current-bids",
]

PROCUREMENT_SUBDOMAINS: list[str] = [
    "suppliers",
    "procurement",
    "vendor",
    "sourcing",
    "supplier",
]

PROCUREMENT_KEYWORDS: list[str] = [
    "supplier",
    "vendor",
    "procurement",
    "sourcing",
    "rfp",
    "rfq",
    "rfi",
    "request for proposal",
    "request for quote",
    "request for information",
    "bid",
    "solicitation",
    "purchasing",
    "become a supplier",
    "doing business with us",
    "supply chain",
    "supplier registration",
    "vendor registration",
]
