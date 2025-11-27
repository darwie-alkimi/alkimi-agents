"""
Natural language intent extraction using Claude API
Converts user queries into structured parameters
"""
import json
import logging
from typing import Dict, Any
from datetime import datetime, timedelta
import anthropic

from src.config import (
    ANTHROPIC_API_KEY,
    ALLOWED_PLATFORMS,
    ALLOWED_METRICS,
    ALLOWED_DIMENSIONS
)

logger = logging.getLogger(__name__)


class IntentExtractor:
    """Extracts structured intent from natural language queries"""

    def __init__(self):
        """Initialize Claude API client"""
        self.client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        self.system_prompt = self._build_system_prompt()

    def _build_system_prompt(self) -> str:
        """Build the system prompt for Claude"""
        return f"""You are a data analysis assistant for DSP advertising campaign data.
Your job is to extract structured query parameters from natural language questions about advertising spend and performance.

**Available Data:**
- Platforms (dsp_source): {', '.join(ALLOWED_PLATFORMS)}
- Metrics: {', '.join(ALLOWED_METRICS)}
- Dimensions: {', '.join(ALLOWED_DIMENSIONS)}

**Database Schema:**
- Table: dsp_campaigns
- Contains daily reports with spend, impressions, clicks, video metrics
- Date field: report_date (YYYY-MM-DD format)
- Platform field: dsp_source (values: dsp, beeswax, alkimi)

**Your Task:**
Extract structured parameters from the user's question and return ONLY a JSON object (no other text) with this exact structure:

{{
  "intent": "spend_analysis|trend_analysis|comparison|breakdown",
  "platforms": [],  // empty list means all platforms, otherwise ["beeswax", "alkimi", etc.]
  "metrics": ["spend"],  // default to spend if not specified
  "dimensions": [],  // what to group by: ["platform", "campaign", "advertiser", "date", etc.]
  "time_range": {{
    "start": "YYYY-MM-DD",  // calculate from relative terms like "last week", "this month"
    "end": "YYYY-MM-DD"
  }},
  "aggregation": "daily|weekly|monthly|total",  // default to total unless date is a dimension
  "filters": []  // additional filters like {{"field": "advertiser", "operator": "=", "value": "BASF"}}
}}

**Important Rules:**
1. Today's date is {datetime.now().date().isoformat()}
2. "Last week" = previous 7 days, "last month" = previous 30 days
3. "This week" = current week starting Monday, "this month" = current calendar month
4. Platform names should be lowercase: "beeswax", "alkimi", "dsp"
5. If user asks about "spend", default metrics to ["spend"]
6. If user asks for trends/over time, add "date" to dimensions
7. Return ONLY valid JSON, no markdown formatting, no explanations

**Examples:**

User: "Show me Beeswax spend last week"
Output: {{"intent": "spend_analysis", "platforms": ["beeswax"], "metrics": ["spend"], "dimensions": [], "time_range": {{"start": "{(datetime.now() - timedelta(days=7)).date().isoformat()}", "end": "{datetime.now().date().isoformat()}"}}, "aggregation": "total", "filters": []}}

User: "Compare spend across all platforms for November"
Output: {{"intent": "comparison", "platforms": [], "metrics": ["spend"], "dimensions": ["platform"], "time_range": {{"start": "2024-11-01", "end": "2024-11-30"}}, "aggregation": "total", "filters": []}}

User: "What's the daily spend trend for Alkimi this month?"
Output: {{"intent": "trend_analysis", "platforms": ["alkimi"], "metrics": ["spend"], "dimensions": ["date"], "time_range": {{"start": "2024-01-01", "end": "2024-01-31"}}, "aggregation": "daily", "filters": []}}

Return ONLY the JSON object."""

    def extract_intent(self, user_query: str) -> Dict[str, Any]:
        """
        Extract structured intent from user's natural language query

        Args:
            user_query: Natural language question from user

        Returns:
            Dictionary with extracted intent parameters
        """
        try:
            logger.info(f"Extracting intent from query: {user_query}")

            # Call Claude API
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",  # Using Claude Sonnet 4 (latest model)
                max_tokens=2048,
                temperature=0.1,  # Low temperature for consistent output
                system=self.system_prompt,
                messages=[{
                    "role": "user",
                    "content": user_query
                }]
            )

            # Extract response text
            response_text = response.content[0].text.strip()

            # Remove markdown code blocks if present
            if response_text.startswith("```"):
                response_text = response_text.split("```")[1]
                if response_text.startswith("json"):
                    response_text = response_text[4:]
            response_text = response_text.strip()

            # Parse JSON
            intent = json.loads(response_text)

            # Validate and normalize
            intent = self._validate_and_normalize(intent)

            logger.info(f"Extracted intent: {json.dumps(intent, indent=2)}")

            return intent

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse Claude response as JSON: {e}")
            logger.error(f"Response text: {response_text}")
            raise ValueError(f"Could not understand query. Please try rephrasing.")

        except Exception as e:
            logger.error(f"Error extracting intent: {e}")
            raise ValueError(f"Error processing query: {str(e)}")

    def _validate_and_normalize(self, intent: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and normalize extracted intent"""

        # Ensure required fields exist
        if 'metrics' not in intent or not intent['metrics']:
            intent['metrics'] = ['spend']  # Default to spend

        if 'platforms' not in intent:
            intent['platforms'] = []

        if 'dimensions' not in intent:
            intent['dimensions'] = []

        if 'aggregation' not in intent:
            # If date is in dimensions, default to daily
            if 'date' in intent['dimensions'] or 'report_date' in intent['dimensions']:
                intent['aggregation'] = 'daily'
            else:
                intent['aggregation'] = 'total'

        if 'filters' not in intent:
            intent['filters'] = []

        # Validate time_range
        if 'time_range' in intent and intent['time_range']:
            time_range = intent['time_range']

            # Convert string dates to date objects if needed
            if 'start' in time_range and isinstance(time_range['start'], str):
                try:
                    datetime.fromisoformat(time_range['start'])
                except ValueError:
                    logger.warning(f"Invalid start date: {time_range['start']}")
                    # Default to last 30 days
                    time_range['start'] = (datetime.now() - timedelta(days=30)).date().isoformat()

            if 'end' in time_range and isinstance(time_range['end'], str):
                try:
                    datetime.fromisoformat(time_range['end'])
                except ValueError:
                    logger.warning(f"Invalid end date: {time_range['end']}")
                    time_range['end'] = datetime.now().date().isoformat()

        else:
            # Default time range: last 30 days
            intent['time_range'] = {
                'start': (datetime.now() - timedelta(days=30)).date().isoformat(),
                'end': datetime.now().date().isoformat()
            }

        # Normalize platform names to lowercase
        if intent['platforms']:
            intent['platforms'] = [p.lower() for p in intent['platforms']]

        return intent
