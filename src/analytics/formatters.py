"""
Result formatting for Slack output
Converts database results into human-readable text
"""
import pandas as pd
from typing import List, Dict, Any
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class ResultFormatter:
    """Formats query results for Slack display"""

    def format_results(self, results: List[Dict[str, Any]], intent: Dict[str, Any]) -> str:
        """
        Format query results into Slack-friendly text

        Args:
            results: List of result dictionaries from database
            intent: Original intent parameters

        Returns:
            Formatted string for Slack
        """
        try:
            if not results:
                return "No data found for your query. Try adjusting the date range or platform filter."

            # Convert to DataFrame for easier manipulation
            df = pd.DataFrame(results)

            # Generate summary header
            summary = self._generate_summary(df, intent)

            # Format data table
            table = self._format_table(df, intent)

            # Generate insights
            insights = self._generate_insights(df, intent)

            # Combine all parts
            output = f"{summary}\n\n{table}"

            if insights:
                output += f"\n\n{insights}"

            return output

        except Exception as e:
            logger.error(f"Error formatting results: {e}")
            return f"Error formatting results: {str(e)}"

    def _generate_summary(self, df: pd.DataFrame, intent: Dict[str, Any]) -> str:
        """Generate summary header with key metrics"""

        platforms = intent.get('platforms', [])
        platform_text = ", ".join([p.title() for p in platforms]) if platforms else "All Platforms"

        time_range = intent.get('time_range', {})
        start_date = time_range.get('start', 'N/A')
        end_date = time_range.get('end', 'N/A')

        summary_parts = [f"📊 **DSP Data Analysis**"]

        # Platform
        summary_parts.append(f"**Platform:** {platform_text}")

        # Date range
        summary_parts.append(f"**Period:** {start_date} to {end_date}")

        # Total metrics
        if 'total_spend' in df.columns:
            total_spend = df['total_spend'].sum()
            summary_parts.append(f"**Total Spend:** ${total_spend:,.2f}")

        if 'total_impressions' in df.columns:
            total_impressions = df['total_impressions'].sum()
            summary_parts.append(f"**Total Impressions:** {total_impressions:,}")

        if 'total_clicks' in df.columns:
            total_clicks = df['total_clicks'].sum()
            summary_parts.append(f"**Total Clicks:** {total_clicks:,}")

        # Overall CTR if we have clicks and impressions
        if 'total_clicks' in df.columns and 'total_impressions' in df.columns:
            total_clicks = df['total_clicks'].sum()
            total_impressions = df['total_impressions'].sum()
            if total_impressions > 0:
                ctr = (total_clicks / total_impressions) * 100
                summary_parts.append(f"**Overall CTR:** {ctr:.3f}%")

        summary_parts.append(f"**Rows:** {len(df)}")

        return "\n".join(summary_parts)

    def _format_table(self, df: pd.DataFrame, intent: Dict[str, Any]) -> str:
        """Format data as a table"""

        # Limit to top 20 rows for display
        max_rows = 20
        df_display = df.head(max_rows).copy()

        # Format currency columns
        currency_cols = [col for col in df_display.columns if 'spend' in col.lower()]
        for col in currency_cols:
            df_display[col] = df_display[col].apply(lambda x: f"${x:,.2f}" if pd.notna(x) else "N/A")

        # Format large number columns
        number_cols = [col for col in df_display.columns if any(x in col.lower() for x in ['impression', 'click', 'video', 'play'])]
        for col in number_cols:
            df_display[col] = df_display[col].apply(lambda x: f"{int(x):,}" if pd.notna(x) else "N/A")

        # Format percentage columns
        pct_cols = [col for col in df_display.columns if 'ctr' in col.lower() or 'rate' in col.lower()]
        for col in pct_cols:
            df_display[col] = df_display[col].apply(lambda x: f"{x:.3f}%" if pd.notna(x) else "N/A")

        # Format date columns
        date_cols = [col for col in df_display.columns if 'date' in col.lower() or col.lower() in ['week', 'month']]
        for col in date_cols:
            if df_display[col].dtype == 'object':
                # Already string format, just ensure it's clean
                pass
            else:
                df_display[col] = df_display[col].apply(lambda x: str(x).split()[0] if pd.notna(x) else "N/A")

        # Rename columns for better display
        column_rename = {
            'date': 'Date',
            'week': 'Week',
            'month': 'Month',
            'platform': 'Platform',
            'advertiser': 'Advertiser',
            'campaign': 'Campaign',
            'line_item': 'Line Item',
            'total_spend': 'Spend',
            'total_impressions': 'Impressions',
            'total_clicks': 'Clicks',
            'ctr_percentage': 'CTR',
            'total_video_plays': 'Video Plays',
            'total_video_completes': 'Video Completes'
        }

        df_display = df_display.rename(columns=column_rename)

        # Convert to markdown table
        table_str = df_display.to_markdown(index=False, tablefmt='simple')

        # Add truncation notice if needed
        if len(df) > max_rows:
            table_str += f"\n\n_Showing top {max_rows} of {len(df)} rows_"

        return f"```\n{table_str}\n```"

    def _generate_insights(self, df: pd.DataFrame, intent: Dict[str, Any]) -> str:
        """Generate insights from the data"""

        insights = []

        # Top performer
        if 'total_spend' in df.columns:
            # Identify the dimension column
            dimension_cols = [col for col in df.columns if col not in ['total_spend', 'total_impressions', 'total_clicks', 'ctr_percentage']]

            if dimension_cols:
                dim_col = dimension_cols[0]  # Use first dimension
                top_row = df.loc[df['total_spend'].idxmax()]
                insights.append(f"💡 **Top by Spend:** {top_row[dim_col]} - ${top_row['total_spend']:,.2f}")

        # Trend analysis (if we have dates)
        date_col = None
        for col in df.columns:
            if 'date' in col.lower() or col in ['week', 'month']:
                date_col = col
                break

        if date_col and 'total_spend' in df.columns and len(df) >= 2:
            # Calculate trend
            first_spend = df.iloc[-1]['total_spend']  # Oldest (if ordered desc)
            last_spend = df.iloc[0]['total_spend']    # Newest

            if first_spend > 0:
                change_pct = ((last_spend - first_spend) / first_spend) * 100
                trend_arrow = "📈" if change_pct > 0 else "📉"
                insights.append(f"{trend_arrow} **Trend:** {change_pct:+.1f}% change from first to last period")

        # CTR insight
        if 'ctr_percentage' in df.columns:
            avg_ctr = df['ctr_percentage'].mean()
            insights.append(f"🎯 **Average CTR:** {avg_ctr:.3f}%")

        return "\n".join(insights) if insights else ""
