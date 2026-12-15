from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from datetime import datetime
import uuid

from ..database.session import get_db
from ..schemas.lead import LeadCreate, BulkLeadCreate
from ..services.lead_service import LeadService
from ..services.lead_identity import content_hash, placeholder_email
from ..core.dependencies import get_current_user, get_current_tenant
from ..models.user import User
from ..integrations.platform_integrations import (
    get_available_platforms,
    search_all_platforms,
    fetch_apollo_leads,
    fetch_upwork_leads,
    fetch_freelancer_leads,
    fetch_remoteok_leads,
    fetch_weworkremotely_leads,
    import_linkedin_csv,
    ApolloIntegration,
    LinkedInIntegration
)
from ..integrations.n8n_webhook import N8nWebhook
from ..core.time_utils import utcnow



def platform_lead_to_create(record: Dict[str, Any], batch_id: str) -> LeadCreate:
    """Map a platform integration's dict onto LeadCreate, safely.

    Every search endpoint used to do `LeadCreate(**record)` directly. That
    breaks the moment a source has no email for a record — Google Places never
    returns one, so its transforms hardcode `"email": ""`, EmailStr rejected it,
    and auto_import raised a ValidationError before importing anything.

    A record with no contact still needs a stable, unique address so repeat
    searches deduplicate instead of inserting the same business twice; the
    placeholder is derived from the platform's own id where there is one.
    """
    email = str(record.get("email") or "").strip()
    source = str(record.get("source") or "manual")
    source_id = str(record.get("source_id") or "").strip()
    extra = dict(record.get("extra_data") or {})

    if "@" not in email:
        identity = source_id or f"{source}:{content_hash(record)}"
        # Prefer the business's own website domain so the address stays
        # traceable; otherwise the shared sentinel domain.
        email = placeholder_email(identity, extra.get("website", ""))
        extra["email_is_placeholder"] = True

    size = record.get("company_size")
    try:
        company_size = int(size) if size not in (None, "") else None
    except (TypeError, ValueError):
        company_size = None

    return LeadCreate(
        name=str(record.get("name") or "Unknown"),
        email=email,
        phone=str(record.get("phone") or "N/A"),
        source=source,
        company_size=company_size,
        source_id=source_id or None,
        import_batch_id=batch_id,
        extra_data=extra,
    )


router = APIRouter(prefix="/platforms", tags=["platforms"])


# ========== Schemas ==========

class PlatformSearchRequest(BaseModel):
    """Request to search platforms for leads."""
    platforms: List[str]  # e.g., ["apollo", "upwork", "freelancer"]
    query: str = "automation engineer"
    max_results_per_platform: int = 50
    auto_import: bool = True  # Automatically import found leads


class PlatformSearchResponse(BaseModel):
    """Response from platform search."""
    success: bool
    platforms_searched: List[str]
    total_leads_found: int
    total_leads_imported: int
    results_by_platform: Dict[str, int]
    import_batch_id: Optional[str] = None
    # Per-platform failures. Previously these only reached the server console,
    # so a search could report success while several of its sources were
    # blocked and the caller had no way to tell.
    platform_errors: Dict[str, Dict[str, str]] = {}
    message: str


class LinkedInCSVUpload(BaseModel):
    """LinkedIn CSV file upload (base64 or path)."""
    csv_data: str  # Base64 encoded CSV or file path
    auto_import: bool = True


class ApolloSearchRequest(BaseModel):
    """Apollo.io specific search."""
    titles: List[str] = ["CEO", "CTO", "VP Sales"]
    company_sizes: List[str] = ["11-50", "51-200", "201-500"]
    industries: Optional[List[str]] = None
    locations: Optional[List[str]] = None
    max_pages: int = 1
    auto_import: bool = True


class LinkedInSearchRequest(BaseModel):
    """LinkedIn search using Proxycurl or Phantombuster."""
    keyword: Optional[str] = None  # For Proxycurl search
    search_url: Optional[str] = None  # For Phantombuster (Sales Navigator URL)
    max_results: int = 100
    auto_import: bool = True
    provider: str = "proxycurl"  # "proxycurl" or "phantombuster"


class LinkedInEnrichRequest(BaseModel):
    """LinkedIn profile enrichment."""
    linkedin_url: str
    create_lead: bool = True  # Auto-create lead from enriched data


