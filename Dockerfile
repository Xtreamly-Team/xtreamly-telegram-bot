FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

# Install system dependencies for health check and bot functionality
RUN apt-get update && apt-get install -y --no-install-recommends \
    procps \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip uv \
    && uv pip install --no-cache-dir -r requirements.txt --system

# Copy application code
COPY . .

# Create non-root user
RUN adduser --disabled-password --gecos '' appuser \
    && chown -R appuser:appuser /app
USER appuser

# Health check to ensure the bot process is running
# This checks if the bot process is active every minute
HEALTHCHECK --interval=1m --timeout=10s --retries=3 \
  CMD pgrep -f "python bot.py" || exit 1

# Run the bot
CMD ["python", "bot.py"]
