"""Background tasks for web scraping operations."""
from celery import Task
from typing import Dict, List
from sqlalchemy.orm import Session
from datetime import datetime

from ..core.celery_app import celery_app
from ..database.session import SessionLocal
from ..models.scraper import Scraper, ScraperRun
from ..services.web_scraper_service import WebScraperService
from ..services.scraper_runner import execute_scraper_run
from ..core.cache import cache, CacheKeys
from ..core.time_utils import utcnow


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
        started_at=utcnow(),
        leads_found=0,
        leads_imported=0
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    
    try:
        self.update_state(state="PROGRESS", meta={"status": "scraping", "run_id": run.id})

        # Same implementation the HTTP endpoint uses. The copy that lived here
        # built Lead(company=..., website=..., position=..., notes=...) — none
        # of which are columns — so it raised TypeError on the first record,
        # and wrote results to run.scraped_data, which is not a column either.
        outcome = execute_scraper_run(db, scraper, tenant_id, run, max_pages)

        cache.delete_pattern(CacheKeys.LEADS_LIST)
        cache.delete_pattern(CacheKeys.SCRAPER_LIST)

        return {
            "success": run.status != "failed",
            "run_id": run.id,
            "status": run.status,
            "pages_scraped": run.pages_scraped,
            "leads_found": run.leads_found,
            "leads_imported": run.leads_imported,
            "errors": [e.as_dict() for e in outcome.errors],
            "summary": outcome.summary(),
        }

    except Exception as e:
        run.status = "failed"
        run.completed_at = utcnow()
        run.error_message = str(e)
        db.commit()

        return {
            "success": False,
            "run_id": run.id,
            "error": str(e),
            "status": "failed",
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
        cutoff_date = utcnow() - timedelta(days=30)
        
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
