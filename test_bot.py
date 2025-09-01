#!/usr/bin/env python3
"""
Test script to verify bot configuration and imports.
Run this before running the main bot to check for any setup issues.
"""

def test_imports():
    """Test if all required modules can be imported."""
    try:
        import telegram
        print("✓ python-telegram-bot imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import python-telegram-bot: {e}")
        return False
    
    try:
        import dotenv
        print("✓ python-dotenv imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import python-dotenv: {e}")
        return False
    
    return True

def test_config():
    """Test if configuration can be loaded."""
    try:
        from config import BOT_TOKEN
        if BOT_TOKEN and BOT_TOKEN != "your_bot_token_here":
            print("✓ Bot token loaded successfully")
            return True
        else:
            print("✗ Bot token not set or still using placeholder value")
            print("  Please create a .env file with your actual bot token")
            return False
    except Exception as e:
        print(f"✗ Failed to load configuration: {e}")
        return False

def main():
    """Run all tests."""
    print("Testing Telegram Bot Setup...")
    print("=" * 40)
    
    imports_ok = test_imports()
    config_ok = test_config()
    
    print("=" * 40)
    if imports_ok and config_ok:
        print("✓ All tests passed! Bot is ready to run.")
        print("  Run 'python bot.py' to start the bot.")
    else:
        print("✗ Some tests failed. Please fix the issues above.")
        if not imports_ok:
            print("  Try running: pip install -r requirements.txt")
        if not config_ok:
            print("  Make sure you have a .env file with your bot token")

if __name__ == "__main__":
    main()