class GoogleSearchRequest(BaseModel):
    """Google Custom Search API request."""
    query: str = "software companies"
    num_results: int = 10
    site_filter: Optional[str] = None  # e.g., "linkedin.com"
    auto_import: bool = True


class YellowPagesSearchRequest(BaseModel):
    """Yellow Pages business search request (FREE - no API key needed)."""
    term: str = "restaurants"
    location: str = "San Francisco, CA"
    limit: int = 30
    auto_import: bool = True


class GoogleMapsSearchRequest(BaseModel):
    """Google Maps Places API business search request."""
    query: str = "restaurants"
    location: Optional[str] = "New York, NY"  # City, state, or address
    radius: int = 50000  # meters (max 50km)
    limit: int = 60  # max 60 results from Google Maps API
    auto_import: bool = True


# ========== Endpoints ==========

@router.get("/list")
async def list_platforms(current_user: User = Depends(get_current_user)):
    """
    Get list of all available lead generation platforms and their status.
    
    Returns:
        Dict of platforms with configuration status, features, and tier
    """
    platforms = get_available_platforms()
    
    # Add statistics
    configured_count = sum(1 for p in platforms.values() if p["configured"])
    
    return {
        "success": True,
        "total_platforms": len(platforms),
        "configured_platforms": configured_count,
        "platforms": platforms,
        "categories": {
            "B2B Prospecting": ["apollo", "linkedin"],
            "Website Search": ["google_search"],
            "Local Business": ["google_maps", "yellow_pages"],
            "Developer Search": ["github", "devto"],
            "Designer Community": ["dribbble"],
            "Community Search": ["reddit"],
            "Startup Discovery": ["producthunt"],
            "Freelance Marketplace": ["upwork", "freelancer", "fiverr"],
            "Remote Jobs": ["remoteok", "weworkremotely"],
            "Startup Jobs": ["wellfound", "ycombinator"],
            "Tech Jobs": ["stackoverflow", "hackernews"],
            "General Jobs": ["indeed"]
        }
    }


@router.post("/search-all-no-ai", response_model=PlatformSearchResponse)
async def search_all_platforms_no_ai(
    request: PlatformSearchRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant_id: Optional[int] = Depends(get_current_tenant)
):
    """
    Search multiple platforms for leads WITHOUT AI assistance.
    
    This endpoint performs traditional keyword-based search across configured platforms:
    - Apollo.io
    - LinkedIn (Proxycurl/Phantombuster)
    - Upwork
    - Freelancer
    - RemoteOK
    - WeWorkRemotely
    
    No AI is used for searching - only direct platform API calls with your query.
    Use /ai/analyze-found-leads endpoint afterwards to analyze results with AI.
    
    Example:
        {
            "platforms": ["apollo", "upwork", "linkedin"],
            "query": "software engineer automation",
            "max_results_per_platform": 50,
            "auto_import": true
        }
    """
    # Validate platforms
    available = get_available_platforms()
    invalid_platforms = [p for p in request.platforms if p not in available]
    if invalid_platforms:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid platforms: {invalid_platforms}"
        )
    
    # Check which platforms are configured
    unconfigured = [p for p in request.platforms if not available[p]["configured"]]
    if unconfigured:
        return PlatformSearchResponse(
            success=False,
            platforms_searched=[],
            total_leads_found=0,
            total_leads_imported=0,
            results_by_platform={},
            message=f"⚠️ Platforms not configured: {', '.join(unconfigured)}. Check API keys in .env"
        )
    
    # Execute search WITHOUT AI - direct keyword search
    print(f"Searching platforms WITHOUT AI: {request.platforms}")
    print(f"Search query (keyword-based): {request.query}")
    
    batch_id = str(uuid.uuid4())
    
    platform_errors: Dict[str, Dict[str, str]] = {}
    results = search_all_platforms(
        query=request.query,
        platforms=request.platforms,
        max_results_per_platform=request.max_results_per_platform,
        errors=platform_errors,
    )
    
    # Count results
    total_found = sum(len(leads) for leads in results.values())
    results_count = {platform: len(leads) for platform, leads in results.items()}
    
    print(f"Platform search results (NO AI): {results_count}")
    
    # Import if requested
    total_imported = 0
    if request.auto_import and total_found > 0:
        all_leads = []
        for platform, platform_leads in results.items():
            for lead_data in platform_leads:
                all_leads.append(platform_lead_to_create(lead_data, batch_id))
        
        if all_leads:
            bulk_data = BulkLeadCreate(
                leads=all_leads,
                skip_duplicates=True,
                import_batch_id=batch_id
            )
            
            import_result = LeadService.bulk_import_leads(db, bulk_data, tenant_id or 1)
            total_imported = import_result.imported
            
            # Trigger webhook for bulk import
            background_tasks.add_task(
                N8nWebhook.trigger_event,
                event="platform_search_completed",
                data={
                    "batch_id": batch_id,
                    "platforms": request.platforms,
                    "total_found": total_found,
                    "total_imported": total_imported,
                    "results": results_count,
                    "ai_used": False
                }
            )
    
    return PlatformSearchResponse(
        success=True,
        platforms_searched=request.platforms,
        total_leads_found=total_found,
        total_leads_imported=total_imported,
        results_by_platform=results_count,
        import_batch_id=batch_id,
        platform_errors=platform_errors,
        message=(
            f"Found {total_found} leads across {len(request.platforms)} platforms (NO AI). "
            f"Imported {total_imported} new leads."
            + (
                f" {len(platform_errors)} platform(s) failed: "
                + ", ".join(f"{k} ({v['kind']})" for k, v in platform_errors.items())
                if platform_errors
                else ""
            )
        )
    )


