#!/usr/bin/env python3
"""
Script to explore the PostgreSQL database schema
"""
import psycopg2
import json

# Database connection details
DB_CONFIG = {
    'host': '150.241.247.14',
    'port': 5432,
    'database': 'adl_raw',
    'user': 'reporting_user',
    'password': 'Report2024!View#456',
    'sslmode': 'require'
}

def explore_schema():
    """Connect to database and explore schema"""

    try:
        print("Connecting to PostgreSQL database...")
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()

        print("✓ Connected successfully!\n")

        # Get all tables
        print("=" * 80)
        print("TABLES IN DATABASE")
        print("=" * 80)
        cur.execute("""
            SELECT table_schema, table_name
            FROM information_schema.tables
            WHERE table_schema NOT IN ('pg_catalog', 'information_schema')
            ORDER BY table_schema, table_name;
        """)
        tables = cur.fetchall()

        print(f"Found {len(tables)} tables:\n")
        for schema, table in tables:
            print(f"  {schema}.{table}")

        # Get detailed schema for each table
        print("\n" + "=" * 80)
        print("TABLE SCHEMAS")
        print("=" * 80)

        schema_info = {}

        for schema, table in tables:
            full_table = f"{schema}.{table}"
            print(f"\n{full_table}:")
            print("-" * 80)

            # Get columns
            cur.execute("""
                SELECT column_name, data_type, character_maximum_length, is_nullable
                FROM information_schema.columns
                WHERE table_schema = %s AND table_name = %s
                ORDER BY ordinal_position;
            """, (schema, table))

            columns = cur.fetchall()
            schema_info[full_table] = []

            for col_name, data_type, max_length, nullable in columns:
                length_info = f"({max_length})" if max_length else ""
                null_info = "NULL" if nullable == 'YES' else "NOT NULL"
                print(f"  - {col_name}: {data_type}{length_info} {null_info}")
                schema_info[full_table].append({
                    'name': col_name,
                    'type': data_type,
                    'nullable': nullable == 'YES'
                })

            # Get row count
            try:
                cur.execute(f'SELECT COUNT(*) FROM "{schema}"."{table}";')
                count = cur.fetchone()[0]
                print(f"\n  Row count: {count:,}")
            except Exception as e:
                print(f"\n  Row count: Unable to retrieve ({str(e)})")

            # Get sample row
            if count > 0:
                try:
                    cur.execute(f'SELECT * FROM "{schema}"."{table}" LIMIT 1;')
                    sample_row = cur.fetchone()
                    print(f"\n  Sample row (first few values):")
                    for i, (col_name, _, _, _) in enumerate(columns[:5]):  # Show first 5 columns
                        if i < len(sample_row):
                            value = sample_row[i]
                            # Truncate long values
                            if isinstance(value, str) and len(value) > 50:
                                value = value[:50] + "..."
                            print(f"    {col_name}: {value}")
                except Exception as e:
                    print(f"\n  Sample row: Unable to retrieve ({str(e)})")

        # Save schema info to JSON
        with open('database_schema.json', 'w') as f:
            json.dump(schema_info, f, indent=2)
        print("\n" + "=" * 80)
        print("Schema information saved to database_schema.json")
        print("=" * 80)

        # Look for DSP-related tables
        print("\n" + "=" * 80)
        print("DSP-RELATED TABLES")
        print("=" * 80)
        dsp_keywords = ['dsp', 'beeswax', 'alkimi', 'spend', 'campaign', 'advertiser', 'impression', 'click']

        dsp_tables = []
        for schema, table in tables:
            table_lower = table.lower()
            if any(keyword in table_lower for keyword in dsp_keywords):
                dsp_tables.append(f"{schema}.{table}")
                print(f"  ✓ {schema}.{table}")

        if not dsp_tables:
            print("  No tables with DSP-related keywords found.")
            print("  All tables listed above. Please identify which contain DSP data.")

        cur.close()
        conn.close()

        return schema_info

    except psycopg2.Error as e:
        print(f"Database error: {e}")
        return None
    except Exception as e:
        print(f"Error: {e}")
        return None

if __name__ == "__main__":
    explore_schema()
