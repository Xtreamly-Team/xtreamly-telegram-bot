import requests
import logging
import json
import uuid
from typing import Dict, Any, Optional
from config import API_BASE_URL, ENVIRONMENT, XTREAMLY_USER_MANAGEMENT_API_KEY

logger = logging.getLogger(__name__)

class UUIDEncoder(json.JSONEncoder):
    """Custom JSON encoder that handles UUID objects."""
    def default(self, obj):
        if isinstance(obj, uuid.UUID):
            return str(obj)
        return super().default(obj)

class APIClient:
    """Client for making API calls to the Xtreamly backend."""
    
    def __init__(self, base_url: str = None):
        self.base_url = base_url or API_BASE_URL
        self.api_key = XTREAMLY_USER_MANAGEMENT_API_KEY
        self.session = requests.Session()
        
        # Set default headers
        self.session.headers.update({
            'Content-Type': 'application/json',
            'User-Agent': f'Xtreamly-Telegram-Bot/{ENVIRONMENT}',
            'X-API-KEY': self.api_key
        })
        
        logger.info(f"API Client initialized with base URL: {self.base_url}")
    
    def _make_request(self, method: str, endpoint: str, data: Dict[str, Any] = None, params: Dict[str, Any] = None) -> Optional[Dict[str, Any]]:
        """Make an HTTP request to the API."""
        url = f"{self.base_url.rstrip('/')}/{endpoint.lstrip('/')}"
        
        try:
            logger.info(f"Making {method} request to {url}")
            
            # Handle JSON serialization with custom encoder for UUID objects
            json_data = None
            if data is not None:
                try:
                    json_data = json.dumps(data, cls=UUIDEncoder)
                except (TypeError, ValueError) as e:
                    logger.error(f"JSON serialization failed: {e}")
                    return {
                        "error": True,
                        "detail": f"JSON serialization failed: {str(e)}"
                    }
            
            response = self.session.request(
                method=method,
                url=url,
                data=json_data,
                headers={'Content-Type': 'application/json'} if json_data else None,
                params=params,
                timeout=90
            )
            
            # Try to parse JSON response first
            try:
                response_data = response.json()
            except ValueError:
                response_data = {"message": response.text}
            
            # Check for HTTP errors and include response data
            if not response.ok:
                logger.error(f"API request failed with status {response.status_code}: {response_data}")
                return {
                    "error": True,
                    "status_code": response.status_code,
                    "detail": response_data.get("detail", "Unknown error")
                }
            
            return response_data
                
        except requests.exceptions.RequestException as e:
            logger.error(f"API request failed: {e}")
            return {
                "error": True,
                "detail": str(e)
            }
        except Exception as e:
            logger.error(f"Unexpected error during API request: {e}")
            return {
                "error": True,
                "detail": str(e)
            }
    
    def get(self, endpoint: str, params: Dict[str, Any] = None) -> Optional[Dict[str, Any]]:
        """Make a GET request."""
        return self._make_request('GET', endpoint, params=params)
    
    def post(self, endpoint: str, data: Dict[str, Any] = None) -> Optional[Dict[str, Any]]:
        """Make a POST request."""
        return self._make_request('POST', endpoint, data=data)
    
    def put(self, endpoint: str, data: Dict[str, Any] = None) -> Optional[Dict[str, Any]]:
        """Make a PUT request."""
        return self._make_request('PUT', endpoint, data=data)
    
    def delete(self, endpoint: str) -> Optional[Dict[str, Any]]:
        """Make a DELETE request."""
        return self._make_request('DELETE', endpoint)
    
    def health_check(self) -> bool:
        """Check if the API is healthy."""
        # Health endpoint is at root level, not under /api/v1/
        base_url = self.base_url.replace('/api/v1/', '/')
        url = f"{base_url.rstrip('/')}/health"
        
        try:
            response = self.session.get(url, timeout=10)
            if response.ok:
                return True
            return False
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return False
    
    def register_user(self, user_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Register a new user."""
        # Let the database generate user_id, only send telegram_id
        api_data = {
            "telegram_id": user_data.get("telegram_id"),
            "enabled": True,
            "subscribed": True,
            "meta_data": {
                "username": user_data.get("username"),
                "first_name": user_data.get("first_name"),
                "last_name": user_data.get("last_name"),
                "language_code": user_data.get("language_code"),
                "is_bot": user_data.get("is_bot", False)
            }
        }
        return self.post('users', data=api_data)
    
    def get_user(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Get user information by Telegram ID."""
        return self.get(f'users/telegram/{user_id}')
    
    def get_user_by_telegram_id(self, telegram_id: int) -> Optional[Dict[str, Any]]:
        """Get user information by Telegram ID (alias for get_user)."""
        return self.get_user(telegram_id)
    
    def update_user(self, user_id: int, user_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Update user information."""
        return self.put(f'users/{user_id}', data=user_data)
    
    def delete_user_by_telegram_id(self, telegram_id: int) -> Optional[Dict[str, Any]]:
        """Delete user by Telegram ID."""
        # First get the user to find their user_id
        user_data = self.get_user(telegram_id)
        if user_data and not user_data.get("error"):
            user_id = user_data.get("user_id")
            if user_id:
                return self.delete(f'users/{user_id}')
        return None

    def delete_user(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Delete user by user ID (UUID)."""
        return self.delete(f'users/{user_id}')

    # Wallet Management Methods
    def create_wallet(self, wallet_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:                                                                           
        """Create a new wallet for a user."""
        return self.post('wallets', data=wallet_data)
    
    def get_wallet_by_id(self, wallet_id: str) -> Optional[Dict[str, Any]]:
        """Get wallet by wallet_id."""
        return self.get(f'wallets/{wallet_id}')
    
    def get_user_wallets(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get all wallets for a user."""
        return self.get(f'users/{user_id}/wallets')
    
    def get_available_wallets(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get available (unassigned) wallets for a user."""
        return self.get(f'users/{user_id}/wallets/available')
    
    def delete_wallet(self, wallet_id: str) -> Optional[Dict[str, Any]]:
        """Delete wallet by wallet_id."""
        return self.delete(f'wallets/{wallet_id}')
    
    # Bot Management Methods
    def create_bot(self, bot_data: dict) -> Optional[Dict[str, Any]]:
        """Create a new bot."""
        logger.info(f"CREATING BOT with {bot_data}")
        print(f"CREATING BOT with {bot_data}")
        result = self.post('bots', bot_data)
        logger.info(f"CREATE BOT API RESPONSE: {result}")
        return result
    
    def get_bot_by_id(self, bot_id: int) -> Optional[Dict[str, Any]]:
        """Get bot by ID."""
        return self.get(f'bots/{bot_id}')
    
    def get_user_bots(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get all bots for a user."""
        return self.get(f'users/{user_id}/bots')
    
    def update_bot(self, bot_id: int, bot_data: dict) -> Optional[Dict[str, Any]]:
        """Update bot."""
        return self.put(f'bots/{bot_id}', bot_data)
    
    def delete_bot(self, bot_id: int) -> Optional[Dict[str, Any]]:
        """Delete bot."""
        return self.delete(f'bots/{bot_id}')
    
    def get_qualified_bot(self, bot_id: int) -> Optional[Dict[str, Any]]:
        """Get bot with wallet credentials."""
        return self.get(f'bots/{bot_id}/qualified')
    
    def get_user_keys(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get user's wallet private and public keys."""
        return self.get(f'users/{user_id}/keys')
    
    def initialize_bot(self, bot_id: str) -> Optional[Dict[str, Any]]:
        """Initialize bot with wallet keys."""
        # NOTE: Bot initialization only needs bot_id
        init_data = {
            "bot_id": bot_id,
        }
        return self.post(f'bots/{bot_id}/initialize', data=init_data)

    def activate_bot(self, bot_id: str) -> Optional[Dict[str, Any]]:
        """Activate a bot."""
        return self.post(f'bots/{bot_id}/activate')

    def deactivate_bot(self, bot_id: str) -> Optional[Dict[str, Any]]:
        """Deactivate a bot."""
        return self.post(f'bots/{bot_id}/deactivate')

    def update_bot_status(self, user_id: str, bot_id: str, is_active: bool) -> Optional[Dict[str, Any]]:
        """Update bot status (activate/deactivate)"""
        if is_active:
            return self.post(f'bots/{bot_id}/activate')
        else:
            return self.post(f'bots/{bot_id}/deactivate')

# Create a global instance
api_client = APIClient()
