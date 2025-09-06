import os
from dotenv import load_dotenv

# Load environment variables from .env file (for local development)
load_dotenv()

# Bot configuration
BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')

# API configuration
ENVIRONMENT = os.getenv('ENVIRONMENT', 'development')
if ENVIRONMENT == 'production':
    # Try to get API URL from environment variable first
    # If not set, fall back to discovering it dynamically
    API_BASE_URL = os.getenv('API_BASE_URL')
    if not API_BASE_URL:
        # Dynamic discovery: query Cloud Run services to find the API
        import subprocess
        try:
            result = subprocess.run([
                'gcloud', 'run', 'services', 'list', 
                '--region=us-central1', 
                '--filter=SERVICE_NAME:xtreamly-user-management-api',
                '--format=value(status.url)'
            ], capture_output=True, text=True, timeout=10)
            if result.returncode == 0 and result.stdout.strip():
                discovered_url = result.stdout.strip()
                API_BASE_URL = f"{discovered_url}/api/v1/"
            else:
                # Fallback to hardcoded URL
                API_BASE_URL = 'https://xtreamly-user-management-api-664616721985.us-central1.run.app/api/v1/'
        except Exception:
            # Fallback to hardcoded URL
            API_BASE_URL = 'https://xtreamly-user-management-api-664616721985.us-central1.run.app/api/v1/'
else:
    API_BASE_URL = os.getenv('API_BASE_URL', 'http://localhost:7070/api/v1/')

# Validate configuration
if not BOT_TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN environment variable is required!")

# For production on GCP Cloud Run, the secret is automatically injected as an environment variable
# For local development, it should be in your .env file
