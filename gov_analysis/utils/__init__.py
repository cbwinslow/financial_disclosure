from datetime import datetime, timedelta
from typing import Optional
import os


STATE_ABBREV = {
    "AL": "Alabama",
    "AK": "Alaska",
    "AZ": "Arizona",
    "AR": "Arkansas",
    "CA": "California",
    "CO": "Colorado",
    "CT": "Connecticut",
    "DE": "Delaware",
    "FL": "Florida",
    "GA": "Georgia",
    "HI": "Hawaii",
    "ID": "Idaho",
    "IL": "Illinois",
    "IN": "Indiana",
    "IA": "Iowa",
    "KS": "Kansas",
    "KY": "Kentucky",
    "LA": "Louisiana",
    "ME": "Maine",
    "MD": "Maryland",
    "MA": "Massachusetts",
    "MI": "Michigan",
    "MN": "Minnesota",
    "MS": "Mississippi",
    "MO": "Missouri",
    "MT": "Montana",
    "NE": "Nebraska",
    "NV": "Nevada",
    "NH": "New Hampshire",
    "NJ": "New Jersey",
    "NM": "New Mexico",
    "NY": "New York",
    "NC": "North Carolina",
    "ND": "North Dakota",
    "OH": "Ohio",
    "OK": "Oklahoma",
    "OR": "Oregon",
    "PA": "Pennsylvania",
    "RI": "Rhode Island",
    "SC": "South Carolina",
    "SD": "South Dakota",
    "TN": "Tennessee",
    "TX": "Texas",
    "UT": "Utah",
    "VT": "Vermont",
    "VA": "Virginia",
    "WA": "Washington",
    "WV": "West Virginia",
    "WI": "Wisconsin",
    "WY": "Wyoming",
    "DC": "District of Columbia",
}


INDUSTRY_KEYWORDS = {
    "technology": [
        "tech",
        "software",
        "computer",
        "internet",
        "data",
        "semiconductor",
        "cybersecurity",
        "cloud",
        "ai",
        "app",
    ],
    "finance": [
        "bank",
        "finance",
        "investment",
        "securities",
        "insurance",
        "hedge",
        "private equity",
        "venture capital",
        "asset management",
    ],
    "healthcare": [
        "health",
        "pharma",
        "pharmaceutical",
        "medical",
        "hospital",
        "biotech",
        "device",
        "insurance",
    ],
    "energy": [
        "energy",
        "oil",
        "gas",
        "renewable",
        "solar",
        "wind",
        "utility",
        "nuclear",
        "mining",
    ],
    "defense": ["defense", "military", "aerospace", "contractor", "weapon", "naval", "aircraft"],
    "real_estate": ["real estate", "property", "reit", "land", "housing", "mortgage"],
    "transportation": [
        "transportation",
        "airline",
        "automotive",
        "car",
        "truck",
        "rail",
        "shipping",
        "logistics",
    ],
    "telecom": ["telecom", "wireless", "mobile", "satellite", "communication"],
    "agriculture": ["agriculture", "farm", "food", "agribusiness", "livestock", "crop"],
    "entertainment": ["entertainment", "media", "film", "music", "gaming", "sports", "news"],
}


def get_state_name(code: str) -> str:
    return STATE_ABBREV.get(code.upper(), code)


def get_state_code(name: str) -> Optional[str]:
    for code, state_name in STATE_ABBREV.items():
        if state_name.lower() == name.lower():
            return code
    return None


def classify_industry(employer: str, description: str = "") -> Optional[str]:
    text = f"{employer} {description}".lower()

    for industry, keywords in INDUSTRY_KEYWORDS.items():
        if any(kw in text for kw in keywords):
            return industry

    return None


def format_amount(amount: float, currency: str = "$") -> str:
    if amount >= 1_000_000:
        return f"{currency}{amount / 1_000_000:.1f}M"
    elif amount >= 1_000:
        return f"{currency}{amount / 1_000:.1f}K"
    return f"{currency}{amount:.0f}"


def parse_date_flexible(date_str: str) -> Optional[datetime]:
    formats = [
        "%Y-%m-%d",
        "%m/%d/%Y",
        "%d/%m/%Y",
        "%Y/%m/%d",
        "%m-%d-%Y",
        "%d-%m-%Y",
        "%B %d, %Y",
        "%b %d, %Y",
    ]

    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue

    return None


def parse_amount_range(amount_str: str) -> tuple[Optional[float], Optional[float]]:
    if not amount_str:
        return None, None

    import re

    amounts = re.findall(r"[\d,]+(?:\.\d+)?", amount_str.replace("$", "").replace(",", ""))

    if len(amounts) == 0:
        return None, None
    elif len(amounts) == 1:
        return float(amounts[0]), float(amounts[0])
    else:
        return float(amounts[0]), float(amounts[1])


def get_date_range(days_back: int) -> tuple[datetime, datetime]:
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days_back)
    return start_date, end_date


def sanitize_name(name: str) -> str:
    return " ".join(name.split())


def extract_ticker(text: str) -> Optional[str]:
    import re

    match = re.search(r"\b[A-Z]{1,5}\b", text)
    return match.group(0) if match else None


def get_env_var(name: str, required: bool = False) -> Optional[str]:
    value = os.getenv(name)
    if required and not value:
        raise ValueError(f"Required environment variable {name} is not set")
    return value
