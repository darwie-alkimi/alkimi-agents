# DSP Data Prompter - Slack Bot

A Slack bot that enables natural language querying of DSP advertising campaign data from PostgreSQL. Ask questions in plain English and get formatted insights about spend, impressions, clicks, and more across DSP, Beeswax, and Alkimi platforms.

## Features

- **Natural Language Queries**: Ask questions in plain English
- **Multi-Platform Support**: Query data from DSP, Beeswax, and Alkimi
- **Spend Analysis**: Track spending across campaigns, advertisers, and time periods
- **Trend Analysis**: View daily, weekly, or monthly trends
- **Secure**: SQL injection protection with parameterized queries and read-only database access
- **Slack Integration**: Responds to @mentions, DMs, and slash commands

## Example Queries

```
@dsp-bot Show me Beeswax spend last week
@dsp-bot Compare spend across all platforms this month
@dsp-bot What's the daily spend trend for Alkimi in November?
@dsp-bot Total impressions and clicks for BASF campaigns
@dsp-bot Show me top campaigns by spend for Beeswax last 30 days
```

## Prerequisites

- Python 3.9+
- PostgreSQL database access
- Slack workspace with admin permissions
- Anthropic API key (Claude)

## Setup Instructions

### 1. Database Connection

The bot connects to:
- **Host**: 150.241.247.14
- **Port**: 5432
- **Database**: adl_raw
- **Table**: dsp_campaigns
- **SSL**: Required

Database connection is already configured in `.env.example`.

### 2. Slack App Setup

You need workspace admin to create the Slack app:

1. Go to https://api.slack.com/apps
2. Click **"Create New App"** → **"From scratch"**
3. Name it **"DSP Data Agent"** and select your workspace
4. Configure **OAuth & Permissions**:
   - Add Bot Token Scopes:
     - `app_mentions:read`
     - `chat:write`
     - `channels:history`
     - `im:history`
5. Configure **Event Subscriptions**:
   - Enable Events
   - Subscribe to bot events:
     - `app_mention`
     - `message.im`
6. Enable **Socket Mode**:
   - Go to Socket Mode settings
   - Enable Socket Mode
   - Create an App-Level Token with `connections:write` scope
   - Copy this as `SLACK_APP_TOKEN`
7. **Install App** to your workspace
8. Copy **Bot User OAuth Token** as `SLACK_BOT_TOKEN`
9. Copy **Signing Secret** as `SLACK_SIGNING_SECRET`

### 3. Installation

```bash
# Clone or navigate to project directory
cd dsp-data-prompter

# Create virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create .env file from example
cp .env.example .env

# Edit .env and add your credentials
nano .env  # or use your favorite editor
```

### 4. Configure Environment Variables

Edit `.env` and add:

```bash
# Slack tokens from step 2
SLACK_BOT_TOKEN=xoxb-your-token-here
SLACK_APP_TOKEN=xapp-your-token-here
SLACK_SIGNING_SECRET=your-secret-here

# Your Claude API key
ANTHROPIC_API_KEY=sk-ant-your-key-here

# Database connection (already configured)
DATABASE_URL=postgresql://reporting_user:Report2024!View#456@150.241.247.14:5432/adl_raw?sslmode=require
```

### 5. Test Database Connection

```bash
python3 explore_schema.py
```

You should see the database tables and schema information.

### 6. Run the Bot

```bash
python3 src/main.py
```

You should see:

```
============================================================
DSP Data Prompter - Slack Bot
============================================================
✓ Environment variables configured
✓ Database connection successful
✓ Bot initialized successfully

🤖 DSP Slack Bot is starting...
============================================================

The bot is now running and will respond to:
  • @mentions in channels
  • Direct messages
  • /dsp slash command (if configured)

Press Ctrl+C to stop the bot
```

### 7. Test in Slack

1. Invite the bot to a channel: `/invite @DSP Data Agent`
2. Ask a question: `@DSP Data Agent Show me Beeswax spend last week`
3. Or DM the bot directly

## Project Structure

