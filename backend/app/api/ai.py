from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import Optional
import re
from datetime import datetime
import uuid
from ..database.session import get_db
from ..schemas.ai import (
    LeadAnalysisRequest,
    BulkLeadAnalysisRequest,
    PainPointAnalysisRequest,
    EmailGenerationRequest,
    NextActionRequest,
    LeadSearchRequest,
    WebLeadFinderRequest,
    ColdEmailCampaignRequest,
    AIResponse
)
from ..schemas.lead import LeadCreate, BulkLeadCreate
from ..services.unified_ai_service import UnifiedAIService
from ..services.lead_service import LeadService
from ..services.lead_scoring import score_lead
from ..services.web_search_service import web_search_service
from ..core.dependencies import get_current_user, get_current_tenant
from ..models.user import User
from ..integrations.n8n_webhook import N8nWebhook
from ..integrations.platform_integrations import (
    search_all_platforms,
    get_available_platforms
)
from ..core.time_utils import utcnow


router = APIRouter(prefix="/ai", tags=["ai"])

# Initialize unified AI service (supports both Gemini and Azure OpenAI)
ai_service = UnifiedAIService()


@router.get("/provider-status", response_model=AIResponse)
async def get_ai_provider_status(
    current_user: User = Depends(get_current_user)
):
    """
    Get status of all AI providers and which one is currently active.
    Shows which API keys are configured and available.
    """
    status = ai_service.get_provider_status()
    
    return AIResponse(
        success=True,
        data=status,
        ai_enabled=ai_service.enabled,
        message=f"Active provider: {status['active_provider'] or 'None'}"
    )


@router.post("/switch-provider", response_model=AIResponse)
async def switch_ai_provider(
    provider: str,
    current_user: User = Depends(get_current_user)
):
    """
    Dynamically switch between AI providers (Gemini or Azure OpenAI).
    
    Args:
        provider: "gemini" or "azure_openai"
    
    Example:
        POST /api/ai/switch-provider?provider=azure_openai
    """
    success = ai_service.switch_provider(provider)
    
    if success:
        return AIResponse(
            success=True,
            data=ai_service.get_provider_status(),
            ai_enabled=True,
            message=f"Successfully switched to {provider}"
        )
    else:
        return AIResponse(
            success=False,
            message=f"Failed to switch to {provider}. Provider may not be configured.",
            ai_enabled=ai_service.enabled,
            data=ai_service.get_provider_status()
        )


def _parse_company_size(employee_range: str) -> Optional[int]:
    """Parse employee range string to integer for company_size field."""
    if not employee_range:
        return None
    
    match = re.search(r'\d+', str(employee_range))
    return int(match.group()) if match else None


