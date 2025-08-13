import os
from pathlib import Path
from typing import List
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Base paths
BASE_DIR = Path(__file__).resolve().parent.parent.parent
LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)

# Database
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR}/jobs.db")

# Telegram
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

# Scraping
USER_AGENT = os.getenv("USER_AGENT", "JobScraper/1.0")
REQUEST_DELAY = float(os.getenv("REQUEST_DELAY", "1"))
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))
TIMEOUT = int(os.getenv("TIMEOUT", "30"))

# Scheduling
SCRAPE_TIME = os.getenv("SCRAPE_TIME", "08:00")
TIMEZONE = os.getenv("TIMEZONE", "Europe/Amsterdam")

# Logging
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE = os.getenv("LOG_FILE", str(LOG_DIR / "scraper.log"))

# Job Filtering
def parse_keywords(env_var: str, default: List[str]) -> List[str]:
    keywords = os.getenv(env_var, "")
    if keywords:
        return [k.strip().lower() for k in keywords.split(",")]
    return default

JOB_KEYWORDS = parse_keywords("JOB_KEYWORDS", [
    "data scientist", "ai engineer", "machine learning engineer",
    "ml engineer", "data engineer", "ai researcher",
    "artificial intelligence", "deep learning engineer"
])

LOCATION_KEYWORDS = parse_keywords("LOCATION_KEYWORDS", [
    "netherlands", "nederland", "holland", "amsterdam",
    "rotterdam", "utrecht", "eindhoven", "the hague", "den haag",
    "switzerland", "schweiz", "suisse", "svizzera",
    "zurich", "zürich", "geneva", "genève", "basel", "bern"
])

# Website-specific configurations
WEBSITES = {
    "philips": {
        "enabled": True,
        "careers_url": os.getenv("PHILIPS_CAREERS_URL", "https://www.careers.philips.com/professional/jobs"),
        "api_url": os.getenv("PHILIPS_API_URL", ""),
        "max_pages": 10,
        "jobs_per_page": 20
    }
}

# Validation
def validate_config():
    errors = []
    
    if not TELEGRAM_BOT_TOKEN or TELEGRAM_BOT_TOKEN == "your_bot_token_here":
        errors.append("TELEGRAM_BOT_TOKEN is not configured")
    
    if not TELEGRAM_CHAT_ID or TELEGRAM_CHAT_ID == "your_chat_id_here":
        errors.append("TELEGRAM_CHAT_ID is not configured")
    
    if errors:
        print("Configuration errors:")
        for error in errors:
            print(f"  - {error}")
        print("\nPlease update your .env file with the required values.")
        return False
    
    return True