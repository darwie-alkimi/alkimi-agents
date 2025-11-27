#!/usr/bin/env python3
"""
DSP Data Prompter - Main Entry Point
A Slack bot that enables natural language querying of DSP advertising data
"""
import logging
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import LOG_LEVEL, ENABLE_DEBUG_MODE
from src.database.connection import DatabaseConnection
from src.slack.bot import create_bot


def setup_logging():
    """Configure logging"""
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'

    logging.basicConfig(
        level=getattr(logging, LOG_LEVEL.upper(), logging.INFO),
        format=log_format,
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('dsp_bot.log')
        ]
    )

    if ENABLE_DEBUG_MODE:
        logging.getLogger().setLevel(logging.DEBUG)


def check_environment():
    """Check required environment variables"""
    from src.config import (
        SLACK_BOT_TOKEN,
        SLACK_APP_TOKEN,
        ANTHROPIC_API_KEY,
        DATABASE_URL
    )

    required_vars = {
        'SLACK_BOT_TOKEN': SLACK_BOT_TOKEN,
        'SLACK_APP_TOKEN': SLACK_APP_TOKEN,
        'ANTHROPIC_API_KEY': ANTHROPIC_API_KEY,
        'DATABASE_URL': DATABASE_URL
    }

    missing = [name for name, value in required_vars.items() if not value]

    if missing:
        print(f"❌ Missing required environment variables: {', '.join(missing)}")
        print("\nPlease create a .env file with:")
        print("  SLACK_BOT_TOKEN=xoxb-your-token")
        print("  SLACK_APP_TOKEN=xapp-your-token")
        print("  ANTHROPIC_API_KEY=sk-ant-your-key")
        print("  DATABASE_URL=postgresql://user:pass@host:port/dbname")
        sys.exit(1)

    return True


def test_database_connection():
    """Test database connectivity"""
    logger = logging.getLogger(__name__)
    logger.info("Testing database connection...")

    try:
        db = DatabaseConnection()
        if db.test_connection():
            logger.info("✓ Database connection successful")
            return True
        else:
            logger.error("✗ Database connection failed")
            return False
    except Exception as e:
        logger.error(f"✗ Database connection error: {e}")
        return False


def main():
    """Main entry point"""
    print("=" * 60)
    print("DSP Data Prompter - Slack Bot")
    print("=" * 60)

    # Setup logging
    setup_logging()
    logger = logging.getLogger(__name__)

    # Check environment variables
    logger.info("Checking environment variables...")
    if not check_environment():
        sys.exit(1)
    logger.info("✓ Environment variables configured")

    # Test database connection
    if not test_database_connection():
        print("\n❌ Database connection failed. Please check your DATABASE_URL.")
        print("   Host: 150.241.247.14")
        print("   Port: 5432")
        print("   Database: adl_raw")
        print("   Ensure SSL is enabled (sslmode=require)")
        sys.exit(1)

    # Create and start bot
    try:
        logger.info("Creating Slack bot...")
        bot = create_bot()

        logger.info("✓ Bot initialized successfully")
        print("\n" + "=" * 60)
        print("🤖 DSP Slack Bot is starting...")
        print("=" * 60)
        print("\nThe bot is now running and will respond to:")
        print("  • @mentions in channels")
        print("  • Direct messages")
        print("  • /dsp slash command (if configured)")
        print("\nExample queries:")
        print("  • Show me Beeswax spend last week")
        print("  • Compare spend across all platforms this month")
        print("  • What's the daily spend trend for Alkimi")
        print("\nPress Ctrl+C to stop the bot")
        print("=" * 60 + "\n")

        bot.start()

    except KeyboardInterrupt:
        logger.info("\n\nBot stopped by user")
        print("\n👋 Bot stopped. Goodbye!")
        sys.exit(0)

    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        print(f"\n❌ Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
