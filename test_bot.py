#!/usr/bin/env python3
"""
Test script to verify bot functionality without Slack
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from src.database.connection import DatabaseConnection
from src.database.query_builder import QueryBuilder
from src.nlp.intent_extractor import IntentExtractor
from src.analytics.formatters import ResultFormatter


def test_database():
    """Test database connection"""
    print("\n" + "="*60)
    print("TEST 1: Database Connection")
    print("="*60)

    db = DatabaseConnection()
    if db.test_connection():
        print("✓ Database connection successful")
        return True
    else:
        print("✗ Database connection failed")
        return False


def test_query_builder():
    """Test query builder"""
    print("\n" + "="*60)
    print("TEST 2: Query Builder")
    print("="*60)

    intent = {
        "intent": "spend_analysis",
        "platforms": ["beeswax"],
        "metrics": ["spend"],
        "dimensions": [],
        "time_range": {
            "start": "2025-01-01",
            "end": "2025-01-31"
        },
        "aggregation": "total",
        "filters": []
    }

    builder = QueryBuilder()
    query, params = builder.build_query(intent)

    print("✓ Query built successfully")
    print(f"  Intent: {intent['intent']}")
    print(f"  Platforms: {intent['platforms']}")
    print(f"  Date range: {intent['time_range']['start']} to {intent['time_range']['end']}")
    return True


def test_end_to_end():
    """Test end-to-end query flow"""
    print("\n" + "="*60)
    print("TEST 3: End-to-End Query (requires Claude API key)")
    print("="*60)

    # Check if API key is set
    from src.config import ANTHROPIC_API_KEY
    if not ANTHROPIC_API_KEY or ANTHROPIC_API_KEY == "sk-ant-your-api-key-here":
        print("⚠ ANTHROPIC_API_KEY not set. Skipping this test.")
        print("  Set your Claude API key in .env to test intent extraction")
        return None

    try:
        # Test query
        user_query = "Show me Beeswax spend for January 2025"

        print(f"Query: '{user_query}'")
        print()

        # Step 1: Extract intent
        print("Step 1: Extracting intent with Claude...")
        extractor = IntentExtractor()
        intent = extractor.extract_intent(user_query)
        print(f"✓ Intent extracted: {intent['intent']}")
        print(f"  Platforms: {intent['platforms']}")
        print(f"  Metrics: {intent['metrics']}")
        print(f"  Date range: {intent['time_range']}")
        print()

        # Step 2: Build query
        print("Step 2: Building SQL query...")
        builder = QueryBuilder()
        query, params = builder.build_query(intent)
        print("✓ Query built successfully")
        print()

        # Step 3: Execute query
        print("Step 3: Executing query...")
        db = DatabaseConnection()
        results = db.execute_query(query, params)
        print(f"✓ Query executed, returned {len(results)} rows")
        print()

        # Step 4: Format results
        print("Step 4: Formatting results...")
        formatter = ResultFormatter()
        formatted = formatter.format_results(results, intent)
        print("✓ Results formatted")
        print()

        print("="*60)
        print("FORMATTED OUTPUT:")
        print("="*60)
        print(formatted)

        return True

    except Exception as e:
        print(f"✗ Error: {e}")
        return False


def main():
    """Run all tests"""
    print("\n" + "="*60)
    print("DSP Data Prompter - Test Suite")
    print("="*60)

    results = []

    # Test 1: Database
    results.append(("Database Connection", test_database()))

    # Test 2: Query Builder
    results.append(("Query Builder", test_query_builder()))

    # Test 3: End-to-end (requires API key)
    result = test_end_to_end()
    if result is not None:
        results.append(("End-to-End Query", result))

    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)

    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {name}")

    passed = sum(1 for _, r in results if r)
    total = len(results)

    print(f"\nPassed: {passed}/{total}")

    if passed == total:
        print("\n🎉 All tests passed! Bot is ready to use.")
        print("\nNext steps:")
        print("1. Add your Slack tokens to .env file")
        print("2. Run: python3 src/main.py")
    else:
        print("\n⚠ Some tests failed. Please check the errors above.")


if __name__ == "__main__":
    main()
