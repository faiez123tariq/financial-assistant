import os

from dotenv import load_dotenv

load_dotenv()

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
EODHD_API_KEY = os.getenv("EODHD_API_KEY")

if not ANTHROPIC_API_KEY:
    raise ValueError(
        "ANTHROPIC_API_KEY is not set in the .env file"
    )

if not EODHD_API_KEY:
    raise ValueError(
        "EODHD_API_KEY is not set in the .env file"
    )