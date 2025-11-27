#!/usr/bin/env python3
"""
Interactive CLI for testing DSP queries without Slack
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from src.database.connection import DatabaseConnection
from src.database.query_builder import QueryBuilder
from src.nlp.intent_extractor import IntentExtractor
from src.analytics.formatters import ResultFormatter
from src.config import ANTHROPIC_API_KEY


def process_query(user_query: str):
    """Process a single query and display results"""
    print("\n" + "="*70)
    print(f"Processing: '{user_query}'")
    print("="*70)

    try:
        # Step 1: Extract intent
        print("\n[1/4] Extracting intent with Claude AI...")
        extractor = IntentExtractor()
        intent = extractor.extract_intent(user_query)

        print(f"  ✓ Intent: {intent['intent']}")
        print(f"  ✓ Platforms: {intent.get('platforms', [])} (empty = all platforms)")
        print(f"  ✓ Metrics: {intent.get('metrics', [])}")
        print(f"  ✓ Time range: {intent.get('time_range', {})}")

        # Step 2: Build SQL query
        print("\n[2/4] Building SQL query...")
        builder = QueryBuilder()
        query, params = builder.build_query(intent)
        print("  ✓ Query built (parameterized for security)")

        # Step 3: Execute query
        print("\n[3/4] Executing query against database...")
        db = DatabaseConnection()
        results = db.execute_query(query, params)
        print(f"  ✓ Query executed successfully")
        print(f"  ✓ Returned {len(results)} rows")

        # Step 4: Format results
        print("\n[4/4] Formatting results...")
        formatter = ResultFormatter()
        formatted = formatter.format_results(results, intent)
        print("  ✓ Results formatted for display")

        # Display results
        print("\n" + "="*70)
        print("RESULTS")
        print("="*70)
        print(formatted)
        print("="*70)

    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        print("\nFull error:")
        traceback.print_exc()


def main():
    """Interactive CLI mode"""
    print("\n" + "="*70)
    print("DSP Data Prompter - Interactive Query Tool")
    print("="*70)

    # Check requirements
    print("\n✓ Checking requirements...")

    # Check database
    db = DatabaseConnection()
    if not db.test_connection():
        print("❌ Database connection failed. Check your DATABASE_URL in .env")
        sys.exit(1)
    print("  ✓ Database connected")

    # Check Claude API
    if not ANTHROPIC_API_KEY or ANTHROPIC_API_KEY == "sk-ant-your-api-key-here":
        print("❌ ANTHROPIC_API_KEY not set. Add it to .env file")
        sys.exit(1)
    print("  ✓ Claude API key configured")

    print("\n" + "="*70)
    print("Ready! You can now ask questions about DSP data.")
    print("="*70)
    print("\nExample queries:")
    print("  • Show me Beeswax spend last week")
    print("  • Compare spend across all platforms in January")
    print("  • What's the daily spend trend for Alkimi?")
    print("  • Total spend for each platform last 30 days")
    print("\nType 'quit' or 'exit' to stop\n")

    # Interactive loop
    while True:
        try:
            user_query = input("Your query: ").strip()

            if not user_query:
                continue

            if user_query.lower() in ['quit', 'exit', 'q']:
                print("\n👋 Goodbye!")
                break

            process_query(user_query)

        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!")
            break
        except EOFError:
            break


if __name__ == "__main__":
    main()
