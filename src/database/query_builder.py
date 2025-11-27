"""
Safe SQL query builder using SQLAlchemy
Converts validated intent parameters into parameterized SQL queries
"""
from sqlalchemy import select, func, table, column, and_, or_, cast, Date
from datetime import datetime, timedelta
from typing import Dict, List, Any, Tuple
import logging

from src.config import PRIMARY_TABLE, ALLOWED_TABLES, MAX_RESULT_ROWS

logger = logging.getLogger(__name__)


class QueryBuilder:
    """Builds safe SQL queries from validated intent parameters"""

    def __init__(self):
        """Initialize query builder with table schema"""
        # Define the dsp_campaigns table structure
        self.dsp_table = table(
            PRIMARY_TABLE,
            column('id'),
            column('report_date'),
            column('advertiser_name'),
            column('campaign_name'),
            column('line_item_name'),
            column('creative_name'),
            column('impressions'),
            column('clicks'),
            column('ctr'),
            column('video_plays'),
            column('video_q1s'),
            column('video_midpoints'),
            column('video_q3s'),
            column('video_completes'),
            column('dsp_source'),
            column('spend'),
            column('insertion_order_name'),
            column('start_date'),
            column('end_date'),
            column('created_at'),
            column('updated_at')
        )

    def build_query(self, intent: Dict[str, Any]) -> Tuple[Any, Dict[str, Any]]:
        """
        Build SQL query from intent parameters

        Args:
            intent: Validated intent dictionary with:
                - platforms: List of platform names (dsp_source values)
                - metrics: List of metrics to aggregate
                - dimensions: List of dimensions to group by
                - time_range: Dict with start/end dates
                - aggregation: Type of aggregation (daily, weekly, monthly, total)
                - filters: Additional filters

        Returns:
            Tuple of (SQLAlchemy query object, parameters dict)
        """
        try:
            # Build SELECT clause
            select_cols = self._build_select_clause(intent)

            # Build WHERE clause
            conditions, params = self._build_where_clause(intent)

            # Build query
            query = select(*select_cols)

            if conditions:
                query = query.where(and_(*conditions))

            # Add GROUP BY if needed
            group_by_cols = self._get_group_by_columns(intent, select_cols)
            if group_by_cols:
                query = query.group_by(*group_by_cols)

            # Add ORDER BY
            query = self._add_order_by(query, intent)

            # Add LIMIT
            query = query.limit(MAX_RESULT_ROWS)

            logger.info(f"Built query with {len(conditions)} conditions and {len(select_cols)} columns")

            return query, params

        except Exception as e:
            logger.error(f"Error building query: {e}")
            raise ValueError(f"Failed to build query: {e}")

    def _build_select_clause(self, intent: Dict[str, Any]) -> List:
        """Build SELECT clause based on metrics and dimensions"""
        select_cols = []

        # Add dimensions
        dimensions = intent.get('dimensions', [])

        if 'report_date' in dimensions or 'date' in dimensions:
            aggregation = intent.get('aggregation', 'daily')

            if aggregation == 'daily':
                select_cols.append(self.dsp_table.c.report_date.label('date'))
            elif aggregation == 'weekly':
                # PostgreSQL: DATE_TRUNC('week', report_date)
                select_cols.append(
                    func.date_trunc('week', self.dsp_table.c.report_date).label('week')
                )
            elif aggregation == 'monthly':
                select_cols.append(
                    func.date_trunc('month', self.dsp_table.c.report_date).label('month')
                )

        if 'advertiser' in dimensions or 'advertiser_name' in dimensions:
            select_cols.append(self.dsp_table.c.advertiser_name.label('advertiser'))

        if 'campaign' in dimensions or 'campaign_name' in dimensions:
            select_cols.append(self.dsp_table.c.campaign_name.label('campaign'))

        if 'line_item' in dimensions or 'line_item_name' in dimensions:
            select_cols.append(self.dsp_table.c.line_item_name.label('line_item'))

        if 'platform' in dimensions or 'dsp_source' in dimensions:
            select_cols.append(self.dsp_table.c.dsp_source.label('platform'))

        # Add metrics (aggregated)
        metrics = intent.get('metrics', ['spend'])

        for metric in metrics:
            if metric == 'spend':
                select_cols.append(func.sum(self.dsp_table.c.spend).label('total_spend'))
            elif metric == 'impressions':
                select_cols.append(func.sum(self.dsp_table.c.impressions).label('total_impressions'))
            elif metric == 'clicks':
                select_cols.append(func.sum(self.dsp_table.c.clicks).label('total_clicks'))
            elif metric == 'ctr':
                # Calculate CTR: (total_clicks / total_impressions) * 100
                select_cols.append(
                    (func.sum(self.dsp_table.c.clicks).cast(float) /
                     func.nullif(func.sum(self.dsp_table.c.impressions), 0) * 100).label('ctr_percentage')
                )
            elif metric in ['video_plays', 'video_q1s', 'video_midpoints', 'video_q3s', 'video_completes']:
                col = getattr(self.dsp_table.c, metric)
                select_cols.append(func.sum(col).label(f'total_{metric}'))

        # If no dimensions, but we have metrics, it's a total aggregation
        if not dimensions and not select_cols:
            select_cols.append(func.sum(self.dsp_table.c.spend).label('total_spend'))

        return select_cols

    def _build_where_clause(self, intent: Dict[str, Any]) -> Tuple[List, Dict[str, Any]]:
        """Build WHERE clause with parameterized conditions"""
        conditions = []
        params = {}

        # Platform filter
        platforms = intent.get('platforms', [])
        if platforms:
            # Normalize platform names to lowercase
            normalized_platforms = [p.lower() for p in platforms]
            conditions.append(func.lower(self.dsp_table.c.dsp_source).in_(normalized_platforms))

        # Date range filter
        time_range = intent.get('time_range', {})
        if time_range:
            if 'start' in time_range and time_range['start']:
                start_date = time_range['start']
                if isinstance(start_date, str):
                    start_date = datetime.fromisoformat(start_date.replace('Z', '+00:00')).date()
                conditions.append(self.dsp_table.c.report_date >= start_date)
                params['start_date'] = start_date

            if 'end' in time_range and time_range['end']:
                end_date = time_range['end']
                if isinstance(end_date, str):
                    end_date = datetime.fromisoformat(end_date.replace('Z', '+00:00')).date()
                conditions.append(self.dsp_table.c.report_date <= end_date)
                params['end_date'] = end_date

        # Additional filters
        filters = intent.get('filters', [])
        for f in filters:
            field = f.get('field')
            operator = f.get('operator')
            value = f.get('value')

            if field == 'advertiser' or field == 'advertiser_name':
                if operator == '=':
                    conditions.append(func.lower(self.dsp_table.c.advertiser_name).like(f'%{value.lower()}%'))
            elif field == 'campaign' or field == 'campaign_name':
                if operator == '=':
                    conditions.append(func.lower(self.dsp_table.c.campaign_name).like(f'%{value.lower()}%'))

        return conditions, params

    def _get_group_by_columns(self, intent: Dict[str, Any], select_cols: List) -> List:
        """Determine GROUP BY columns"""
        group_by = []

        for col in select_cols:
            # Don't group by aggregations (SUM, etc.)
            col_str = str(col)
            if not any(agg in col_str.lower() for agg in ['sum(', 'count(', 'avg(', 'min(', 'max(']):
                group_by.append(col)

        return group_by

    def _add_order_by(self, query, intent: Dict[str, Any]):
        """Add ORDER BY clause"""
        # Default: order by date if present, else by spend descending
        dimensions = intent.get('dimensions', [])

        if 'report_date' in dimensions or 'date' in dimensions:
            aggregation = intent.get('aggregation', 'daily')
            if aggregation == 'daily':
                query = query.order_by(self.dsp_table.c.report_date.desc())
            elif aggregation == 'weekly':
                query = query.order_by(func.date_trunc('week', self.dsp_table.c.report_date).desc())
            elif aggregation == 'monthly':
                query = query.order_by(func.date_trunc('month', self.dsp_table.c.report_date).desc())
        else:
            # Order by spend descending
            query = query.order_by(func.sum(self.dsp_table.c.spend).desc())

        return query
