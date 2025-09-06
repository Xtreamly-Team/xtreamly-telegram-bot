# Development Guide

## Hot Reload Setup

This project supports hot reload for local development, allowing you to see changes instantly without rebuilding the Docker container.

### Quick Start

1. **Start development mode with hot reload:**
   ```bash
   make docker-dev
   ```

2. **Or use docker-compose directly:**
   ```bash
   docker-compose -f docker-compose.yml -f docker-compose.dev.yml up
   ```

### How It Works

- **Volume Mounting**: The source code is mounted as a volume (`.:/app`) so changes are reflected immediately
- **File Watching**: The `dev_server.py` script uses `watchdog` to monitor Python file changes
- **Auto Restart**: When a `.py` file is modified, the bot automatically restarts
- **Exclusions**: Cache directories and git files are excluded from monitoring

### Development Commands

```bash
# Start development with hot reload
make docker-dev

# View logs
docker-compose logs -f bot

# Access container shell
docker-compose exec bot /bin/bash

# Stop development environment
docker-compose down
```

### File Structure

- `dev_server.py` - Development server with file watching
- `docker-compose.dev.yml` - Development-specific compose configuration
- `requirements.txt` - Includes `watchdog` for file monitoring

### What Gets Monitored

- ✅ All `.py` files in the project
- ❌ `dev_server.py` (to prevent restart loops)
- ❌ `__pycache__` directories
- ❌ `.git` directory
- ❌ `.pytest_cache` directory

### Troubleshooting

If the bot doesn't restart automatically:
1. Check the logs: `docker-compose logs -f bot`
2. Ensure the file is saved completely
3. Verify the file has a `.py` extension
4. Try manually restarting: `docker-compose restart bot`

### Production vs Development

- **Development**: Uses volume mounting and file watching
- **Production**: Uses the built Docker image without volume mounting
