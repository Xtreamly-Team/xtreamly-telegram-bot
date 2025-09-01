# Xtreamly Telegram Bot

A simple Telegram bot built with python-telegram-bot that responds to `/start` and `/help` commands.

## Features

- `/start` - Welcome message with user mention
- `/help` - Display available commands
- Error handling and logging
- Environment-based configuration

## Setup

### 1. Prerequisites

- Python 3.7 or higher
- A Telegram bot token (get it from [@BotFather](https://t.me/botfather))

### 2. Installation

1. Clone this repository:
```bash
git clone <your-repo-url>
cd xtreamly-telegram-bot
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up your bot token:
   - Copy `env.example` to `.env`
   - Edit `.env` and add your bot token:
```bash
cp env.example .env
# Edit .env and add your actual bot token
```

### 3. Running the Bot

```bash
python bot.py
```

The bot will start and begin listening for messages.

## Usage

Once the bot is running, you can interact with it on Telegram:

- Send `/start` to get a welcome message
- Send `/help` to see available commands

## Project Structure

```
xtreamly-telegram-bot/
├── bot.py          # Main bot implementation
├── config.py       # Configuration management
├── requirements.txt # Python dependencies
├── env.example     # Environment variables template
└── README.md       # This file
```

## Getting a Bot Token

1. Open Telegram and search for [@BotFather](https://t.me/botfather)
2. Send `/newbot` command
3. Follow the instructions to create your bot
4. Copy the token provided by BotFather
5. Add it to your `.env` file

## Customization

To add new commands, modify `bot.py`:

1. Create a new command handler function
2. Add it to the application using `application.add_handler()`
3. Update the help text in the `help_command` function

## Troubleshooting

- **"No token provided" error**: Make sure you've created a `.env` file with your bot token
- **Import errors**: Ensure all dependencies are installed with `pip install -r requirements.txt`
- **Bot not responding**: Check that the bot is running and your token is correct

## License

This project is open source and available under the [MIT License](LICENSE).
