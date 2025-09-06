import os
from dotenv import load_dotenv

# Load environment variables from .env file (for local development)
load_dotenv()

# Bot configuration
BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')

# API configuration
ENVIRONMENT = os.getenv('ENVIRONMENT', 'development')
if ENVIRONMENT == 'production':
    API_BASE_URL = os.getenv('API_BASE_URL', 'https://xtreamly-user-management-api-664616721985.us-central1.run.app/api/v1/')
else:
    API_BASE_URL = os.getenv('API_BASE_URL', 'http://localhost:7070/api/v1/')

# Validate configuration
if not BOT_TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN environment variable is required!")

# For production on GCP Cloud Run, the secret is automatically injected as an environment variable
# For local development, it should be in your .env file
