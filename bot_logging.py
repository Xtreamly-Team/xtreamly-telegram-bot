"""
Logging configuration for the telegram bot.
"""
import logging
import sys

def setup_logging():
    """
    Configures structured logging for Google Cloud Run.
    """
    # Clear any existing handlers
    root_logger = logging.getLogger()
    if root_logger.hasHandlers():
        root_logger.handlers.clear()

    try:
        from google.cloud.logging import Client
        from google.cloud.logging.handlers import CloudLoggingHandler

        client = Client()

        # The CloudLoggingHandler by default formats logs as structured JSON
        handler = CloudLoggingHandler(client, name="xtreamly-telegram-bot")

        root_logger.setLevel(logging.INFO)
        root_logger.addHandler(handler)

        logging.info("Structured logging for Google Cloud configured")

    except ImportError:
        # Fallback to basic logging for local development
        formatter = logging.Formatter(
            '%(asctime)s [%(levelname)s] [xtreamly-telegram-bot] %(name)s:%(lineno)d - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )

        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(formatter)

        root_logger.setLevel(logging.INFO)
        root_logger.addHandler(handler)

        logging.warning("google-cloud-logging not found. Using basic logging for local development.")

# Helper functions for structured logging
def log_with_context(level: str, message: str, **context):
    """Log with additional context fields"""
    logger = logging.getLogger(__name__)
    getattr(logger, level.lower())(message, extra=context)

def log_error(message: str, error: Exception, **context):
    """Log an error with exception details"""
    logger = logging.getLogger(__name__)
    context.update({
        'error_type': error.__class__.__name__,
        'error_message': str(error)
    })
    logger.error(message, exc_info=True, extra=context)