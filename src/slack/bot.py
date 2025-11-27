"""
Slack bot implementation using slack-bolt
Handles Slack events and orchestrates query processing
"""
import logging
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

from src.config import (
    SLACK_BOT_TOKEN,
    SLACK_APP_TOKEN,
    SLACK_SIGNING_SECRET
)
from src.nlp.intent_extractor import IntentExtractor
from src.database.query_builder import QueryBuilder
from src.database.connection import DatabaseConnection
from src.analytics.formatters import ResultFormatter

logger = logging.getLogger(__name__)


class DSPSlackBot:
    """DSP Data Analysis Slack Bot"""

    def __init__(self):
        """Initialize Slack bot"""
        self.app = App(
            token=SLACK_BOT_TOKEN,
            signing_secret=SLACK_SIGNING_SECRET
        )

        # Initialize components
        self.intent_extractor = IntentExtractor()
        self.query_builder = QueryBuilder()
        self.result_formatter = ResultFormatter()
        self.db = DatabaseConnection()

        # Register event handlers
        self._register_handlers()

        logger.info("DSP Slack Bot initialized")

    def _register_handlers(self):
        """Register Slack event handlers"""

        @self.app.event("app_mention")
        def handle_mention(event, say, client):
            """Handle @bot mentions"""
            self._handle_query(event, say, client)

        @self.app.message("")
        def handle_direct_message(message, say, client):
            """Handle direct messages to bot"""
            # Only respond if it's a DM (not in a channel)
            if message.get("channel_type") == "im":
                self._handle_query(message, say, client, is_dm=True)

        @self.app.command("/dsp")
        def handle_slash_command(ack, command, say, client):
            """Handle /dsp slash command"""
            ack()  # Acknowledge command immediately
            self._handle_query(command, say, client, is_command=True)

    def _handle_query(self, event, say, client, is_dm=False, is_command=False):
        """Main query handler"""

        try:
            # Extract user query
            if is_command:
                user_query = event.get("text", "")
                channel = event.get("channel_id")
                thread_ts = None
            else:
                user_query = event.get("text", "")
                channel = event.get("channel")
                thread_ts = event.get("thread_ts", event.get("ts"))

            # Remove bot mention if present
            user_query = self._remove_bot_mention(user_query)

            if not user_query.strip():
                say(
                    text="Hi! Ask me about DSP spend data. Example: 'Show me Beeswax spend last week'",
                    thread_ts=thread_ts
                )
                return

            logger.info(f"Processing query: {user_query}")

            # Show typing indicator
            try:
                client.chat_postMessage(
                    channel=channel,
                    thread_ts=thread_ts,
                    text="🔍 Analyzing your query..."
                )
            except Exception as e:
                logger.warning(f"Could not post typing indicator: {e}")

            # Step 1: Extract intent using Claude
            try:
                intent = self.intent_extractor.extract_intent(user_query)
            except ValueError as e:
                say(
                    text=f"❌ {str(e)}\n\nTry asking something like:\n• 'Show me Beeswax spend last week'\n• 'Compare spend across all platforms this month'\n• 'What's the daily spend trend for Alkimi'",
                    thread_ts=thread_ts
                )
                return

            # Step 2: Build SQL query
            try:
                query, params = self.query_builder.build_query(intent)
            except Exception as e:
                logger.error(f"Error building query: {e}")
                say(
                    text=f"❌ Error building query: {str(e)}",
                    thread_ts=thread_ts
                )
                return

            # Step 3: Execute query
            try:
                results = self.db.execute_query(query, params)
            except Exception as e:
                logger.error(f"Error executing query: {e}")
                say(
                    text=f"❌ Database error: {str(e)}\n\nPlease try again or contact support.",
                    thread_ts=thread_ts
                )
                return

            # Step 4: Format results
            try:
                formatted_output = self.result_formatter.format_results(results, intent)
            except Exception as e:
                logger.error(f"Error formatting results: {e}")
                say(
                    text=f"❌ Error formatting results: {str(e)}",
                    thread_ts=thread_ts
                )
                return

            # Step 5: Send response
            say(
                text=formatted_output,
                thread_ts=thread_ts
            )

            logger.info(f"Query processed successfully, returned {len(results)} rows")

        except Exception as e:
            logger.error(f"Unexpected error handling query: {e}", exc_info=True)
            try:
                say(
                    text=f"❌ Unexpected error: {str(e)}\n\nPlease try again or contact support.",
                    thread_ts=thread_ts if 'thread_ts' in locals() else None
                )
            except:
                pass  # If we can't even send error message, just log

    def _remove_bot_mention(self, text: str) -> str:
        """Remove @bot mention from text"""
        # Remove <@USERID> mentions
        import re
        text = re.sub(r'<@[A-Z0-9]+>', '', text)
        return text.strip()

    def start(self):
        """Start the bot in Socket Mode"""
        if not SLACK_APP_TOKEN:
            raise ValueError("SLACK_APP_TOKEN is required for Socket Mode. Please set it in .env file.")

        logger.info("Starting DSP Slack Bot in Socket Mode...")

        handler = SocketModeHandler(self.app, SLACK_APP_TOKEN)
        handler.start()


def create_bot() -> DSPSlackBot:
    """Factory function to create bot instance"""
    return DSPSlackBot()