@router.post("/search", response_model=PlatformSearchResponse)
async def search_platforms(
    request: PlatformSearchRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant_id: Optional[int] = Depends(get_current_tenant)
):
    """
    Search multiple platforms simultaneously for leads.
    
    Features:
    - Search Apollo, Upwork, Freelancer, RemoteOK, WeWorkRemotely, etc.
    - Auto-import leads to database
    - Automatic deduplication
    - Batch tracking
    
    Example:
        {
            "platforms": ["apollo", "upwork", "remoteok"],
            "query": "automation engineer",
            "max_results_per_platform": 50,
            "auto_import": true
        }
    """
    # Validate platforms
    available = get_available_platforms()
    invalid_platforms = [p for p in request.platforms if p not in available]
    if invalid_platforms:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid platforms: {invalid_platforms}"
        )
    
    # Check configuration
    unconfigured = [p for p in request.platforms if not available[p]["configured"]]
    if unconfigured:
        return PlatformSearchResponse(
            success=False,
            platforms_searched=[],
            total_leads_found=0,
            total_leads_imported=0,
            results_by_platform={},
            message=f"Platforms not configured: {unconfigured}. Please configure API keys or enable these platforms."
        )
    
    # Search platforms
    platform_errors: Dict[str, Dict[str, str]] = {}
    results = search_all_platforms(
        query=request.query,
        platforms=request.platforms,
        max_results_per_platform=request.max_results_per_platform,
        errors=platform_errors,
    )
    
    # Count total leads found
    total_found = sum(len(leads) for leads in results.values())
    results_count = {platform: len(leads) for platform, leads in results.items()}
    
    # Import leads if requested
    total_imported = 0
    batch_id = None
    
    if request.auto_import and total_found > 0:
        batch_id = str(uuid.uuid4())
        all_leads = []
        
        for platform, platform_leads in results.items():
            for lead_data in platform_leads:
                all_leads.append(platform_lead_to_create(lead_data, batch_id))
        
        if all_leads:
            bulk_data = BulkLeadCreate(
                leads=all_leads,
                skip_duplicates=True,
                import_batch_id=batch_id
            )
            
            import_result = LeadService.bulk_import_leads(db, bulk_data, tenant_id or 1)
            total_imported = import_result.imported
            
            # Trigger webhook for bulk import
            background_tasks.add_task(
                N8nWebhook.trigger_event,
                event="platform_search_completed",
                data={
                    "batch_id": batch_id,
                    "platforms": request.platforms,
                    "total_found": total_found,
                    "total_imported": total_imported,
                    "results": results_count
                }
            )
    
    return PlatformSearchResponse(
        success=True,
        platforms_searched=request.platforms,
        total_leads_found=total_found,
        total_leads_imported=total_imported,
        results_by_platform=results_count,
        import_batch_id=batch_id,
        platform_errors=platform_errors,
        message=(
            f"Found {total_found} leads across {len(request.platforms)} platforms. "
            f"Imported {total_imported} new leads."
            + (
                f" {len(platform_errors)} platform(s) failed: "
                + ", ".join(f"{k} ({v['kind']})" for k, v in platform_errors.items())
                if platform_errors
                else ""
            )
        )
    )


