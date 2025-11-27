"""
Configuration file for DSP Data Prompter
"""
import os
from dotenv import load_dotenv

load_dotenv()

# Slack Configuration
SLACK_BOT_TOKEN = os.getenv("SLACK_BOT_TOKEN")
SLACK_APP_TOKEN = os.getenv("SLACK_APP_TOKEN")
SLACK_SIGNING_SECRET = os.getenv("SLACK_SIGNING_SECRET")

# Claude API
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")

# Database Configuration
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://reporting_user:Report2024!View#456@150.241.247.14:5432/adl_raw?sslmode=require")
DB_POOL_SIZE = 5
DB_POOL_MAX_OVERFLOW = 10
DB_POOL_TIMEOUT = 30  # seconds
QUERY_TIMEOUT_SECONDS = 30

# Schema Configuration - Based on dsp_campaigns table
# This table contains data from DSP, Beeswax, and other platforms
PRIMARY_TABLE = "dsp_campaigns"

ALLOWED_TABLES = {
    "dsp_campaigns": [
        "id",
        "report_date",
        "advertiser_name",
        "campaign_name",
        "line_item_name",
        "creative_name",
        "impressions",
        "clicks",
        "ctr",
        "video_plays",
        "video_q1s",
        "video_midpoints",
        "video_q3s",
        "video_completes",
        "dsp_source",  # This field contains: 'DSP', 'Beeswax', 'Alkimi', etc.
        "spend",
        "insertion_order_name",
        "start_date",
        "end_date",
        "created_at",
        "updated_at"
    ]
}

# DSP Source Platforms (values in dsp_source column)
# These are the actual platform names in the database
ALLOWED_PLATFORMS = ["dv360", "beeswax", "alkimi"]

# Platform aliases for user queries
PLATFORM_ALIASES = {
    "dsp": "dv360",
    "dv360": "dv360",
    "beeswax": "beeswax",
    "alkimi": "alkimi"
}

# Queryable Metrics
ALLOWED_METRICS = [
    "spend",
    "impressions",
    "clicks",
    "ctr",
    "video_plays",
    "video_q1s",
    "video_midpoints",
    "video_q3s",
    "video_completes"
]

# Queryable Dimensions
ALLOWED_DIMENSIONS = [
    "report_date",
    "advertiser_name",
    "campaign_name",
    "line_item_name",
    "creative_name",
    "dsp_source",
    "insertion_order_name"
]

# Query Limits
MAX_RESULT_ROWS = 1000
MAX_DAYS_RANGE = 365  # Maximum date range for queries

# Application Settings
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
ENABLE_QUERY_CONFIRMATION = os.getenv("ENABLE_QUERY_CONFIRMATION", "false").lower() == "true"
ENABLE_RESULT_CACHING = os.getenv("ENABLE_RESULT_CACHING", "false").lower() == "true"
CACHE_TTL_SECONDS = int(os.getenv("CACHE_TTL_SECONDS", "300"))  # 5 minutes

# Feature Flags
ENABLE_DEBUG_MODE = os.getenv("ENABLE_DEBUG_MODE", "false").lower() == "true"
