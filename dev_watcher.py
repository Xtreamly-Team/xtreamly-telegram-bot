#!/usr/bin/env python3
"""
Development watcher for auto-reloading the Telegram bot.
"""

import os
import sys
import time
import subprocess
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

class BotRestartHandler(FileSystemEventHandler):
    def __init__(self):
        self.bot_process = None
        self.start_bot()
    
    def start_bot(self):
        if self.bot_process:
            print('🔄 Restarting bot...')
            self.bot_process.terminate()
            try:
                self.bot_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.bot_process.kill()
                self.bot_process.wait()
        
        print('🚀 Starting bot...')
        self.bot_process = subprocess.Popen([sys.executable, 'bot.py'])
        print('✅ Bot started successfully!')
    
    def on_modified(self, event):
        if event.is_directory:
            return
            
        if event.src_path.endswith('.py') and not event.src_path.endswith('dev_watcher.py'):
            print(f'📝 File changed: {os.path.basename(event.src_path)}')
            self.start_bot()

def main():
    print('🔧 Starting development watcher...')
    print('📁 Watching for changes in Python files...')
    print('🛑 Press Ctrl+C to stop')
    print('-' * 50)
    
    handler = BotRestartHandler()
    observer = Observer()
    observer.schedule(handler, path='/app', recursive=True)
    observer.start()
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print('\n🛑 Shutting down...')
        observer.stop()
        if handler.bot_process:
            handler.bot_process.terminate()
            handler.bot_process.wait()
        print('✅ Development watcher stopped.')

if __name__ == '__main__':
    main()