@router.post("/apollo/search")
async def search_apollo(
    request: ApolloSearchRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant_id: Optional[int] = Depends(get_current_tenant)
):
    """
    Search Apollo.io specifically with advanced filters.
    
    Requires: APOLLO_API_KEY environment variable
    
    Example:
        {
            "titles": ["CEO", "CTO", "VP Engineering"],
            "company_sizes": ["51-200", "201-500"],
            "max_pages": 2,
            "auto_import": true
        }
    """
    try:
        apollo = ApolloIntegration()
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    # Search Apollo
    all_leads = []
    for page in range(1, request.max_pages + 1):
        leads = apollo.search_people(
            titles=request.titles,
            company_sizes=request.company_sizes,
            page=page,
            per_page=100
        )
        all_leads.extend(leads)
    
    # Import if requested
    imported = 0
    batch_id = None
    
    if request.auto_import and all_leads:
        batch_id = str(uuid.uuid4())
        lead_creates = [LeadCreate(**lead) for lead in all_leads]
        
        bulk_data = BulkLeadCreate(
            leads=lead_creates,
            skip_duplicates=True,
            import_batch_id=batch_id
        )
        
        import_result = LeadService.bulk_import_leads(db, bulk_data, tenant_id or 1)
        imported = import_result.imported
    
    return {
        "success": True,
        "platform": "apollo",
        "total_found": len(all_leads),
        "total_imported": imported,
        "import_batch_id": batch_id,
        "search_params": {
            "titles": request.titles,
            "company_sizes": request.company_sizes,
            "pages": request.max_pages
        }
    }


@router.post("/upwork/search")
async def search_upwork(
    query: str = "automation crm",
    min_budget: float = 1000,
    auto_import: bool = True,
    background_tasks: BackgroundTasks = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant_id: Optional[int] = Depends(get_current_tenant)
):
    """
    Search Upwork for high-value client opportunities.
    
    Example: POST /api/platforms/upwork/search?query=sales+automation&min_budget=2000
    """
    from ..integrations.platform_integrations import UpworkIntegration
    
    leads = UpworkIntegration.parse_rss_feed(
        search_query=query,
        min_budget=min_budget
    )
    
    imported = 0
    batch_id = None
    
    if auto_import and leads:
        batch_id = str(uuid.uuid4())
        lead_creates = [platform_lead_to_create(lead, batch_id) for lead in leads]
        
        bulk_data = BulkLeadCreate(
            leads=lead_creates,
            skip_duplicates=True,
            import_batch_id=batch_id
        )
        
        import_result = LeadService.bulk_import_leads(db, bulk_data, tenant_id or 1)
        imported = import_result.imported
    
    return {
        "success": True,
        "platform": "upwork",
        "total_found": len(leads),
        "total_imported": imported,
        "import_batch_id": batch_id
    }


@router.post("/freelancer/search")
async def search_freelancer(
    query: str = "automation crm",
    min_budget: float = 500,
    auto_import: bool = True,
    background_tasks: BackgroundTasks = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant_id: Optional[int] = Depends(get_current_tenant)
):
    """
    Search Freelancer.com for project opportunities.
    
    Example: POST /api/platforms/freelancer/search?query=python+automation
    """
    leads = fetch_freelancer_leads(search_query=query)
    
    imported = 0
    batch_id = None
    
    if auto_import and leads:
        batch_id = str(uuid.uuid4())
        lead_creates = [platform_lead_to_create(lead, batch_id) for lead in leads]
        
        bulk_data = BulkLeadCreate(
            leads=lead_creates,
            skip_duplicates=True,
            import_batch_id=batch_id
        )
        
        import_result = LeadService.bulk_import_leads(db, bulk_data, tenant_id or 1)
        imported = import_result.imported
    
    return {
        "success": True,
        "platform": "freelancer",
        "total_found": len(leads),
        "total_imported": imported,
        "import_batch_id": batch_id
    }


