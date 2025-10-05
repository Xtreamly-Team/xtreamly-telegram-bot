import os
from dotenv import load_dotenv

# Load environment variables from .env file (for local development)
load_dotenv()

# Bot configuration
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

# API configuration
API_BASE_URL = os.getenv("API_BASE_URL")
DASHBOARD_BASE_URL = os.getenv("DASHBOARD_BASE_URL")
XTREAMLY_USER_MANAGEMENT_API_KEY = os.getenv("XTREAMLY_USER_MANAGEMENT_API_KEY")

ENVIRONMENT = os.getenv("ENVIRONMENT", "development")

SENTRY_DSN_TELEGRAM_BOT = os.getenv("SENTRY_DSN_TELEGRAM_BOT")


if not API_BASE_URL:
    raise ValueError("API_BASE_URL environment variable is required!")

if not DASHBOARD_BASE_URL:
    raise ValueError("DASHBOARD_BASE_URL environment variable is required!")

# Validate configuration
if not BOT_TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN environment variable is required!")

# For production on GCP Cloud Run, the secret is automatically injected as an environment variable
# For local development, it should be in your .env file
