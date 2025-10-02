#!/usr/bin/env python3
"""
Development file watcher for hot reload functionality.
Monitors Python files and restarts the bot when changes are detected.
"""

import sys
import time
import signal
import subprocess
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler


class BotRestartHandler(FileSystemEventHandler):
    """Handles file system events and restarts the bot when Python files change."""
    
    def __init__(self, bot_process):
        self.bot_process = bot_process
        self.last_restart = 0
        self.restart_delay = 3.0  # Minimum delay between restarts in seconds
        
    def on_modified(self, event):
        """Handle file modification events."""
        if event.is_directory:
            return
            
        file_path = Path(event.src_path)
        
        # Only watch Python files
        if not file_path.suffix == '.py':
            return
            
        # Skip certain files to prevent restart loops
        skip_files = {
            'dev_watcher.py',
            '__init__.py'
        }
        
        if file_path.name in skip_files:
            return
            
        # Skip cache directories
        if '__pycache__' in str(file_path):
            return
            
        # Skip git directory
        if '.git' in str(file_path):
            return
            
        # Skip pytest cache
        if '.pytest_cache' in str(file_path):
            return
            
        # Throttle restarts to prevent rapid cycling
        current_time = time.time()
        if current_time - self.last_restart < self.restart_delay:
            return
            
        self.last_restart = current_time
        print(f"\n🔄 File changed: {file_path.name}")
        print("🔄 Restarting bot...")
        self.restart_bot()
        
    def restart_bot(self):
        """Restart the bot process."""
        if self.bot_process and self.bot_process.poll() is None:
            print("🛑 Stopping current bot process...")
            self.bot_process.terminate()
            try:
                self.bot_process.wait(timeout=10)  # Increased timeout
            except subprocess.TimeoutExpired:
                print("⚠️  Force killing bot process...")
                self.bot_process.kill()
                self.bot_process.wait()
            
            # Wait a bit more for Telegram API to release the connection
            print("⏳ Waiting for Telegram API to release connection...")
            time.sleep(2)
        
        print("🚀 Starting new bot process...")
        self.bot_process = subprocess.Popen([sys.executable, 'bot.py'])
        print("✅ Bot restarted successfully!")


def signal_handler(signum, frame):
    """Handle shutdown signals gracefully."""
    print("\n🛑 Shutting down development watcher...")
    sys.exit(0)


def main():
    """Main development watcher function."""
    print("🔍 Starting development file watcher...")
    print("📁 Monitoring Python files for changes...")
    print("🔄 Bot will restart automatically when files change")
    print("🛑 Press Ctrl+C to stop")
    
    # Set up signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Start the bot process
    print("🚀 Starting bot...")
    bot_process = subprocess.Popen([sys.executable, 'bot.py'])
    
    # Set up file watcher
    event_handler = BotRestartHandler(bot_process)
    observer = Observer()
    
    # Watch the current directory recursively
    watch_path = Path.cwd()
    observer.schedule(event_handler, str(watch_path), recursive=True)
    
    # Start watching
    observer.start()
    print(f"👀 Watching: {watch_path}")
    
    try:
        # Keep the main thread alive
        while True:
            time.sleep(1)
            
            # Check if bot process died unexpectedly
            if bot_process.poll() is not None:
                print("❌ Bot process died unexpectedly!")
                print("⏳ Waiting before restart to avoid Telegram API conflicts...")
                time.sleep(5)  # Wait 5 seconds before restarting
                print("🔄 Restarting bot...")
                bot_process = subprocess.Popen([sys.executable, 'bot.py'])
                event_handler.bot_process = bot_process
                
    except KeyboardInterrupt:
        print("\n🛑 Shutting down...")
    finally:
        # Clean up
        observer.stop()
        observer.join()
        
        if bot_process and bot_process.poll() is None:
            print("🛑 Stopping bot process...")
            bot_process.terminate()
            try:
                bot_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                print("⚠️  Force killing bot process...")
                bot_process.kill()
                bot_process.wait()
        
        print("✅ Development watcher stopped.")


if __name__ == "__main__":
    main()