@router.post("/remoteok/search")
async def search_remoteok(
    tag: str = "dev",
    auto_import: bool = True,
    background_tasks: BackgroundTasks = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant_id: Optional[int] = Depends(get_current_tenant)
):
    """
    Search RemoteOK for remote job opportunities.
    
    Tags: dev, design, marketing, sales, customer-support, etc.
    """
    leads = fetch_remoteok_leads(tag=tag)
    
    imported = 0
    batch_id = None
    
    if auto_import and leads:
        batch_id = str(uuid.uuid4())
        lead_creates = [platform_lead_to_create(lead, batch_id) for lead in leads]
        
        bulk_data = BulkLeadCreate(
            leads=lead_creates,
            skip_duplicates=True,
            import_batch_id=batch_id
        )
        
        import_result = LeadService.bulk_import_leads(db, bulk_data, tenant_id or 1)
        imported = import_result.imported
    
    return {
        "success": True,
        "platform": "remoteok",
        "total_found": len(leads),
        "total_imported": imported,
        "import_batch_id": batch_id,
        "tag": tag
    }


@router.post("/weworkremotely/search")
async def search_weworkremotely(
    category: str = "programming",
    auto_import: bool = True,
    background_tasks: BackgroundTasks = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant_id: Optional[int] = Depends(get_current_tenant)
):
    """
    Search We Work Remotely for remote jobs.
    
    Categories: programming, design, devops, marketing, customer-support
    """
    leads = fetch_weworkremotely_leads(category=category)
    
    imported = 0
    batch_id = None
    
    if auto_import and leads:
        batch_id = str(uuid.uuid4())
        lead_creates = [platform_lead_to_create(lead, batch_id) for lead in leads]
        
        bulk_data = BulkLeadCreate(
            leads=lead_creates,
            skip_duplicates=True,
            import_batch_id=batch_id
        )
        
        import_result = LeadService.bulk_import_leads(db, bulk_data, tenant_id or 1)
        imported = import_result.imported
    
    return {
        "success": True,
        "platform": "weworkremotely",
        "total_found": len(leads),
        "total_imported": imported,
        "import_batch_id": batch_id,
        "category": category
    }


@router.post("/linkedin/search")
async def search_linkedin(
    request: LinkedInSearchRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant_id: Optional[int] = Depends(get_current_tenant)
):
    """
    Search LinkedIn using Proxycurl API or Phantombuster.
    
    Providers:
    - proxycurl: Official LinkedIn data API (keyword search)
    - phantombuster: Automation tool (Sales Navigator URL scraping)
    
    Example (Proxycurl):
        {
            "keyword": "software engineer san francisco",
            "max_results": 50,
            "provider": "proxycurl",
            "auto_import": true
        }
    
    Example (Phantombuster):
        {
            "search_url": "https://www.linkedin.com/sales/search/people?query=...",
            "max_results": 100,
            "provider": "phantombuster",
            "auto_import": true
        }
    """
    try:
        linkedin = LinkedInIntegration()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"LinkedIn integration error: {str(e)}")
    
    leads = []
    
    if request.provider == "proxycurl":
        if not request.keyword:
            raise HTTPException(status_code=400, detail="keyword required for Proxycurl search")
        
        leads = linkedin.search_people(keyword=request.keyword, limit=request.max_results)
    
    elif request.provider == "phantombuster":
        if not request.search_url:
            raise HTTPException(status_code=400, detail="search_url required for Phantombuster")
        
        leads = linkedin.phantombuster_search(
            search_url=request.search_url,
            max_results=request.max_results
        )
    
    else:
        raise HTTPException(status_code=400, detail=f"Unknown provider: {request.provider}")
    
    # Import if requested
    imported = 0
    batch_id = None
    
    if request.auto_import and leads:
        batch_id = str(uuid.uuid4())
        lead_creates = [platform_lead_to_create(lead, batch_id) for lead in leads]
        
        bulk_data = BulkLeadCreate(
            leads=lead_creates,
            skip_duplicates=True,
            import_batch_id=batch_id
        )
        
        import_result = LeadService.bulk_import_leads(db, bulk_data, tenant_id or 1)
        imported = import_result.imported
        
        background_tasks.add_task(
            N8nWebhook.trigger_event,
            event="linkedin_search_completed",
            data={
                "provider": request.provider,
                "batch_id": batch_id,
                "total_found": len(leads),
                "total_imported": imported
            }
        )
    
    return {
        "success": True,
        "platform": "linkedin",
        "provider": request.provider,
        "total_found": len(leads),
        "total_imported": imported,
        "import_batch_id": batch_id,
        "leads": leads if not request.auto_import else []
    }


