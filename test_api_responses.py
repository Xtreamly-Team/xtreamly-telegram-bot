#!/usr/bin/env python3
"""
Test script to check API responses and debug wallet_id issue
"""
import asyncio
import logging
from api_client import api_client

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_api_responses():
    """Test API responses to debug wallet_id issue"""
    
    # Test 1: Check API health
    print("🔍 Testing API health...")
    health = api_client.health_check()
    print(f"API Health: {'✅ Connected' if health else '❌ Disconnected'}")
    
    if not health:
        print("❌ Cannot proceed - API is not accessible")
        return
    
    # Test 2: Get a test user (assuming user exists)
    print("\n🔍 Testing user retrieval...")
    test_telegram_id = 1949747267  # From the logs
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
    
    for i, wallet in enumerate(wallets, 1):
        print(f"\nWallet {i}:")
        print(f"  wallet_id: {wallet.get('wallet_id')} (type: {type(wallet.get('wallet_id'))}, length: {len(str(wallet.get('wallet_id', '')))} if string)")
        print(f"  public_key: {wallet.get('public_key')} (length: {len(str(wallet.get('public_key', '')))} if string)")
        print(f"  created_at: {wallet.get('created_at')}")
    
    if wallets:
        # Test 4: Try to delete first wallet
        test_wallet = wallets[0]
        wallet_id = test_wallet.get("wallet_id")
        print(f"\n🔍 Testing wallet deletion for wallet_id: {wallet_id}")
        
        if wallet_id:
            delete_response = api_client.delete_wallet(str(wallet_id))
            print(f"Delete response: {delete_response}")
        else:
            print("❌ No wallet_id found in wallet data")

if __name__ == "__main__":
    asyncio.run(test_api_responses())
