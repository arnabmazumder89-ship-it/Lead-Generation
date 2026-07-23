from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import Dict, List
from ..core.time_utils import utcnow
from ..models.lead import Lead, LeadStatus
from ..schemas.analytics import AnalyticsOverview


class AnalyticsService:
    """Service for analytics operations."""
    
    @staticmethod
    def get_overview(db: Session) -> AnalyticsOverview:
        """Get analytics overview - matches API contract."""
        
        # Calculate conversion rate
        total_leads = db.query(Lead).count()
        converted_leads = db.query(Lead).filter(Lead.status == LeadStatus.CONVERTED).count()
        conversion_rate = (converted_leads / total_leads * 100) if total_leads > 0 else 0.0
        
        # Get lead counts by status
        lead_counts = {}
        for status in LeadStatus:
            count = db.query(Lead).filter(Lead.status == status).count()
            lead_counts[status.value] = count
        
        # Get time series data (last 30 days)
        time_series = []
        end_date = utcnow()
        start_date = end_date - timedelta(days=30)
        
        # Group leads by day
        for i in range(30):
            date = start_date + timedelta(days=i)
            next_date = date + timedelta(days=1)
            
            daily_count = db.query(Lead).filter(
                Lead.created_at >= date,
                Lead.created_at < next_date
            ).count()
            
            time_series.append({
                "date": date.strftime("%Y-%m-%d"),
                "count": daily_count
            })
        
        return AnalyticsOverview(
            conversion_rate=round(conversion_rate, 2),
            lead_counts=lead_counts,
            time_series=time_series
        )
    
    @staticmethod
    def get_conversion_rate_by_source(db: Session) -> List[Dict]:
        """Get conversion rates grouped by lead source - optimized with single query."""
        from sqlalchemy import func, case

        # Single optimized query instead of N+1 queries
        results = db.query(
            Lead.source,
            func.count(Lead.id).label('total'),
            func.sum(case((Lead.status == LeadStatus.CONVERTED, 1), else_=0)).label('converted')
        ).filter(
            Lead.source.isnot(None)
        ).group_by(Lead.source).all()
        
        output = []
        for row in results:
            conversion_rate = (row.converted / row.total * 100) if row.total > 0 else 0.0
            output.append({
                "source": row.source,
                "total_leads": row.total,
                "converted": row.converted,
                "conversion_rate": round(conversion_rate, 2)
            })
        
        # Sort by conversion rate descending
        output.sort(key=lambda x: x["conversion_rate"], reverse=True)
        return output
    
    @staticmethod
    def get_lead_score_distribution(db: Session) -> List[Dict]:
        """Get distribution of leads by lead score ranges - optimized."""
        from sqlalchemy import func, case
        
        ranges = [
            (0, 20, "Low (0-20)"),
            (21, 40, "Medium-Low (21-40)"),
            (41, 59, "Medium (41-59)"),
            (60, 80, "High (60-80)"),
            (81, 100, "Very High (81-100)")
        ]
        
        results = []
        for min_score, max_score, label in ranges:
            # Single query per range instead of two
            result = db.query(
                func.count(Lead.id).label('total'),
                func.sum(case((Lead.status == LeadStatus.CONVERTED, 1), else_=0)).label('converted')
            ).filter(
                Lead.lead_score >= min_score,
                Lead.lead_score <= max_score
            ).first()
            
            count = result.total or 0
            converted = result.converted or 0
            conversion_rate = (converted / count * 100) if count > 0 else 0.0
            
            results.append({
                "score_range": label,
                "count": count,
                "converted": converted,
                "conversion_rate": round(conversion_rate, 2)
            })
        
        return results
    
    @staticmethod
    def get_average_time_to_conversion(db: Session) -> Dict:
        """Calculate average time from lead creation to conversion using Activity records."""
        from ..models.activity import Activity, ActivityType
        
        # Find all conversion activities (status_change type with "converted" in content)
        conversion_activities = db.query(Activity).filter(
            Activity.activity_type == ActivityType.STATUS_CHANGE,
            Activity.content.ilike('%converted%')
        ).all()
        
        if not conversion_activities:
            # Return zero metrics if no conversions tracked via activities
            return {
                "average_days": 0,
                "median_days": 0,
                "total_conversions": 0
            }
        
        time_diffs = []
        for activity in conversion_activities:
            lead = db.query(Lead).filter(Lead.id == activity.lead_id).first()
            if lead and lead.created_at and activity.created_at:
                diff = (activity.created_at - lead.created_at).days
                if diff >= 0:  # Only count positive time differences
                    time_diffs.append(diff)
        
        if not time_diffs:
            return {
                "average_days": 0,
                "median_days": 0,
                "total_conversions": 0
            }
        
        avg_days = sum(time_diffs) / len(time_diffs)
        sorted_diffs = sorted(time_diffs)
        median_days = sorted_diffs[len(sorted_diffs) // 2]
        
        return {
            "average_days": round(avg_days, 1),
            "median_days": median_days,
            "total_conversions": len(time_diffs)
        }