@router.post("/linkedin/enrich")
async def enrich_linkedin_profile(
    request: LinkedInEnrichRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant_id: Optional[int] = Depends(get_current_tenant)
):
    """
    Enrich a LinkedIn profile using Proxycurl.
    Returns detailed profile data including work history, education, skills, etc.
    
    Example:
        {
            "linkedin_url": "https://www.linkedin.com/in/johndoe",
            "create_lead": true
        }
    """
    try:
        linkedin = LinkedInIntegration()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"LinkedIn integration error: {str(e)}")
    
    profile_data = linkedin.enrich_profile(request.linkedin_url)
    
    if not profile_data:
        raise HTTPException(status_code=404, detail="Profile not found or enrichment failed")
    
    lead_id = None
    
    if request.create_lead:
        # Create lead from enriched data
        name = profile_data.get("full_name") or "LinkedIn Contact"
        email = profile_data.get("personal_emails", [None])[0] or f"contact@{name.lower().replace(' ', '')}.com"
        phone = profile_data.get("personal_numbers", [None])[0] or "N/A"
        
        current_company = None
        current_title = None
        if profile_data.get("experiences"):
            current_exp = profile_data["experiences"][0]
            current_company = current_exp.get("company")
            current_title = current_exp.get("title")
        
        lead_create = LeadCreate(
            name=name,
            email=email,
            phone=phone,
            source="linkedin_enriched",
            source_id=request.linkedin_url,
            extra_data={
                "title": current_title,
                "company": current_company,
                "linkedin_url": request.linkedin_url,
                "headline": profile_data.get("headline"),
                "summary": profile_data.get("summary"),
                "location": profile_data.get("city"),
                "country": profile_data.get("country"),
                "industry": profile_data.get("industry"),
                "profile_picture": profile_data.get("profile_pic_url"),
                "experiences": profile_data.get("experiences"),
                "education": profile_data.get("education"),
                "skills": profile_data.get("skills"),
                "enriched_at": utcnow().isoformat()
            }
        )
        
        lead = LeadService.create_lead(db, lead_create, tenant_id or 1)
        lead_id = lead.id
    
    return {
        "success": True,
        "profile_data": profile_data,
        "lead_created": request.create_lead,
        "lead_id": lead_id
    }


@router.post("/google/search")
async def search_google(
    request: GoogleSearchRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant_id: Optional[int] = Depends(get_current_tenant)
):
    """
    Search Google Custom Search API for websites and companies.
    
    Requires: GOOGLE_API_KEY and GOOGLE_SEARCH_ENGINE_ID environment variables
    
    Example:
        {
            "query": "manufacturing companies automation software",
            "num_results": 10,
            "site_filter": null,
            "auto_import": true
        }
    """
    from ..integrations.platform_integrations import GoogleSearchIntegration
    
    try:
        google = GoogleSearchIntegration()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Google Search not configured: {str(e)}")
    
    if not google.enabled:
        raise HTTPException(
            status_code=400, 
            detail="Google Search not configured. Set GOOGLE_API_KEY and GOOGLE_SEARCH_ENGINE_ID in .env"
        )
    
    # Execute search
    leads = google.search_websites(
        query=request.query,
        num_results=request.num_results,
        site_filter=request.site_filter
    )
    
    # Import if requested
    imported = 0
    batch_id = None
    
    if request.auto_import and leads:
        batch_id = str(uuid.uuid4())
        lead_creates = [platform_lead_to_create(lead, batch_id) for lead in leads]
        
        bulk_data = BulkLeadCreate(
            leads=lead_creates,
            skip_duplicates=True,
            import_batch_id=batch_id
        )
        
        import_result = LeadService.bulk_import_leads(db, bulk_data, tenant_id or 1)
        imported = import_result.imported
        
        background_tasks.add_task(
            N8nWebhook.trigger_event,
            event="google_search_completed",
            data={
                "batch_id": batch_id,
                "query": request.query,
                "total_found": len(leads),
                "total_imported": imported
            }
        )
    
    return {
        "success": True,
        "platform": "google_search",
        "query": request.query,
        "total_found": len(leads),
        "total_imported": imported,
        "import_batch_id": batch_id,
        "leads": leads if not request.auto_import else []
    }