```
dsp-data-prompter/
├── src/
│   ├── main.py                    # Entry point
│   ├── config.py                  # Configuration
│   ├── slack/
│   │   └── bot.py                 # Slack bot logic
│   ├── nlp/
│   │   └── intent_extractor.py   # Claude API integration
│   ├── database/
│   │   ├── connection.py          # DB connection pooling
│   │   └── query_builder.py      # Safe SQL generation
│   └── analytics/
│       └── formatters.py          # Result formatting
├── requirements.txt               # Python dependencies
├── .env.example                   # Environment template
├── explore_schema.py              # Schema exploration tool
└── README.md                      # This file
```

## Database Schema

The bot queries the `dsp_campaigns` table with:

**Metrics:**
- `spend` - Campaign spend
- `impressions` - Ad impressions
- `clicks` - Ad clicks
- `ctr` - Click-through rate
- `video_plays`, `video_q1s`, `video_midpoints`, `video_q3s`, `video_completes` - Video metrics

**Dimensions:**
- `report_date` - Date of the report
- `dsp_source` - Platform (dsp, beeswax, alkimi)
- `advertiser_name` - Advertiser
- `campaign_name` - Campaign
- `line_item_name` - Line item
- `creative_name` - Creative

## How It Works

1. **User asks question** in natural language
2. **Claude API** extracts structured intent (platforms, metrics, date range, etc.)
3. **Query Builder** generates safe parameterized SQL
4. **Database** executes query with timeout protection
5. **Formatter** converts results to readable tables and insights
6. **Slack** displays formatted response

## Security

- **SQL Injection Protection**: Multi-layer protection with parameterized queries, table/column whitelisting, and validation
- **Read-Only Access**: Database user has SELECT-only permissions
- **Query Timeout**: 30-second timeout prevents long-running queries
- **Rate Limiting**: Can be enabled in config

## Troubleshooting

### Bot doesn't respond in Slack

- Check that bot is invited to the channel
- Verify `SLACK_BOT_TOKEN` and `SLACK_APP_TOKEN` are correct
- Ensure Socket Mode is enabled in Slack app settings
- Check bot logs in `dsp_bot.log`

### Database connection fails

- Verify network access to 150.241.247.14:5432
- Ensure SSL mode is enabled (`sslmode=require` in DATABASE_URL)
- Check credentials are correct
- Test with: `python3 explore_schema.py`

### Claude API errors

- Verify `ANTHROPIC_API_KEY` is valid
- Check API usage limits at https://console.anthropic.com/
- Ensure you have credits/billing configured

### "No data found" responses

- Check the date range - try "last 7 days" instead of specific dates
- Verify platform name: "beeswax", "alkimi", or "dsp" (lowercase)
- Check that data exists for the time period: `python3 explore_schema.py`

## Cost Estimation

- **Claude API**: ~$0.005 per query, ~$30/month for 200 queries/day
- **Infrastructure**: $0 if running locally, or $20-40/month for cloud hosting
- **Total**: $30-70/month

## Development

### Running in Development Mode

```bash
# Enable debug logging
export ENABLE_DEBUG_MODE=true
export LOG_LEVEL=DEBUG

python3 src/main.py
```

### Testing Queries

You can test the query flow without Slack:

```python
from src.nlp.intent_extractor import IntentExtractor
from src.database.query_builder import QueryBuilder
from src.database.connection import DatabaseConnection

# Extract intent
extractor = IntentExtractor()
intent = extractor.extract_intent("Show me Beeswax spend last week")

# Build query
builder = QueryBuilder()
query, params = builder.build_query(intent)

# Execute
db = DatabaseConnection()
results = db.execute_query(query, params)

print(f"Found {len(results)} results")
```

## Deployment Options

### Option 1: Local Machine

Run `python3 src/main.py` on your computer. Bot runs as long as machine is on.

### Option 2: Docker Container

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["python3", "src/main.py"]
```

```bash
docker build -t dsp-bot .
docker run -d --env-file .env dsp-bot
```

### Option 3: Cloud Hosting

Deploy to:
- AWS ECS/Fargate
- Google Cloud Run
- DigitalOcean App Platform
- Heroku

## Support

For issues or questions:
1. Check `dsp_bot.log` for error messages
2. Verify all credentials in `.env`
3. Test database connection with `explore_schema.py`
4. Ensure Slack app is properly configured

## License

Internal use only.
