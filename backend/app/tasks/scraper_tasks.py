"""Background tasks for web scraping operations."""
from celery import Task
from typing import Dict, List
from sqlalchemy.orm import Session
from datetime import datetime

from ..core.celery_app import celery_app
from ..database.session import SessionLocal
from ..models.scraper import Scraper, ScraperRun
from ..models.lead import Lead
from ..services.web_scraper_service import WebScraperService
from ..core.cache import cache, CacheKeys


class DatabaseTask(Task):
    """Base task with database session management."""
    _db = None

    @property
    def db(self) -> Session:
        if self._db is None:
            self._db = SessionLocal()
        return self._db

    def after_return(self, *args, **kwargs):
        if self._db is not None:
            self._db.close()
            self._db = None


@celery_app.task(base=DatabaseTask, bind=True, name="app.tasks.scraper.run_scraper")
def run_scraper_task(self, scraper_id: int, tenant_id: int, user_id: int, max_pages: int = None) -> Dict:
    """
    Background task to run web scraper.
    
    Args:
        scraper_id: ID of scraper to run
        tenant_id: Tenant ID for context
        user_id: User ID who triggered the scraper
        max_pages: Override max_pages setting
    
    Returns:
        Dict with run results
    """
    db = self.db
    
    # Get scraper
    scraper = db.query(Scraper).filter(
        Scraper.id == scraper_id,
        Scraper.tenant_id == tenant_id
    ).first()
    
    if not scraper:
        return {"success": False, "error": "Scraper not found"}
    
    # Create scraper run record
    run = ScraperRun(
        scraper_id=scraper_id,
        status="running",
        started_at=datetime.utcnow(),
        leads_found=0,
        leads_imported=0
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    
    try:
        # Update task state
        self.update_state(state='PROGRESS', meta={'status': 'scraping', 'run_id': run.id})
        
        # Run scraper
        scraper_service = WebScraperService()
        results = scraper_service.scrape_url(
            url=scraper.target_url,
            selectors=scraper.selectors,
            pagination_enabled=scraper.pagination_enabled,
            pagination_selector=scraper.pagination_selector,
            max_pages=max_pages or scraper.max_pages
        )
        
        # Update run with results
        run.leads_found = len(results)
        run.scraped_data = results
        
        # Auto-import leads if enabled
        imported_count = 0
        if scraper.auto_import and results:
            self.update_state(state='PROGRESS', meta={'status': 'importing', 'run_id': run.id})
            
            for item in results:
                # Check if lead already exists (by email)
                existing = None
                if 'email' in item and item['email']:
                    existing = db.query(Lead).filter(
                        Lead.tenant_id == tenant_id,
                        Lead.email == item['email']
                    ).first()
                
                if not existing:
                    # Create new lead
                    lead = Lead(
                        tenant_id=tenant_id,
                        name=item.get('name', 'Unknown'),
                        email=item.get('email'),
                        company=item.get('company'),
                        phone=item.get('phone'),
                        website=item.get('website'),
                        position=item.get('position'),
                        location=item.get('location'),
                        industry=item.get('industry'),
                        source=scraper.lead_source,
                        status='NEW',
                        notes=f"Imported from scraper: {scraper.name}"
                    )
                    db.add(lead)
                    imported_count += 1
            
            db.commit()
        
        # Update run as successful
        run.status = "completed"
        run.completed_at = datetime.utcnow()
        run.leads_imported = imported_count
        run.error_message = None
        
        # Update scraper stats
        scraper.last_run = datetime.utcnow()
        scraper.total_runs += 1
        scraper.total_leads_found += len(results)
        scraper.total_leads_imported += imported_count
        
        db.commit()
        
        # Invalidate cache
        cache.delete_pattern(CacheKeys.LEADS_LIST)
        cache.delete_pattern(CacheKeys.SCRAPER_LIST)
        
        return {
            "success": True,
            "run_id": run.id,
            "leads_found": len(results),
            "leads_imported": imported_count,
            "status": "completed"
        }
        
    except Exception as e:
        # Update run as failed
        run.status = "failed"
        run.completed_at = datetime.utcnow()
        run.error_message = str(e)
        db.commit()
        
        return {
            "success": False,
            "run_id": run.id,
            "error": str(e),
            "status": "failed"
        }


@celery_app.task(name="app.tasks.scraper.test_scraper_selectors")
def test_scraper_selectors_task(url: str, selectors: Dict[str, str]) -> Dict:
    """
    Background task to test scraper selectors.
    
    Args:
        url: URL to test
        selectors: CSS selectors to test
    
    Returns:
        Test results
    """
    scraper_service = WebScraperService()
    return scraper_service.test_selectors(url, selectors)


@celery_app.task(name="app.tasks.scraper.cleanup_old_runs")
def cleanup_old_scraper_runs() -> Dict:
    """
    Periodic task to cleanup old scraper runs (older than 30 days).
    
    Returns:
        Cleanup results
    """
    db = SessionLocal()
    try:
        from datetime import timedelta
        cutoff_date = datetime.utcnow() - timedelta(days=30)
        
        deleted = db.query(ScraperRun).filter(
            ScraperRun.started_at < cutoff_date
        ).delete()
        
        db.commit()
        
        return {
            "success": True,
            "deleted_runs": deleted
        }
    except Exception as e:
        db.rollback()
        return {
            "success": False,
            "error": str(e)
        }
    finally:
        db.close()
