from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import Optional
import re
from datetime import datetime
import uuid
from ..database.session import get_db
from ..schemas.ai import (
    LeadAnalysisRequest,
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
from ..services.web_search_service import web_search_service
from ..core.dependencies import get_current_user, get_current_tenant
from ..models.user import User
from ..integrations.n8n_webhook import N8nWebhook
from ..integrations.platform_integrations import (
    search_all_platforms,
    get_available_platforms
)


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
    days_since_created = (datetime.utcnow() - lead.created_at).days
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
    Analyze a pain point description to extract insights and categorization.
    """
    if not ai_service.enabled:
        return AIResponse(
            success=False,
            message="Gemini AI is not configured. Please set GEMINI_API_KEY in environment.",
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
    
    days_since_created = (datetime.utcnow() - lead.created_at).days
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
    Use AI + Real Web Search + Platform Search to identify potential leads.
    
    **COMPREHENSIVE LEAD SEARCH - Includes ALL Sources:**
    
    1. **Google Search** - Finds REAL companies and scrapes contact info (emails, phones)
    2. **LinkedIn Search** - Searches LinkedIn via Proxycurl API (if configured)
    3. **Apollo.io** - B2B prospecting database (if configured)
    4. **Job Platforms:**
       - Upwork (always available)
       - Freelancer.com (always available)
       - RemoteOK (always available)
       - WeWorkRemotely (always available)
    5. **AI-Generated Leads** - AI creates ideal customer profile and suggests companies
    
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
    if not ai_service.enabled:
        return AIResponse(
            success=False,
            message="AI is not configured. Please set AI credentials in environment.",
            ai_enabled=False
        )
    
    # Step 1: Use AI to analyze product and get ideal customer profile
    print(f"Starting AI lead search for: {request.product_description[:100]}")
    lead_suggestions = None
    try:
        lead_suggestions = ai_service.find_web_leads(
            request.product_description,
            request.target_criteria
        )
        if lead_suggestions:
            print(f"AI returned suggestions with keys: {list(lead_suggestions.keys())}")
        else:
            print("AI service returned None for find_web_leads, continuing with web search...")
    except Exception as e:
        print(f"Exception calling find_web_leads: {e}, continuing with web search...")
        import traceback
        traceback.print_exc()
    
    # Initialize with default structure if AI failed
    if not lead_suggestions:
        print("Using fallback structure for lead suggestions")
        lead_suggestions = {
            'ideal_customer_profile': {},
            'target_companies': [],
            'search_strategies': [],
            'value_propositions': []
        }
    
    # Step 2: Search REAL web for companies using Google Search + Web Scraping
    batch_id = str(uuid.uuid4())
    all_leads_to_import = []
    platform_results = {}
    
    # Step 2a: Web search for real companies
    if web_search_service.enabled:
        print("Searching web for real companies...")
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
    
    # Step 3: Search job/freelance platforms + LinkedIn + Apollo based on AI analysis
    # Get available configured platforms
    available_platforms = get_available_platforms()
    platforms_to_search = [
        p for p, info in available_platforms.items() 
        if info["configured"] and p in ["upwork", "freelancer", "remoteok", "weworkremotely", "apollo", "linkedin"]
    ]
    
    print(f"Available platforms to search: {platforms_to_search}")
    
    # Search platforms if any are available
    real_platform_leads = {}
    if platforms_to_search:
        try:
            # Use AI to extract better search terms from product description
            ideal_profile = lead_suggestions.get('ideal_customer_profile', {})
            industries = ideal_profile.get('industries', [])
            job_titles = ideal_profile.get('key_decision_makers', [])
            
            # Build smart search query
            search_terms = []
            if job_titles:
                search_terms.extend(job_titles[:3])  # Top 3 job titles
            if industries:
                search_terms.append(industries[0])  # Top industry
            
            search_query = ' '.join(search_terms) if search_terms else request.product_description[:100]
            
            print(f"Searching platforms with query: {search_query}")
            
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
            # Continue with AI suggestions even if platform search fails
    
    # Step 4: Add AI-suggested companies (as fallback or supplement)
    target_companies = lead_suggestions.get('target_companies', [])
    ai_companies_added = 0
    for company in target_companies:
        try:
            # Sanitize company name for email generation
            company_name = company.get('name', 'company')
            # Remove special characters and spaces from company name
            clean_company_name = ''.join(c for c in company_name.lower() if c.isalnum())
            if not clean_company_name:
                clean_company_name = 'company'
            
            lead_data = LeadCreate(
                name=company.get('potential_contact', 'Decision Maker'),
                email=f"contact@{clean_company_name}.com",
                phone="N/A",
                source="ai_search",
                source_id=f"ai-{batch_id}-{company.get('name', '')}",
                company_size=_parse_company_size(company.get('estimated_employees')),
                import_batch_id=batch_id,
                extra_data={
                    "company_name": company.get('name'),
                    "industry": company.get('industry'),
                    "why_good_fit": company.get('why_good_fit'),
                    "estimated_employees": company.get('estimated_employees'),
                    "potential_contact_title": company.get('potential_contact'),
                    "ai_generated": True,
                    "product_description": request.product_description,
                    "target_criteria": request.target_criteria,
                    "discovered_at": str(datetime.now())
                }
            )
            all_leads_to_import.append(lead_data)
            ai_companies_added += 1
        except Exception as e:
            print(f"Skipping invalid lead data for {company.get('name', 'unknown')}: {e}")
            continue
    
    platform_results['ai_search'] = ai_companies_added
    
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
        
        # Trigger webhooks for high-scoring leads
        for lead_data in all_leads_to_import:
            score = LeadService.calculate_lead_score(
                lead_data.source,
                lead_data.company_size
            )
            if score >= 60:
                background_tasks.add_task(
                    N8nWebhook.high_intent_lead,
                    lead_id=None,
                    name=lead_data.name,
                    email=lead_data.email,
                    lead_score=score,
                    source=lead_data.source
                )
    
    # Step 6: Enhanced response with all search results
    lead_suggestions['platform_search_results'] = {
        'platforms_searched': platforms_to_search,
        'results_by_platform': platform_results,
        'total_platform_leads': sum(len(leads) for leads in real_platform_leads.values()) if real_platform_leads else 0,
        'real_leads_found': saved_count > ai_companies_added
    }
    
    lead_suggestions['import_info'] = {
        'batch_id': batch_id,
        'total_discovered': len(all_leads_to_import),
        'saved_to_database': saved_count,
        'skipped_duplicates': len(all_leads_to_import) - saved_count,
        'platforms_used': list(platform_results.keys()),
        'message': f"✅ {saved_count} new leads saved! Found from: {', '.join(platform_results.keys())}" if saved_count > 0 else "No new leads found. Try different search criteria."
    }
    
    # Determine success message
    if saved_count == 0:
        status_msg = "⚠️ No leads found. Try different product description or enable more search platforms (Google Search, LinkedIn, etc.)"
    else:
        sources = ', '.join(platform_results.keys())
        status_msg = f"🎯 Found {len(all_leads_to_import)} leads from {len(platform_results)} sources ({sources}). {saved_count} saved to database."
    
    return AIResponse(
        success=saved_count > 0 or len(all_leads_to_import) > 0,
        data=lead_suggestions,
        ai_enabled=True,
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
            "campaign_id": f"campaign_{datetime.utcnow().timestamp()}",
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


