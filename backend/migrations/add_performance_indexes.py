"""Database migration script to add performance indexes."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine, text
from app.core.config import settings


def add_performance_indexes():
    """Add indexes to improve query performance at scale."""
    engine = create_engine(settings.DATABASE_URL)
    
    with engine.connect() as conn:
        # Lead indexes
        indexes = [
            # Leads table
            "CREATE INDEX IF NOT EXISTS idx_leads_tenant_id ON leads(tenant_id)",
            "CREATE INDEX IF NOT EXISTS idx_leads_status ON leads(status)",
            "CREATE INDEX IF NOT EXISTS idx_leads_email ON leads(email)",
            "CREATE INDEX IF NOT EXISTS idx_leads_created_at ON leads(created_at)",
            "CREATE INDEX IF NOT EXISTS idx_leads_source ON leads(source)",
            "CREATE INDEX IF NOT EXISTS idx_leads_tenant_status ON leads(tenant_id, status)",
            
            # Users table
            "CREATE INDEX IF NOT EXISTS idx_users_email ON users(email)",
            "CREATE INDEX IF NOT EXISTS idx_users_tenant ON users(tenant_id)",
            
            # Activities table
            "CREATE INDEX IF NOT EXISTS idx_activities_tenant ON activities(tenant_id)",
            "CREATE INDEX IF NOT EXISTS idx_activities_lead ON activities(lead_id)",
            "CREATE INDEX IF NOT EXISTS idx_activities_created ON activities(created_at)",
            "CREATE INDEX IF NOT EXISTS idx_activities_type ON activities(activity_type)",
            
            # Scrapers table
            "CREATE INDEX IF NOT EXISTS idx_scrapers_tenant ON scrapers(tenant_id)",
            "CREATE INDEX IF NOT EXISTS idx_scrapers_active ON scrapers(is_active)",
            "CREATE INDEX IF NOT EXISTS idx_scrapers_last_run ON scrapers(last_run)",
            
            # Scraper runs table
            "CREATE INDEX IF NOT EXISTS idx_scraper_runs_scraper ON scraper_runs(scraper_id)",
            "CREATE INDEX IF NOT EXISTS idx_scraper_runs_status ON scraper_runs(status)",
            "CREATE INDEX IF NOT EXISTS idx_scraper_runs_started ON scraper_runs(started_at)",
            
            # AI conversations table (if exists)
            "CREATE INDEX IF NOT EXISTS idx_ai_conversations_tenant ON ai_conversations(tenant_id)",
            "CREATE INDEX IF NOT EXISTS idx_ai_conversations_created ON ai_conversations(created_at)",
        ]
        
        for idx_sql in indexes:
            try:
                conn.execute(text(idx_sql))
                print(f"✅ Created index: {idx_sql.split('idx_')[1].split(' ON')[0]}")
            except Exception as e:
                print(f"⚠️  Index creation skipped (may already exist): {e}")
        
        conn.commit()
    
    print("\n✅ Performance indexes migration complete")


if __name__ == "__main__":
    add_performance_indexes()
