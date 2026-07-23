"""Scraper API endpoints for web scraping functionality."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from ..database.session import get_db
from ..core.dependencies import get_current_user, get_current_tenant
from ..models.user import User
from ..models.scraper import Scraper, ScraperRun
from ..schemas.scraper import (
    ScraperCreate,
    ScraperUpdate,
    ScraperResponse,
    ScraperRunRequest,
    ScraperRunResponse,
    ScraperTestRequest,
    ScraperListResponse
)
from ..services.web_scraper_service import WebScraperService
from ..services.lead_service import LeadService
from ..schemas.lead import LeadCreate

router = APIRouter(prefix="/scrapers", tags=["scrapers"])


@router.post("", response_model=ScraperResponse)
async def create_scraper(
    scraper_data: ScraperCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant_id: Optional[int] = Depends(get_current_tenant)
):
    """Create a new web scraper configuration."""
    # scrapers.tenant_id is NOT NULL, so refuse clearly rather than letting the
    # insert fail with an IntegrityError.
    if tenant_id is None:
        raise HTTPException(status_code=403, detail="User is not associated with a tenant")

    # Basic URL validation (just check format, not accessibility)
    if not scraper_data.target_url.startswith(('http://', 'https://')):
        raise HTTPException(status_code=400, detail="URL must start with http:// or https://")
    
    # Validate selectors exist
    if not scraper_data.selectors or len(scraper_data.selectors) == 0:
        raise HTTPException(status_code=400, detail="At least one selector is required")
    
    # Create scraper
    scraper = Scraper(
        tenant_id=tenant_id,
        created_by=current_user.id,
        **scraper_data.model_dump()
    )
    
    db.add(scraper)
    db.commit()
    db.refresh(scraper)
    
    return scraper


@router.get("", response_model=ScraperListResponse)
async def list_scrapers(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant_id: Optional[int] = Depends(get_current_tenant)
):
    """Get all scrapers for current tenant."""
    scrapers = db.query(Scraper).filter(
        Scraper.tenant_id == tenant_id
    ).order_by(Scraper.created_at.desc()).all()
    
    return ScraperListResponse(
        success=True,
        total=len(scrapers),
        scrapers=scrapers
    )


@router.get("/{scraper_id}", response_model=ScraperResponse)
async def get_scraper(
    scraper_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant_id: Optional[int] = Depends(get_current_tenant)
):
    """Get scraper by ID."""
    scraper = db.query(Scraper).filter(
        Scraper.id == scraper_id,
        Scraper.tenant_id == tenant_id
    ).first()
    
    if not scraper:
        raise HTTPException(status_code=404, detail="Scraper not found")
    
    return scraper


@router.put("/{scraper_id}", response_model=ScraperResponse)
async def update_scraper(
    scraper_id: int,
    scraper_data: ScraperUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant_id: Optional[int] = Depends(get_current_tenant)
):
    """Update scraper configuration."""
    scraper = db.query(Scraper).filter(
        Scraper.id == scraper_id,
        Scraper.tenant_id == tenant_id
    ).first()
    
    if not scraper:
        raise HTTPException(status_code=404, detail="Scraper not found")
    
    # Update fields
    update_data = scraper_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(scraper, field, value)
    
    scraper.updated_at = datetime.utcnow()
    
    db.commit()
    db.refresh(scraper)
    
    return scraper


@router.delete("/{scraper_id}")
async def delete_scraper(
    scraper_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant_id: Optional[int] = Depends(get_current_tenant)
):
    """Delete a scraper."""
    scraper = db.query(Scraper).filter(
        Scraper.id == scraper_id,
        Scraper.tenant_id == tenant_id
    ).first()
    
    if not scraper:
        raise HTTPException(status_code=404, detail="Scraper not found")
    
    db.delete(scraper)
    db.commit()
    
    return {"success": True, "message": "Scraper deleted"}


@router.post("/test", response_model=dict)
async def test_scraper_selectors(
    test_data: ScraperTestRequest,
    current_user: User = Depends(get_current_user)
):
    """Test CSS selectors on a URL without saving."""
    scraper_service = WebScraperService()
    result = scraper_service.test_selectors(test_data.url, test_data.selectors)
    return result


@router.post("/run", response_model=ScraperRunResponse)
async def run_scraper(
    run_request: ScraperRunRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant_id: Optional[int] = Depends(get_current_tenant)
):
    """Execute a scraper and optionally import results as leads."""
    # Get scraper
    scraper = db.query(Scraper).filter(
        Scraper.id == run_request.scraper_id,
        Scraper.tenant_id == tenant_id
    ).first()
    
    if not scraper:
        raise HTTPException(status_code=404, detail="Scraper not found")
    
    if not scraper.is_active:
        raise HTTPException(status_code=400, detail="Scraper is inactive")
    
    # Create run record
    run = ScraperRun(
        scraper_id=scraper.id,
        tenant_id=tenant_id,
        status="running",
        started_at=datetime.utcnow()
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    
    try:
        # Execute scraping
        scraper_service = WebScraperService()
        max_pages = run_request.max_pages or scraper.max_pages
        
        results = scraper_service.scrape_url(
            url=scraper.target_url,
            selectors=scraper.selectors,
            pagination_enabled=scraper.pagination_enabled,
            pagination_selector=scraper.pagination_selector,
            max_pages=max_pages
        )
        
        # Update run record
        run.status = "completed"
        run.completed_at = datetime.utcnow()
        run.pages_scraped = max_pages
        run.leads_found = len(results)
        run.results = results
        
        # Auto-import leads if enabled
        imported_count = 0
        if scraper.auto_import and results:
            import uuid
            batch_id = str(uuid.uuid4())
            
            for result in results:
                try:
                    # Map scraped data to lead fields (matching LeadCreate schema)
                    email = result.get('email')
                    if not email or '@' not in email:
                        # Generate placeholder email if none found
                        email = f"contact@{scraper.name.lower().replace(' ', '')}.com"
                    
                    lead_data = LeadCreate(
                        name=result.get('name', 'Unknown'),
                        email=email,
                        phone=result.get('phone', 'N/A'),
                        source=scraper.lead_source or 'web_scraper',
                        source_id=scraper.target_url,
                        import_batch_id=batch_id,
                        company_size=None,
                        extra_data={
                            "company_name": result.get('company', ''),
                            "scraper_id": scraper.id,
                            "scraper_name": scraper.name,
                            "scraped_at": str(datetime.utcnow()),
                            "target_url": scraper.target_url,
                            "notes": f"Imported from scraper: {scraper.name}",
                            "raw_data": result  # Store all scraped data
                        }
                    )
                    
                    LeadService.create_lead(db, lead_data, tenant_id)
                    imported_count += 1
                except Exception as e:
                    print(f"Error importing lead: {e}")
                    continue
        
        run.leads_imported = imported_count
        
        # Update scraper stats
        scraper.total_runs += 1
        scraper.total_leads_found += len(results)
        scraper.total_leads_imported += imported_count
        scraper.last_run = datetime.utcnow()
        
        db.commit()
        db.refresh(run)
        
        return run
        
    except Exception as e:
        # Update run as failed
        run.status = "failed"
        run.completed_at = datetime.utcnow()
        run.error_message = str(e)
        db.commit()
        
        raise HTTPException(status_code=500, detail=f"Scraping failed: {str(e)}")


@router.get("/{scraper_id}/runs", response_model=List[ScraperRunResponse])
async def get_scraper_runs(
    scraper_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant_id: Optional[int] = Depends(get_current_tenant)
):
    """Get execution history for a scraper."""
    # Verify scraper exists and belongs to tenant
    scraper = db.query(Scraper).filter(
        Scraper.id == scraper_id,
        Scraper.tenant_id == tenant_id
    ).first()
    
    if not scraper:
        raise HTTPException(status_code=404, detail="Scraper not found")
    
    runs = db.query(ScraperRun).filter(
        ScraperRun.scraper_id == scraper_id
    ).order_by(ScraperRun.created_at.desc()).limit(50).all()
    
    return runs


@router.get("/runs/{run_id}", response_model=ScraperRunResponse)
async def get_run_details(
    run_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant_id: Optional[int] = Depends(get_current_tenant)
):
    """Get details of a specific scraper run."""
    run = db.query(ScraperRun).filter(
        ScraperRun.id == run_id,
        ScraperRun.tenant_id == tenant_id
    ).first()
    
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    
    return run