@router.post("/analyze-lead", response_model=AIResponse)
async def analyze_lead(
    request: LeadAnalysisRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Analyze a lead using AI (Gemini or Azure OpenAI) to get quality insights and recommendations.
    Automatically uses whichever AI provider is available.
    """
    if not ai_service.enabled:
        return AIResponse(
            success=False,
            message="No AI provider configured. Please set GEMINI_API_KEY or AZURE_OPENAI_API_KEY in environment.",
            ai_enabled=False,
            data=ai_service.get_provider_status()
        )
    
    # Get lead
    lead = LeadService.get_lead_by_id(db, request.lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    
    # Prepare lead data
    days_since_created = (utcnow() - lead.created_at).days
    lead_data = {
        "name": lead.name,
        "email": lead.email,
        "phone": lead.phone,
        "source": lead.source,
        "company_size": lead.company_size,
        "lead_score": lead.lead_score,
        "status": lead.status.value,
        "days_since_created": days_since_created
    }
    
    # Get AI analysis
    analysis = ai_service.analyze_lead_quality(lead_data)
    
    if analysis:
        return AIResponse(
            success=True,
            data=analysis,
            ai_enabled=True
        )
    else:
        return AIResponse(
            success=False,
            message="Failed to generate AI analysis",
            ai_enabled=True
        )


@router.post("/analyze-pain-point", response_model=AIResponse)
async def analyze_pain_point(
    request: PainPointAnalysisRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Analyze a customer pain point using AI to extract insights and categorization.
    Automatically uses whichever AI provider is available (Gemini or Azure OpenAI).
    """
    if not ai_service.enabled:
        return AIResponse(
            success=False,
            message="AI is not configured. Please set AI credentials in environment.",
            ai_enabled=False
        )
    
    analysis = ai_service.analyze_pain_point(request.pain_point_text)
    
    if analysis:
        return AIResponse(
            success=True,
            data=analysis,
            ai_enabled=True
        )
    else:
        return AIResponse(
            success=False,
            message="Failed to analyze pain point",
            ai_enabled=True
        )


@router.post("/analyze-found-leads", response_model=AIResponse)
async def analyze_found_leads(
    request: BulkLeadAnalysisRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant_id: Optional[int] = Depends(get_current_tenant)
):
    """
    Use AI to analyze and enrich leads that were found through web/platform search.
    
    This endpoint is designed to work AFTER you've already searched for leads using
    traditional methods (web scraping, platform APIs, etc.). AI is used ONLY for:
    
    - Analyzing lead quality and relevance to your product
    - Scoring and prioritizing leads
    - Providing insights on how to approach each lead
    - Suggesting ideal customer profile
    - Recommending next actions
    
    You can analyze leads by:
    1. Specific lead IDs: provide lead_ids parameter
    2. Import batch: provide import_batch_id to analyze all leads from a search session
    
    Example:
        {
            "import_batch_id": "uuid-from-search",
            "product_description": "CRM automation software for SMBs",
            "target_criteria": "companies with 10-50 employees"
        }
    """
    if not ai_service.enabled:
        return AIResponse(
            success=False,
            message="AI is not configured. Please set GEMINI_API_KEY or AZURE_OPENAI_API_KEY in environment.",
            ai_enabled=False,
            data=ai_service.get_provider_status()
        )
    
    # Get leads to analyze
    leads = []
    if request.lead_ids:
        # Analyze specific leads
        for lead_id in request.lead_ids:
            lead = LeadService.get_lead_by_id(db, lead_id)
            if lead:
                leads.append(lead)
    elif request.import_batch_id:
        # Analyze all leads from a batch
        all_leads = LeadService.get_all_leads(db, tenant_id)
        leads = [l for l in all_leads if l.import_batch_id == request.import_batch_id]
    else:
        raise HTTPException(
            status_code=400,
            detail="Must provide either lead_ids or import_batch_id"
        )
    
    if not leads:
        return AIResponse(
            success=False,
            message="No leads found to analyze",
            ai_enabled=True
        )
    
    print(f"Analyzing {len(leads)} leads with AI...")
    
    # Prepare lead data for AI analysis (limit to avoid token limits)
    leads_to_analyze = leads[:20]  # Analyze top 20 leads
    leads_summary = []
    
    for lead in leads_to_analyze:
        lead_dict = {
            "id": lead.id,
            "name": lead.name,
            "email": lead.email,
            "source": lead.source,
            "lead_score": lead.lead_score,
            "status": lead.status.value,
            "company_size": lead.company_size
        }
        
        # Add extra data if available
        if lead.extra_data:
            lead_dict["company_name"] = lead.extra_data.get("company_name")
            lead_dict["description"] = lead.extra_data.get("description")
            lead_dict["industry"] = lead.extra_data.get("industry")
            lead_dict["website"] = lead.extra_data.get("website")
        
        leads_summary.append(lead_dict)
    
    # Use AI to get ideal customer profile and analyze leads
    ai_analysis = ai_service.find_web_leads(
        request.product_description,
        request.target_criteria
    )
    
    if not ai_analysis:
        return AIResponse(
            success=False,
            message="AI analysis failed. Please try again.",
            ai_enabled=True
        )
    
    # Analyze each lead individually for quality assessment
    lead_analyses = []
    for lead in leads_to_analyze[:10]:  # Deep analyze top 10
        lead_data = {
            "name": lead.name,
            "email": lead.email,
            "phone": lead.phone,
            "source": lead.source,
            "company_size": lead.company_size,
            "lead_score": lead.lead_score,
            "status": lead.status.value
        }
        
        lead_analysis = ai_service.analyze_lead_quality(lead_data)
        if lead_analysis:
            lead_analyses.append({
                "lead_id": lead.id,
                "lead_name": lead.name,
                "ai_analysis": lead_analysis
            })
    
    response_data = {
        "total_leads_analyzed": len(leads),
        "leads_with_detailed_analysis": len(lead_analyses),
        "ideal_customer_profile": ai_analysis.get("ideal_customer_profile", {}),
        "target_industries": ai_analysis.get("target_industries", []),
        "search_strategies": ai_analysis.get("search_strategies", []),
        "recommendations": ai_analysis.get("recommendations", []),
        "lead_analyses": lead_analyses,
        "summary": {
            "best_fit_leads": [la for la in lead_analyses if la["ai_analysis"].get("quality_score", 0) >= 70],
            "medium_fit_leads": [la for la in lead_analyses if 40 <= la["ai_analysis"].get("quality_score", 0) < 70],
            "low_fit_leads": [la for la in lead_analyses if la["ai_analysis"].get("quality_score", 0) < 40]
        }
    }
    
    message = f"✅ AI analyzed {len(leads)} leads. {len(response_data['summary']['best_fit_leads'])} high-quality matches found."
    
    return AIResponse(
        success=True,
        data=response_data,
        ai_enabled=True,
        message=message
    )




@router.post("/generate-email", response_model=AIResponse)
async def generate_email(
    request: EmailGenerationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Generate a personalized email for a lead using AI.
    
    Contexts: welcome, follow_up, demo_confirmation
    """
    if not ai_service.enabled:
        return AIResponse(
            success=False,
            message="Gemini AI is not configured. Please set GEMINI_API_KEY in environment.",
            ai_enabled=False
        )
    
    # Get lead
    lead = LeadService.get_lead_by_id(db, request.lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    
    lead_data = {
        "name": lead.name,
        "company_size": lead.company_size,
        "source": lead.source,
        "pain_point": "automation needs"  # You can enhance this
    }
    
    email_text = ai_service.generate_personalized_response(lead_data, request.context)
    
    if email_text:
        return AIResponse(
            success=True,
            data={
                "email_body": email_text,
                "context": request.context,
                "lead_name": lead.name
            },
            ai_enabled=True
        )
    else:
        return AIResponse(
            success=False,
            message="Failed to generate email",
            ai_enabled=True
        )


@router.post("/suggest-action", response_model=AIResponse)
async def suggest_next_action(
    request: NextActionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get AI-powered suggestions for the next best action to take with a lead.
    """
    if not ai_service.enabled:
        return AIResponse(
            success=False,
            message="Gemini AI is not configured. Please set GEMINI_API_KEY in environment.",
            ai_enabled=False
        )
    
    # Get lead
    lead = LeadService.get_lead_by_id(db, request.lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    
    days_since_created = (utcnow() - lead.created_at).days
    lead_data = {
        "lead_score": lead.lead_score,
        "source": lead.source,
        "company_size": lead.company_size,
        "days_since_created": days_since_created
    }
    
    suggestions = ai_service.suggest_next_action(lead_data, lead.status.value)
    
    if suggestions:
        return AIResponse(
            success=True,
            data=suggestions,
            ai_enabled=True
        )
    else:
        return AIResponse(
            success=False,
            message="Failed to generate action suggestions",
            ai_enabled=True
        )


@router.get("/status")
async def get_ai_status(current_user: User = Depends(get_current_user)):
    """
    Check if Gemini AI is configured and available.
    """
    return {
        "ai_enabled": ai_service.enabled,
        "model": "gemini-pro" if ai_service.enabled else None,
        "features": [
            "lead_quality_analysis",
            "pain_point_analysis",
            "email_generation",
            "action_suggestions",
            "lead_search"
        ] if ai_service.enabled else []
    }


@router.post("/search-leads", response_model=AIResponse)
async def search_leads(
    request: LeadSearchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant_id: Optional[int] = Depends(get_current_tenant)
):
    """
    Search leads using natural language queries powered by AI.
    Examples: 
    - "high-value enterprise leads"
    - "new leads from the website"
    - "qualified leads that need follow-up"
    """
    if not ai_service.enabled:
        return AIResponse(
            success=False,
            message="AI is not configured. Please set AI credentials in environment.",
            ai_enabled=False
        )
    
    # Get all leads for tenant (or all if tenant not set)
    all_leads = LeadService.get_all_leads(db, tenant_id)
    
    if not all_leads:
        return AIResponse(
            success=True,
            data={
                "matching_lead_ids": [],
                "explanation": "No leads found in the database.",
                "match_count": 0
            },
            ai_enabled=True
        )
    
    # Prepare lead data for AI
    leads_data = []
    for lead in all_leads:
        leads_data.append({
            "id": lead.id,
            "name": lead.name,
            "email": lead.email,
            "source": lead.source,
            "status": lead.status.value,
            "company_size": lead.company_size,
            "lead_score": lead.lead_score,
            "notes": (lead.extra_data or {}).get("notes") if hasattr(lead, "extra_data") else None
        })
    
    # Use AI to search
    search_result = ai_service.search_leads(request.query, leads_data)
    
    if search_result:
        # Ensure the result has the expected format
        if "matching_lead_ids" not in search_result:
            search_result = {
                "matching_lead_ids": [],
                "explanation": "AI returned an unexpected format",
                "match_count": 0
            }
        
        return AIResponse(
            success=True,
            data=search_result,
            ai_enabled=True
        )
    else:
        return AIResponse(
            success=False,
            message="Failed to perform AI search. The AI service may be unavailable.",
            ai_enabled=True
        )


@router.post("/find-web-leads", response_model=AIResponse)
async def find_web_leads(
    request: WebLeadFinderRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    tenant_id: Optional[int] = Depends(get_current_tenant)
):
    """
    Search web and platforms for leads WITHOUT AI, then use AI only for analysis.
    
    **WORKFLOW:**
    
    1. **SEARCH PHASE (No AI)** - Traditional web/platform search:
       - Google Search - Finds REAL companies and scrapes contact info (emails, phones)
       - LinkedIn Search - Searches LinkedIn via Proxycurl API (if configured)
       - Apollo.io - B2B prospecting database (if configured)
       - Job Platforms: Upwork, Freelancer, RemoteOK, WeWorkRemotely (always available)
    
    2. **ANALYSIS PHASE (AI)** - AI analyzes found leads:
       - Analyzes lead quality and relevance
       - Provides insights and recommendations
       - Enriches lead data with additional context
       - Scores and prioritizes leads
    
    **What You Need to Configure:**
    
    For Google Search (Recommended):
    - GOOGLE_API_KEY=your_api_key
    - GOOGLE_SEARCH_ENGINE_ID=your_cx_id
    - Get API key: https://developers.google.com/custom-search
    - Create search engine: https://programmablesearchengine.google.com/
    
    For LinkedIn Search (Optional but Powerful):
    - PROXYCURL_API_KEY=your_key (from https://nubela.co/proxycurl)
    - Or PHANTOMBUSTER_API_KEY=your_key (from https://phantombuster.com)
    
    For Apollo.io (Optional):
    - APOLLO_API_KEY=your_key (from https://apollo.io)
    
    Job platforms work automatically without any configuration!
    
    This finds REAL companies from multiple sources with actual contact information!
    """
    
    # Step 1: SEARCH PHASE - Find leads WITHOUT AI using web/platform search
    print(f"Starting web/platform search (NO AI) for: {request.product_description[:100]}")
    
    # Step 1: SEARCH PHASE - Find leads WITHOUT AI using web/platform search
    print(f"Starting web/platform search (NO AI) for: {request.product_description[:100]}")
    
    # Step 2: Search REAL web for companies using Google Search + Web Scraping (NO AI)
    batch_id = str(uuid.uuid4())
    all_leads_to_import = []
    platform_results = {}
    
    # The description IS the query. This feature's premise (Lead_Goal.md,
    # pillar 2) is a plain-English ideal-customer description turned into a live
    # list, so the text has to reach the sources intact. The old tech-keyword
    # extraction (automation/crm/saas) silently dropped every local-business
    # term — "electricians in Portland" became an empty keyword set and fell
    # back to the first 50 characters — which is exactly the segment we target.
    #
    # Google Places reads the whole phrase and splits "<trade> in <place>"
    # itself, so "HVAC contractors in Denver" routes correctly downstream.
    search_query = request.product_description.strip()
    criteria = (request.target_criteria or "").strip()
    # Only fold the optional criteria into the query when the description does
    # not already state a location. Google Places geocodes by splitting the
    # query on the first " in " (see _split_query_location); appending
    # "independent shops, 1-50 staff" after "HVAC contractors in Denver" would
    # leak that text into the location and wreck the geocode. When no location
    # is stated in the description, the criteria can still supply the place or
    # add useful keywords.
    if criteria and " in " not in search_query.lower():
        search_query = f"{search_query} {criteria}"

    print(f"Search query (verbatim ICP, NO AI): {search_query}")
    
    # Step 2a: Web search for real companies (NO AI)
    
    # Step 2a: Web search for real companies (NO AI)
    if web_search_service.enabled:
        print("Searching web for real companies (Google Search + scraping)...")
        try:
            web_companies = web_search_service.search_by_product_description(
                request.product_description,
                request.target_criteria
            )
            
            for company in web_companies:
                try:
                    # Use the extracted email or generate one
                    email = company.get("email") or f"contact@{company.get('domain', 'company.com')}"
                    
                    lead_data = LeadCreate(
                        name=company.get("name", "Decision Maker"),
                        email=email,
                        phone=company.get("phone", "N/A"),
                        source="web_search",
                        source_id=company.get("url"),
                        company_size=None,
                        import_batch_id=batch_id,
                        extra_data={
                            "company_name": company.get("name"),
                            "domain": company.get("domain"),
                            "website": company.get("url"),
                            "description": company.get("description"),
                            "all_emails": company.get("all_emails", []),
                            "all_phones": company.get("all_phones", []),
                            "contact_pages": company.get("contact_pages", []),
                            "found_via": "google_search_scraping",
                            "product_description": request.product_description,
                            "discovered_at": str(datetime.now())
                        }
                    )
                    all_leads_to_import.append(lead_data)
                except Exception as e:
                    print(f"Skipping invalid web search lead: {e}")
                    continue
            
            platform_results['web_search'] = len(web_companies)
            print(f"Web search found {len(web_companies)} companies")
        except Exception as e:
            print(f"Web search failed: {e}")
    else:
        print("Web search not configured (need GOOGLE_API_KEY and GOOGLE_SEARCH_ENGINE_ID)")
    
    # Step 3: Search live sources (NO AI), biased to where local businesses
    # actually live. The dev-community platforms (github, reddit, hackernews,
    # devto, dribbble, producthunt) were dropped from this flow: searching them
    # for "electricians in Portland" returns developers, not electricians —
    # exactly the off-segment noise the plan warns against. Google Places is the
    # right live-crawl source for the local/SMB niche and leads the order.
    available_platforms = get_available_platforms()
    local_business_sources = ["google_maps", "google_search"]
    # Broader B2B / prospecting sources, included only when the operator has
    # supplied real API keys. These are limited to the key-gated integrations
    # on purpose: the RSS job boards (upwork/freelancer/remoteok/weworkremotely)
    # report configured=True unconditionally and ignore the query — remoteok
    # even hardcodes "dev" — so including them here would re-inject remote-dev
    # noise into every local-business search, which is exactly what pillar 2
    # exists to prevent.
    supplementary_sources = ["apollo", "linkedin"]

    platforms_to_search = [
        p for p in (local_business_sources + supplementary_sources)
        if available_platforms.get(p, {}).get("configured")
    ]

    print(f"Live sources to search (local-first): {platforms_to_search}")
    
    # Search platforms without AI - use simple keyword-based search
    real_platform_leads = {}
    if platforms_to_search:
        try:
            print(f"Searching platforms with keyword query (NO AI): {search_query}")
            
            real_platform_leads = search_all_platforms(
                query=search_query,
                platforms=platforms_to_search,
                max_results_per_platform=25
            )
            
            print(f"Platform search results: {[(p, len(l)) for p, l in real_platform_leads.items()]}")
            
            # Add platform leads to import list
            for platform, leads in real_platform_leads.items():
                for lead_data in leads:
                    try:
                        lead_data['import_batch_id'] = batch_id
                        all_leads_to_import.append(LeadCreate(**lead_data))
                    except Exception as e:
                        print(f"Skipping invalid lead from {platform}: {e}")
                        continue
                
                platform_results[platform] = len(leads)
        
        except Exception as e:
            print(f"Error searching platforms: {e}")
    
    # Step 4: ANALYSIS PHASE - Use AI to analyze and enrich the found leads
    print(f"Found {len(all_leads_to_import)} raw leads from web/platform search")
    
    ai_analysis = None
    ai_enriched_leads = []
    
    if ai_service.enabled and len(all_leads_to_import) > 0:
        print("Starting AI analysis of found leads...")
        try:
            # Prepare lead data for AI analysis
            leads_summary = []
            for lead in all_leads_to_import[:20]:  # Analyze top 20 leads to avoid token limits
                leads_summary.append({
                    "name": lead.name,
                    "email": lead.email,
                    "source": lead.source,
                    "company": lead.extra_data.get("company_name") if lead.extra_data else None,
                    "description": lead.extra_data.get("description") if lead.extra_data else None
                })
            
            # Use AI to analyze found leads quality and relevance
            ai_analysis = ai_service.find_web_leads(
                request.product_description,
                request.target_criteria
            )
            
            if ai_analysis:
                print(f"AI analysis completed with keys: {list(ai_analysis.keys())}")
            else:
                print("AI analysis returned None, continuing without analysis...")
                
        except Exception as e:
            print(f"AI analysis failed: {e}, continuing without AI analysis...")
            import traceback
            traceback.print_exc()
    else:
        if not ai_service.enabled:
            print("AI not configured - skipping analysis phase")
        else:
            print("No leads found to analyze")
    
    # Initialize AI analysis structure if it failed
    if not ai_analysis:
        ai_analysis = {
            'ideal_customer_profile': {},
            'analysis': 'AI analysis not available',
            'recommendations': []
        }
    
    # Step 5: Bulk import all discovered leads
    saved_count = 0
    if all_leads_to_import:
        bulk_data = BulkLeadCreate(
            leads=all_leads_to_import,
            skip_duplicates=True,
            import_batch_id=batch_id
        )
        
        import_result = LeadService.bulk_import_leads(db, bulk_data, tenant_id or 1)
        saved_count = import_result.imported
        
        # Trigger webhooks for high-scoring leads. Uses the same transparent
        # rubric bulk_import_leads persisted, so the webhook threshold and the
        # stored lead_score can never disagree.
        for lead_data in all_leads_to_import:
            score = score_lead(LeadService.score_payload(lead_data)).overall
            if score >= 60:
                background_tasks.add_task(
                    N8nWebhook.high_intent_lead,
                    lead_id=None,
                    name=lead_data.name,
                    email=lead_data.email,
                    lead_score=score,
                    source=lead_data.source
                )
    
    # Step 6: Enhanced response with search results and AI analysis
    response_data = {
        'search_phase': {
            'method': 'web_and_platform_search',
            'ai_used_for_search': False,
            'platforms_searched': platforms_to_search,
            'results_by_platform': platform_results,
            'total_leads_found': len(all_leads_to_import),
            'search_query': search_query
        },
        'analysis_phase': {
            'ai_used_for_analysis': ai_service.enabled,
            'ai_analysis': ai_analysis if ai_service.enabled else None,
            'ideal_customer_profile': ai_analysis.get('ideal_customer_profile', {}) if ai_analysis else {},
            'recommendations': ai_analysis.get('recommendations', []) if ai_analysis else []
        },
        'import_info': {
            'batch_id': batch_id,
            'total_discovered': len(all_leads_to_import),
            'saved_to_database': saved_count,
            'skipped_duplicates': len(all_leads_to_import) - saved_count,
            'platforms_used': list(platform_results.keys())
        }
    }
    
    # Determine success message
    if saved_count == 0:
        status_msg = "⚠️ No leads found. Try different product description or enable more search platforms (Google Search, LinkedIn, etc.)"
    else:
        sources = ', '.join(platform_results.keys())
        ai_status = "AI analyzed results" if ai_service.enabled else "No AI analysis"
        status_msg = f"🎯 Found {len(all_leads_to_import)} leads from {len(platform_results)} sources ({sources}). {saved_count} saved to database. {ai_status}."
    
    return AIResponse(
        success=saved_count > 0 or len(all_leads_to_import) > 0,
        data=response_data,
        ai_enabled=ai_service.enabled,
        message=status_msg
    )


@router.post("/send-cold-email-campaign", response_model=AIResponse)
async def send_cold_email_campaign(
    request: ColdEmailCampaignRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Send automated cold emails to discovered leads via n8n.
    Replies will be forwarded to admin Telegram and email.
    """
    try:
        # Prepare campaign data for n8n
        campaign_payload = {
            "target_companies": request.target_companies,
            "email_subject": request.email_subject,
            "email_template": request.email_template,
            "sender_name": request.sender_name,
            "telegram_chat_id": request.telegram_chat_id,
            "admin_email": request.admin_email,
            "campaign_id": f"campaign_{utcnow().timestamp()}",
            "sent_by": current_user.email
        }
        
        # Trigger n8n webhook for cold email campaign
        success = await N8nWebhook.trigger_event("send_cold_email_campaign", campaign_payload)
        
        if success:
            return AIResponse(
                success=True,
                data={
                    "message": f"Cold email campaign initiated for {len(request.target_companies)} companies",
                    "recipients": len(request.target_companies),
                    "webhook_status": "triggered"
                },
                ai_enabled=True
            )
        else:
            return AIResponse(
                success=False,
                message="Failed to trigger n8n automation. Check n8n webhook configuration.",
                ai_enabled=False
            )
            
    except Exception as e:
        return AIResponse(
            success=False,
            message=f"Error sending cold email campaign: {str(e)}",
            ai_enabled=False
        )


