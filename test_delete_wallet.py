#!/usr/bin/env python3
"""
Test script to verify delete wallet functionality
"""
import asyncio
import logging
from api_client import api_client

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_delete_wallet():
    """Test the delete wallet API functionality"""
    
    # Test 1: Check API health
    print("🔍 Testing API health...")
    health = api_client.health_check()
    print(f"API Health: {'✅ Connected' if health else '❌ Disconnected'}")
    
    if not health:
        print("❌ Cannot proceed - API is not accessible")
        return
    
    # Test 2: Get a test user (assuming user exists)
    print("\n🔍 Testing user retrieval...")
    test_telegram_id = 123456789  # Replace with actual test user ID
    user_data = api_client.get_user(test_telegram_id)
    
    if not user_data or user_data.get("error"):
        print(f"❌ User {test_telegram_id} not found or error: {user_data}")
        return
    
    user_id = user_data.get("user_id")
    print(f"✅ Found user: {user_id}")
    
    # Test 3: Get user wallets
    print("\n🔍 Testing wallet retrieval...")
    wallets_response = api_client.get_user_wallets(str(user_id))
    
    if not wallets_response or wallets_response.get("error"):
        print(f"❌ Could not fetch wallets: {wallets_response}")
        return
    
    wallets = wallets_response.get("wallets", [])
    print(f"✅ Found {len(wallets)} wallets")
    
    if not wallets:
        print("ℹ️  No wallets to test deletion with")
        return
    
    # Test 4: Test wallet deletion (with first wallet)
    test_wallet = wallets[0]
    public_key = test_wallet.get("public_key")
    print(f"\n🔍 Testing wallet deletion for: {public_key[:8]}...{public_key[-8:]}")
    
    delete_response = api_client.delete_wallet(public_key)
    
    if delete_response and not delete_response.get("error"):
        print("✅ Wallet deletion successful!")
    else:
        error_detail = delete_response.get("detail", "Unknown error") if delete_response else "No response"
        print(f"❌ Wallet deletion failed: {error_detail}")
    
    # Test 5: Verify wallet is gone
    print("\n🔍 Verifying wallet deletion...")
    wallet_check = api_client.get_wallet(public_key)
    
    if wallet_check and not wallet_check.get("error"):
        print("❌ Wallet still exists after deletion!")
    else:
        print("✅ Wallet successfully removed")

if __name__ == "__main__":
    asyncio.run(test_delete_wallet())