@router.post("/yellow-pages/search")
async def search_yellow_pages(
    request: YellowPagesSearchRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant_id: Optional[int] = Depends(get_current_tenant)
):
    """
    Search Yellow Pages for local businesses (FREE - no API key needed!).
    
    Great for B2B and B2C lead generation with local business targeting.
    Uses web scraping - completely FREE with no rate limits.
    
    Example:
        {
            "term": "plumber",
            "location": "Los Angeles, CA",
            "limit": 30,
            "auto_import": true
        }
    
    Popular search terms: dentist, plumber, lawyer, restaurant, 
    software company, real estate agent, accountant, contractor
    """
    from ..integrations.platform_integrations import YellowPagesIntegration
    
    try:
        yp = YellowPagesIntegration()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Yellow Pages error: {str(e)}")
    
    # Execute search
    leads = yp.search_businesses(
        term=request.term,
        location=request.location,
        limit=request.limit
    )
    
    # Import if requested
    imported = 0
    batch_id = None
    
    if request.auto_import and leads:
        batch_id = str(uuid.uuid4())
        lead_creates = [platform_lead_to_create(lead, batch_id) for lead in leads]
        
        bulk_data = BulkLeadCreate(
            leads=lead_creates,
            skip_duplicates=True,
            import_batch_id=batch_id
        )
        
        import_result = LeadService.bulk_import_leads(db, bulk_data, tenant_id or 1)
        imported = import_result.imported
        
        background_tasks.add_task(
            N8nWebhook.trigger_event,
            event="yellow_pages_search_completed",
            data={
                "batch_id": batch_id,
                "term": request.term,
                "location": request.location,
                "total_found": len(leads),
                "total_imported": imported
            }
        )
    
    return {
        "success": True,
        "platform": "yellow_pages",
        "term": request.term,
        "location": request.location,
        "total_found": len(leads),
        "total_imported": imported,
        "import_batch_id": batch_id,
        "leads": leads if not request.auto_import else []
    }

@router.post("/google-maps/search")
async def search_google_maps(
    request: GoogleMapsSearchRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant_id: Optional[int] = Depends(get_current_tenant)
):
    """
    Search Google Maps Places API for local businesses.
    
    Ideal for B2B and B2C lead generation with location-based targeting.
    Retrieves business name, address, phone, website, ratings, and hours.
    
    Requires: GOOGLE_MAPS_API_KEY or GOOGLE_API_KEY environment variable
    
    Example:
        {
            "query": "dentist",
            "location": "Los Angeles, CA",
            "radius": 25000,
            "limit": 60,
            "auto_import": true
        }
    
    Note: Google Maps API doesn't provide email addresses directly.
    You can use other enrichment services to find emails based on business website.
    """
    from ..integrations.platform_integrations import GoogleMapsIntegration
    
    try:
        google_maps = GoogleMapsIntegration()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Google Maps not configured: {str(e)}")
    
    if not google_maps.enabled:
        raise HTTPException(
            status_code=400, 
            detail="Google Maps not configured. Set GOOGLE_MAPS_API_KEY or GOOGLE_API_KEY in .env"
        )
    
    # Execute search
    leads = google_maps.search_places(
        query=request.query,
        location=request.location,
        radius=request.radius,
        limit=request.limit
    )
    
    # Import if requested
    imported = 0
    batch_id = None
    
    if request.auto_import and leads:
        batch_id = str(uuid.uuid4())
        lead_creates = [platform_lead_to_create(lead, batch_id) for lead in leads]
        
        bulk_data = BulkLeadCreate(
            leads=lead_creates,
            skip_duplicates=True,
            import_batch_id=batch_id
        )
        
        import_result = LeadService.bulk_import_leads(db, bulk_data, tenant_id or 1)
        imported = import_result.imported
        
        background_tasks.add_task(
            N8nWebhook.trigger_event,
            event="google_maps_search_completed",
            data={
                "batch_id": batch_id,
                "query": request.query,
                "location": request.location,
                "total_found": len(leads),
                "total_imported": imported
            }
        )
    
    return {
        "success": True,
        "platform": "google_maps",
        "query": request.query,
        "location": request.location,
        "total_found": len(leads),
        "total_imported": imported,
        "import_batch_id": batch_id,
        "leads": leads if not request.auto_import else []
    }