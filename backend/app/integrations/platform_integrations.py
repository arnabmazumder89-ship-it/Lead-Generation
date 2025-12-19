"""
External platform integration helpers for multiple job/lead platforms.
Supports: Apollo, LinkedIn, Upwork, Freelancer, Fiverr, Wellfound, RemoteOK, 
WeWorkRemotely, YC Jobs, and more.
Direct API integration (alternative to n8n workflows).
Optimized for performance with connection pooling, caching, and parallel execution.
"""
import os
import requests
from typing import List, Dict, Any, Optional
import feedparser
from datetime import datetime
import time
from functools import lru_cache
from concurrent.futures import ThreadPoolExecutor, as_completed

# Performance optimizations
# Reusable HTTP session with connection pooling
_http_session = None

def get_http_session() -> requests.Session:
    """Get or create a shared HTTP session with connection pooling."""
    global _http_session
    if _http_session is None:
        _http_session = requests.Session()
        # Connection pooling configuration
        adapter = requests.adapters.HTTPAdapter(
            pool_connections=10,
            pool_maxsize=20,
            max_retries=3,
            pool_block=False
        )
        _http_session.mount('http://', adapter)
        _http_session.mount('https://', adapter)
    return _http_session

# Cache for platform availability (1 hour TTL)
_platform_cache = {}
_platform_cache_time = None
CACHE_TTL = 3600  # 1 hour in seconds


class ApolloIntegration:
    """Apollo.io API integration for lead prospecting with optimized connection pooling."""
    
    BASE_URL = "https://api.apollo.io/v1"
    _instance = None
    
    def __new__(cls, api_key: Optional[str] = None):
        """Singleton pattern for connection reuse."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self, api_key: Optional[str] = None):
        if hasattr(self, '_initialized'):
            return
        self.api_key = api_key or os.getenv("APOLLO_API_KEY")
        if not self.api_key:
            raise ValueError("Apollo API key not configured")
        self.session = get_http_session()
        self._initialized = True
    
    def search_people(
        self,
        titles: List[str] = None,
        company_sizes: List[str] = None,
        page: int = 1,
        per_page: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Search for people in Apollo database.
        
        Args:
            titles: Job titles to filter (e.g., ["CEO", "CTO", "VP Sales"])
            company_sizes: Company size ranges (e.g., ["11-50", "51-200"])
            page: Page number
            per_page: Results per page (max 100)
        
        Returns:
            List of people data from Apollo
        """
        url = f"{self.BASE_URL}/mixed_people/search"
        
        payload = {
            "page": page,
            "per_page": per_page,
        }
        
        if titles:
            payload["person_titles"] = titles
        
        if company_sizes:
            payload["organization_num_employees_ranges"] = company_sizes
        
        headers = {
            "X-Api-Key": self.api_key,
            "Content-Type": "application/json"
        }
        
        response = self.session.post(url, json=payload, headers=headers, timeout=15)
        response.raise_for_status()
        
        data = response.json()
        return self._transform_apollo_people(data.get("people", []))
    
    def _transform_apollo_people(self, people: List[Dict]) -> List[Dict[str, Any]]:
        """Transform Apollo data to Lead format (optimized with list comprehension)."""
        def transform_person(person: Dict) -> Optional[Dict[str, Any]]:
            email = person.get("email", "")
            if not email:
                return None
            
            # Get best available phone number (optimized)
            phone_numbers = person.get("phone_numbers")
            phone = (
                phone_numbers[0].get("raw_number", "N/A") if phone_numbers
                else person.get("corporate_phone", "N/A")
            )
            
            org = person.get("organization", {})
            name_parts = [person.get('first_name', ''), person.get('last_name', '')]
            
            return {
                "name": person.get("name") or ' '.join(filter(None, name_parts)).strip(),
                "email": email,
                "phone": phone,
                "source": "apollo",
                "source_id": person.get("id"),
                "company_size": org.get("estimated_num_employees"),
                "extra_data": {
                    "title": person.get("title"),
                    "company": org.get("name"),
                    "linkedin_url": person.get("linkedin_url"),
                    "location": person.get("city"),
                    "state": person.get("state"),
                    "country": person.get("country"),
                    "industry": org.get("industry"),
                    "apollo_score": person.get("apollo_person_score"),
                    "seniority": person.get("seniority"),
                    "departments": person.get("departments"),
                }
            }
        
        # Use filter and map for better performance
        return list(filter(None, map(transform_person, people)))


class LinkedInIntegration:
    """
    LinkedIn integration with multiple providers (optimized with connection pooling):
    - Proxycurl API (official LinkedIn data provider): https://nubela.co/proxycurl
    - Phantombuster (automation & scraping): https://phantombuster.com
    - Dripify (LinkedIn automation): https://dripify.io
    """

    BASE_URL = "https://nubela.co/proxycurl/api"
    PHANTOMBUSTER_URL = "https://api.phantombuster.com/api/v2"
    _instance = None

    def __new__(cls, api_key: Optional[str] = None):
        """Singleton pattern for connection reuse."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, api_key: Optional[str] = None):
        if hasattr(self, '_initialized'):
            return
        self.api_key = api_key or os.getenv("PROXYCURL_API_KEY")
        self.phantombuster_key = os.getenv("PHANTOMBUSTER_API_KEY")
        self.dripify_key = os.getenv("DRIPIFY_API_KEY")
        self.enabled = bool(self.api_key or self.phantombuster_key)
        self.session = get_http_session()
        self._initialized = True

    @staticmethod
    def parse_csv_export(file_path: str) -> List[Dict[str, Any]]:
        """
        Parse LinkedIn Sales Navigator CSV export.
        """
        import csv

        leads = []

        with open(file_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)

            for row in reader:
                # Handle different CSV formats
                first_name = row.get('First Name', '')
                last_name = row.get('Last Name', '')
                name = f"{first_name} {last_name}".strip() or row.get('Name', 'Unknown')

                email = row.get('Email') or row.get('Email Address', '')
                phone = row.get('Phone') or row.get('Mobile Phone', 'N/A')
                linkedin_url = row.get('LinkedIn URL', '')

                # Extract source_id from LinkedIn URL
                source_id = None
                if linkedin_url:
                    parts = linkedin_url.split('/in/')
                    if len(parts) > 1:
                        source_id = parts[1].rstrip('/')

                company_size_str = row.get('Company Size', '0')
                company_size = None
                try:
                    # Parse company size (could be "11-50" or "50")
                    if '-' in company_size_str:
                        company_size = int(company_size_str.split('-')[0])
                    else:
                        company_size = int(company_size_str)
                except (ValueError, AttributeError):
                    pass

                lead = {
                    "name": name,
                    "email": email or "noemail@linkedin.com",
                    "phone": phone,
                    "source": "linkedin",
                    "source_id": source_id,
                    "company_size": company_size,
                    "extra_data": {
                        "title": row.get('Title') or row.get('Job Title'),
                        "company": row.get('Company') or row.get('Company Name'),
                        "linkedin_url": linkedin_url,
                        "location": row.get('Location'),
                        "industry": row.get('Industry'),
                        "connection_degree": row.get('Connection Degree'),
                        "saved_date": row.get('Saved At'),
                        "profile_language": row.get('Profile Language'),
                    }
                }

                leads.append(lead)

        return leads

    def search_people(self, keyword: str, limit: int = 25) -> List[Dict[str, Any]]:
        """
        Search LinkedIn using Proxycurl person search API.
        Returns normalized lead dictionaries compatible with LeadCreate.
        """
        if not self.enabled:
            raise ValueError("LinkedIn API key not configured")

        headers = {
            "Authorization": f"Bearer {self.api_key}",
        }
        params = {
            "keyword": keyword,
            "limit": min(limit, 25),
        }

        try:
            response = self.session.get(
                f"{self.BASE_URL}/search/person",
                headers=headers,
                params=params,
                timeout=15,
            )
            response.raise_for_status()
            payload = response.json() or {}
        except requests.RequestException as exc:
            print(f"LinkedIn search error: {exc}")
            return []

        leads: List[Dict[str, Any]] = []
        for person in payload.get("results", []):
            profile_url = person.get("linkedin_profile_url")
            if not profile_url:
                continue

            work_experience = person.get("work_experience") or []
            current_role = work_experience[0] if work_experience else {}
            company_name = (
                current_role.get("company")
                or person.get("company_name")
                or person.get("current_company")
            )
            title = current_role.get("title") or person.get("headline")

            slug_source = company_name or person.get("full_name") or person.get("name") or "linkedin"
            slug = "".join(ch for ch in slug_source.lower() if ch.isalnum()) or "linkedin"
            email = f"contact@{slug}.linkedin"

            leads.append(
                {
                    "name": person.get("full_name") or person.get("name") or "LinkedIn Contact",
                    "email": email,
                    "phone": "N/A",
                    "source": "linkedin",
                    "source_id": profile_url,
                    "company_size": current_role.get("company_size") if isinstance(current_role.get("company_size"), int) else None,
                    "extra_data": {
                        "title": title,
                        "company": company_name,
                        "linkedin_url": profile_url,
                        "location": person.get("location"),
                        "industry": person.get("industry"),
                        "profile_picture_url": person.get("profile_picture_url"),
                        "search_keyword": keyword,
                    },
                }
            )

        return leads
    
    def enrich_profile(self, linkedin_url: str) -> Dict[str, Any]:
        """
        Enrich a LinkedIn profile using Proxycurl.
        Returns detailed profile data including email, phone, work history.
        """
        if not self.api_key:
            raise ValueError("Proxycurl API key not configured")
        
        headers = {"Authorization": f"Bearer {self.api_key}"}
        params = {"url": linkedin_url, "use_cache": "if-present"}
        
        try:
            response = self.session.get(
                f"{self.BASE_URL}/v2/linkedin",
                headers=headers,
                params=params,
                timeout=30
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"Profile enrichment error: {e}")
            return {}
    
    def phantombuster_search(self, search_url: str, max_results: int = 100) -> List[Dict[str, Any]]:
        """
        Use Phantombuster to scrape LinkedIn Sales Navigator or regular search.
        
        Args:
            search_url: LinkedIn search URL or Sales Navigator URL
            max_results: Maximum number of profiles to scrape
        
        Returns:
            List of lead dictionaries
        """
        if not self.phantombuster_key:
            raise ValueError("Phantombuster API key not configured")
        
        headers = {"X-Phantombuster-Key": self.phantombuster_key}
        
        # Launch LinkedIn Search Export phantom
        phantom_id = os.getenv("PHANTOMBUSTER_LINKEDIN_SEARCH_PHANTOM_ID", "")
        if not phantom_id:
            raise ValueError("Phantombuster LinkedIn Search Phantom ID not configured")
        
        # Launch the phantom
        launch_payload = {
            "id": phantom_id,
            "argument": {
                "searches": search_url,
                "numberOfProfiles": max_results
            }
        }
        
        try:
            response = self.session.post(
                f"{self.PHANTOMBUSTER_URL}/agents/launch",
                headers=headers,
                json=launch_payload,
                timeout=30
            )
            response.raise_for_status()
            container_id = response.json().get("containerId")
            
            # Poll for results with exponential backoff (optimized)
            max_wait = 60
            poll_interval = 3
            elapsed = 0
            
            while elapsed < max_wait:
                time.sleep(poll_interval)
                elapsed += poll_interval
                
                # Try to fetch results
                try:
                    output_response = self.session.get(
                        f"{self.PHANTOMBUSTER_URL}/containers/fetch-output",
                        headers=headers,
                        params={"id": container_id},
                        timeout=10
                    )
                    if output_response.status_code == 200:
                        results = output_response.json()
                        return self._transform_phantombuster_results(results)
                except:
                    poll_interval = min(poll_interval * 1.5, 10)  # Exponential backoff
                    continue
            
            print("Phantombuster timeout waiting for results")
            return []
            
        except requests.RequestException as e:
            print(f"Phantombuster error: {e}")
            return []
    
    def _transform_phantombuster_results(self, results: List[Dict]) -> List[Dict[str, Any]]:
        """Transform Phantombuster results to lead format."""
        leads = []
        
        for profile in results:
            name = profile.get("fullName") or f"{profile.get('firstName', '')} {profile.get('lastName', '')}".strip()
            email = profile.get("email") or f"contact@{profile.get('companyName', 'linkedin').lower().replace(' ', '')}.com"
            
            leads.append({
                "name": name or "LinkedIn Contact",
                "email": email,
                "phone": profile.get("phoneNumber", "N/A"),
                "source": "linkedin_phantombuster",
                "source_id": profile.get("profileUrl"),
                "company_size": None,
                "extra_data": {
                    "title": profile.get("job") or profile.get("title"),
                    "company": profile.get("companyName"),
                    "linkedin_url": profile.get("profileUrl"),
                    "location": profile.get("location"),
                    "industry": profile.get("industry"),
                    "headline": profile.get("headline"),
                    "connections": profile.get("connectionDegree"),
                    "scraped_via": "phantombuster"
                }
            })
        
        return leads
    
    def dripify_campaign_contacts(self, campaign_id: str) -> List[Dict[str, Any]]:
        """
        Fetch contacts from a Dripify campaign.
        Note: Dripify doesn't have a public API yet, this is a placeholder for webhook integration.
        
        Args:
            campaign_id: Dripify campaign ID
        
        Returns:
            List of lead dictionaries
        """
        # Dripify integration would typically work via:
        # 1. Export CSV from Dripify dashboard
        # 2. Webhook notifications for new connections/replies
        # 3. Chrome extension data sync
        
        # For now, return empty list with message
        print("Dripify integration: Use CSV export or webhook for contact sync")
        return []


class UpworkIntegration:
    """Upwork RSS feed parser for job postings."""
    
    @staticmethod
    def parse_rss_feed(
        search_query: str = "crm automation sales",
        min_budget: float = 1000,
        min_client_rating: float = 4.5
    ) -> List[Dict[str, Any]]:
        """
        Parse Upwork RSS feed for high-value job opportunities.
        
        Args:
            search_query: Search terms for jobs
            min_budget: Minimum budget to filter
            min_client_rating: Minimum client rating
        
        Returns:
            List of leads extracted from job postings
        """
        import feedparser
        from urllib.parse import quote_plus
        
        # URL encode the search query
        encoded_query = quote_plus(search_query)
        url = f"https://www.upwork.com/ab/feed/jobs/rss?q={encoded_query}&sort=recency"
        
        feed = feedparser.parse(url)
        leads = []
        
        for entry in feed.entries:
            # Extract client info from entry
            # Note: RSS feed structure may vary
            budget = float(entry.get('budget', 0))
            client_rating = float(entry.get('client_rating', 0))
            
            # Filter by criteria
            if budget < min_budget and client_rating < min_client_rating:
                continue
            
            # Extract job URL ID as source_id
            job_url = entry.get('link', '')
            source_id = None
            if job_url:
                parts = job_url.split('/')
                if len(parts) > 4:
                    source_id = parts[4]
            
            lead = {
                "name": entry.get('client_name', 'Unknown Client'),
                "email": "contact@upwork.client",  # Upwork doesn't expose emails
                "phone": "N/A",
                "source": "upwork",
                "source_id": source_id,
                "company_size": None,
                "extra_data": {
                    "job_title": entry.get('title'),
                    "description": entry.get('summary', '')[:500],
                    "budget": budget,
                    "client_rating": client_rating,
                    "client_country": entry.get('client_country'),
                    "client_jobs_posted": entry.get('client_jobs_posted'),
                    "client_hire_rate": entry.get('client_hire_rate'),
                    "posted_on": entry.get('published'),
                    "job_url": job_url,
                    "skills_required": entry.get('skills', '').split(','),
                    "job_type": entry.get('job_type'),
                    "duration": entry.get('duration'),
                }
            }
            
            leads.append(lead)
        
        return leads


# Example usage functions

def fetch_apollo_leads(max_pages: int = 1) -> List[Dict[str, Any]]:
    """Fetch leads from Apollo.io."""
    apollo = ApolloIntegration()
    
    all_leads = []
    for page in range(1, max_pages + 1):
        leads = apollo.search_people(
            titles=["CEO", "CTO", "VP Sales", "Head of Sales", "VP Marketing"],
            company_sizes=["11-50", "51-200", "201-500"],
            page=page,
            per_page=100
        )
        all_leads.extend(leads)
    
    return all_leads


def import_linkedin_csv(csv_path: str) -> List[Dict[str, Any]]:
    """Import leads from LinkedIn CSV export."""
    return LinkedInIntegration.parse_csv_export(csv_path)


def fetch_upwork_leads() -> List[Dict[str, Any]]:
    """Fetch high-value leads from Upwork."""
    return UpworkIntegration.parse_rss_feed(
        search_query="sales automation crm",
        min_budget=1000,
        min_client_rating=4.5
    )


class FreelancerIntegration:
    """Freelancer.com RSS feed and project search."""
    
    @staticmethod
    def parse_rss_feed(
        search_query: str = "automation crm sales",
        min_budget: float = 500,
        project_type: str = "fixed"  # fixed or hourly
    ) -> List[Dict[str, Any]]:
        """
        Parse Freelancer.com RSS feed for projects.
        
        Args:
            search_query: Search terms
            min_budget: Minimum budget filter
            project_type: 'fixed' or 'hourly'
        
        Returns:
            List of leads from project postings
        """
        from urllib.parse import quote_plus
        
        encoded_query = quote_plus(search_query)
        url = f"https://www.freelancer.com/rss.xml?q={encoded_query}"
        
        try:
            feed = feedparser.parse(url)
            leads = []
            
            for entry in feed.entries:
                # Extract budget from description
                budget = 0
                description = entry.get('summary', '')
                
                # Parse project URL for ID
                job_url = entry.get('link', '')
                source_id = None
                if 'projects/' in job_url:
                    parts = job_url.split('projects/')
                    if len(parts) > 1:
                        source_id = parts[1].split('/')[0]
                
                lead = {
                    "name": entry.get('author', 'Freelancer Client'),
                    "email": "contact@freelancer.client",
                    "phone": "N/A",
                    "source": "freelancer",
                    "source_id": source_id,
                    "company_size": None,
                    "extra_data": {
                        "project_title": entry.get('title'),
                        "description": description[:500],
                        "budget": budget,
                        "posted_on": entry.get('published'),
                        "project_url": job_url,
                        "project_type": project_type,
                        "skills_required": entry.get('tags', []),
                    }
                }
                
                leads.append(lead)
            
            return leads
        except Exception as e:
            print(f"Error parsing Freelancer feed: {e}")
            return []


class FiverrintInterface:
    """Fiverr - reverse lead gen (find clients posting gig requests)."""
    
    @staticmethod
    def search_buyer_requests(
        category: str = "programming-tech",
        subcategory: str = "automation"
    ) -> List[Dict[str, Any]]:
        """
        Note: Fiverr doesn't have public API for buyer requests.
        This is a placeholder for manual CSV import or scraping integration.
        """
        # Placeholder - would need web scraping or manual CSV
        return []


class WellfoundIntegration:
    """Wellfound (formerly AngelList Talent) job search."""
    
    @staticmethod
    def search_jobs(
        role: str = "Software Engineer",
        location: str = "Remote",
        commitment: str = "full-time"  # full-time, contract, internship
    ) -> List[Dict[str, Any]]:
        """
        Search Wellfound for startup jobs.
        Note: Requires web scraping or official API access.
        """
        # Placeholder for implementation
        # Would require API key or web scraping
        return []


class RemoteOKIntegration:
    """RemoteOK job board RSS integration."""
    
    @staticmethod
    def parse_rss_feed(
        tag: str = "dev",  # dev, design, marketing, sales, etc.
        search: str = None
    ) -> List[Dict[str, Any]]:
        """
        Parse RemoteOK RSS feed for remote jobs.
        
        Args:
            tag: Job category tag
            search: Optional search term
        """
        url = f"https://remoteok.com/remote-{tag}-jobs.rss"
        
        try:
            feed = feedparser.parse(url)
            leads = []
            
            for entry in feed.entries:
                # Extract company info
                company = entry.get('author', 'Unknown Company')
                
                # Extract job URL ID
                job_url = entry.get('link', '')
                source_id = None
                if '/remote-jobs/' in job_url:
                    source_id = job_url.split('/remote-jobs/')[-1]
                
                lead = {
                    "name": f"Hiring Manager at {company}",
                    "email": "jobs@remoteok.contact",
                    "phone": "N/A",
                    "source": "remoteok",
                    "source_id": source_id,
                    "company_size": None,
                    "extra_data": {
                        "company": company,
                        "job_title": entry.get('title'),
                        "description": entry.get('summary', '')[:500],
                        "posted_on": entry.get('published'),
                        "job_url": job_url,
                        "location": entry.get('location', 'Remote'),
                        "tags": entry.get('tags', []),
                    }
                }
                
                leads.append(lead)
            
            return leads
        except Exception as e:
            print(f"Error parsing RemoteOK feed: {e}")
            return []


class WeWorkRemotelyIntegration:
    """We Work Remotely RSS feed integration."""
    
    @staticmethod
    def parse_rss_feed(category: str = "programming") -> List[Dict[str, Any]]:
        """
        Parse WeWorkRemotely RSS feed.
        
        Categories: programming, design, devops, marketing, customer-support
        """
        url = f"https://weworkremotely.com/categories/remote-{category}-jobs.rss"
        
        try:
            feed = feedparser.parse(url)
            leads = []
            
            for entry in feed.entries:
                company = "Unknown Company"
                title_parts = entry.get('title', '').split(':')
                if len(title_parts) > 0:
                    company = title_parts[0].strip()
                
                job_url = entry.get('link', '')
                source_id = job_url.split('/')[-1] if job_url else None
                
                lead = {
                    "name": f"Hiring Manager at {company}",
                    "email": "contact@weworkremotely.client",
                    "phone": "N/A",
                    "source": "weworkremotely",
                    "source_id": source_id,
                    "company_size": None,
                    "extra_data": {
                        "company": company,
                        "job_title": entry.get('title'),
                        "description": entry.get('summary', '')[:500],
                        "posted_on": entry.get('published'),
                        "job_url": job_url,
                        "category": category,
                    }
                }
                
                leads.append(lead)
            
            return leads
        except Exception as e:
            print(f"Error parsing WeWorkRemotely feed: {e}")
            return []


class YCombinatorJobsIntegration:
    """Y Combinator Work at a Startup job board."""
    
    @staticmethod
    def search_jobs(role: str = "Engineering") -> List[Dict[str, Any]]:
        """
        Search YC jobs.
        Note: Requires web scraping or API integration.
        """
        # Placeholder - would need web scraping
        return []


class StackOverflowJobsIntegration:
    """Stack Overflow Jobs (now integrated into Stack Overflow)."""
    
    @staticmethod
    def search_jobs(
        tags: List[str] = ["python", "automation"],
        location: str = "Remote"
    ) -> List[Dict[str, Any]]:
        """
        Search Stack Overflow jobs.
        Note: May require API access or web scraping.
        """
        # Placeholder
        return []


class IndeedIntegration:
    """Indeed job search integration."""
    
    @staticmethod
    def search_jobs(
        query: str = "automation engineer",
        location: str = "Remote",
        job_type: str = "fulltime"
    ) -> List[Dict[str, Any]]:
        """
        Search Indeed for jobs.
        Note: Indeed has publisher API but requires approval.
        """
        # Placeholder - requires Indeed Publisher API key
        return []


class YelpFusionIntegration:
    """
    Yelp Fusion API integration via RapidAPI for local business discovery.
    Great for B2B lead generation targeting local businesses.
    """
    
    RAPIDAPI_HOST = "yelp-business-search.p.rapidapi.com"
    BASE_URL = "https://yelp-business-search.p.rapidapi.com/search"
    
    _instance = None
    
    def __new__(cls, api_key: Optional[str] = None):
        """Singleton pattern for connection reuse."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self, api_key: Optional[str] = None):
        if hasattr(self, 'initialized'):
            return
        self.api_key = api_key or os.getenv("RAPIDAPI_KEY")
        self.session = get_http_session()
        self.enabled = bool(self.api_key and self.api_key.strip())
        self.initialized = True
        
        if self.enabled:
            print(f"✅ Yelp Fusion enabled via RapidAPI")
        else:
            print(f"⚠️  Yelp Fusion disabled - RAPIDAPI_KEY not configured")
    
    def search_businesses(
        self,
        term: str = "software companies",
        location: str = "San Francisco, CA",
        categories: Optional[str] = None,
        radius: int = 40000,  # in meters (max 40km)
        limit: int = 20,
        sort_by: str = "best_match"  # best_match, rating, review_count, distance
    ) -> List[Dict[str, Any]]:
        """
        Search for businesses on Yelp.
        
        Args:
            term: Search term (e.g., "software companies", "marketing agencies")
            location: Location string (e.g., "San Francisco, CA", "New York")
            categories: Yelp category filter (e.g., "it,software,professional")
            radius: Search radius in meters (max 40000)
            limit: Number of results (max 50)
            sort_by: Sort order (best_match, rating, review_count, distance)
        
        Returns:
            List of leads extracted from business listings
        """
        if not self.enabled:
            print("Yelp Fusion not configured. Set RAPIDAPI_KEY in .env")
            return []
        
        headers = {
            "X-RapidAPI-Key": self.api_key,
            "X-RapidAPI-Host": self.RAPIDAPI_HOST
        }
        
        params = {
            "term": term,
            "location": location,
            "radius": str(min(radius, 40000)),
            "limit": str(min(limit, 50)),
            "sort_by": sort_by
        }
        
        if categories:
            params["categories"] = categories
        
        try:
            response = self.session.get(
                self.BASE_URL,
                headers=headers,
                params=params,
                timeout=15
            )
            response.raise_for_status()
            data = response.json()
            
            businesses = data.get("businesses", [])
            leads = self._transform_to_leads(businesses, term, location)
            
            print(f"Yelp Fusion found {len(leads)} businesses for: {term} in {location}")
            return leads
            
        except requests.RequestException as e:
            print(f"Yelp Fusion API error: {e}")
            return []
    
    def _transform_to_leads(
        self, 
        businesses: List[Dict], 
        search_term: str,
        search_location: str
    ) -> List[Dict[str, Any]]:
        """Transform Yelp business data to lead format."""
        leads = []
        
        for biz in businesses:
            # Extract address
            location_data = biz.get("location", {})
            address_parts = location_data.get("display_address", [])
            full_address = ", ".join(address_parts) if address_parts else ""
            
            # Extract categories
            categories = biz.get("categories", [])
            category_names = [cat.get("title", "") for cat in categories]
            
            # Generate email placeholder from business name
            biz_name = biz.get("name", "Unknown Business")
            slug = "".join(ch for ch in biz_name.lower() if ch.isalnum()) or "business"
            placeholder_email = f"contact@{slug[:30]}.yelp"
            
            lead = {
                "name": biz_name,
                "email": placeholder_email,
                "phone": biz.get("phone", "N/A") or "N/A",
                "source": "yelp_fusion",
                "source_id": biz.get("id"),
                "company_size": None,
                "extra_data": {
                    "company": biz_name,
                    "yelp_url": biz.get("url"),
                    "image_url": biz.get("image_url"),
                    "rating": biz.get("rating"),
                    "review_count": biz.get("review_count"),
                    "price": biz.get("price"),
                    "categories": category_names,
                    "address": full_address,
                    "city": location_data.get("city"),
                    "state": location_data.get("state"),
                    "zip_code": location_data.get("zip_code"),
                    "country": location_data.get("country"),
                    "coordinates": biz.get("coordinates"),
                    "is_closed": biz.get("is_closed", False),
                    "search_term": search_term,
                    "search_location": search_location,
                }
            }
            
            leads.append(lead)
        
        return leads


class GoogleSearchIntegration:
    """
    Google Custom Search API integration for website/company discovery.
    Enhanced wrapper around WebSearchService with lead extraction.
    """
    
    BASE_URL = "https://www.googleapis.com/customsearch/v1"
    
    _instance = None
    
    def __new__(cls, api_key: Optional[str] = None, cx: Optional[str] = None):
        """Singleton pattern for connection reuse."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self, api_key: Optional[str] = None, cx: Optional[str] = None):
        if hasattr(self, 'initialized'):
            return
        self.api_key = api_key or os.getenv("GOOGLE_API_KEY")
        self.cx = cx or os.getenv("GOOGLE_SEARCH_ENGINE_ID")
        self.session = get_http_session()
        self.enabled = bool(
            self.api_key and self.api_key.strip() and 
            self.cx and self.cx.strip()
        )
        self.initialized = True
        
        if self.enabled:
            print(f"✅ Google Custom Search enabled")
        else:
            print(f"⚠️  Google Search disabled - GOOGLE_API_KEY or GOOGLE_SEARCH_ENGINE_ID not configured")
    
    def search_websites(
        self,
        query: str,
        num_results: int = 10,
        site_filter: Optional[str] = None,
        file_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Search Google for websites/companies.
        
        Args:
            query: Search query (e.g., "manufacturing companies automation")
            num_results: Number of results (max 10 per request)
            site_filter: Limit to specific site (e.g., "linkedin.com")
            file_type: Filter by file type (e.g., "pdf")
        
        Returns:
            List of leads extracted from search results
        """
        if not self.enabled:
            print("Google Search not configured. Set GOOGLE_API_KEY and GOOGLE_SEARCH_ENGINE_ID")
            return []
        
        # Build query with filters
        full_query = query
        if site_filter:
            full_query = f"site:{site_filter} {query}"
        if file_type:
            full_query = f"filetype:{file_type} {full_query}"
        
        params = {
            "key": self.api_key,
            "cx": self.cx,
            "q": full_query,
            "num": min(num_results, 10)
        }
        
        try:
            response = self.session.get(
                self.BASE_URL,
                params=params,
                timeout=10
            )
            response.raise_for_status()
            data = response.json()
            
            items = data.get("items", [])
            leads = self._transform_to_leads(items, query)
            
            print(f"Google Search found {len(leads)} results for: {query}")
            return leads
            
        except requests.RequestException as e:
            print(f"Google Search API error: {e}")
            return []
    
    def _transform_to_leads(
        self, 
        items: List[Dict],
        search_query: str
    ) -> List[Dict[str, Any]]:
        """Transform Google search results to lead format."""
        from urllib.parse import urlparse
        
        leads = []
        
        for item in items:
            url = item.get("link", "")
            domain = urlparse(url).netloc if url else ""
            title = item.get("title", "Unknown Website")
            snippet = item.get("snippet", "")
            
            # Extract company name from title (usually "Company Name - ...")
            company_name = title.split(" - ")[0].split(" | ")[0].strip()
            
            # Generate email placeholder from domain
            clean_domain = domain.replace("www.", "")
            placeholder_email = f"contact@{clean_domain}" if clean_domain else "contact@website.search"
            
            lead = {
                "name": company_name or title,
                "email": placeholder_email,
                "phone": "N/A",
                "source": "google_search",
                "source_id": url,
                "company_size": None,
                "extra_data": {
                    "company": company_name,
                    "website": url,
                    "domain": domain,
                    "title": title,
                    "snippet": snippet,
                    "display_link": item.get("displayLink"),
                    "search_query": search_query,
                    "page_map": item.get("pagemap", {}),
                }
            }
            
            leads.append(lead)
        
        return leads
    
    def search_companies(
        self,
        industry: str,
        keywords: List[str] = None,
        location: Optional[str] = None,
        num_results: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Search for companies in a specific industry.
        
        Args:
            industry: Industry name (e.g., "manufacturing", "healthcare")
            keywords: Additional keywords (e.g., ["automation", "software"])
            location: Optional location filter
            num_results: Number of results
        
        Returns:
            List of leads from company websites
        """
        # Build search query
        query_parts = [industry, "companies"]
        if keywords:
            query_parts.extend(keywords)
        if location:
            query_parts.append(location)
        
        query = " ".join(query_parts)
        return self.search_websites(query, num_results)


# ========== HELPER FUNCTIONS ==========

def fetch_freelancer_leads(search_query: str = "automation crm") -> List[Dict[str, Any]]:
    """Fetch leads from Freelancer.com."""
    return FreelancerIntegration.parse_rss_feed(search_query=search_query, min_budget=500)


def fetch_google_search_leads(query: str = "software companies", num_results: int = 10) -> List[Dict[str, Any]]:
    """Fetch leads using Google Custom Search API."""
    try:
        google = GoogleSearchIntegration()
        if google.enabled:
            return google.search_websites(query=query, num_results=num_results)
    except Exception as e:
        print(f"Google Search error: {e}")
    return []


def fetch_yelp_leads(
    term: str = "software companies",
    location: str = "San Francisco, CA",
    limit: int = 20
) -> List[Dict[str, Any]]:
    """Fetch leads using Yelp Fusion API via RapidAPI."""
    try:
        yelp = YelpFusionIntegration()
        if yelp.enabled:
            return yelp.search_businesses(term=term, location=location, limit=limit)
    except Exception as e:
        print(f"Yelp Fusion error: {e}")
    return []


def fetch_remoteok_leads(tag: str = "dev") -> List[Dict[str, Any]]:
    """Fetch remote job leads from RemoteOK."""
    return RemoteOKIntegration.parse_rss_feed(tag=tag)


def fetch_weworkremotely_leads(category: str = "programming") -> List[Dict[str, Any]]:
    """Fetch remote job leads from We Work Remotely."""
    return WeWorkRemotelyIntegration.parse_rss_feed(category=category)


def get_available_platforms() -> Dict[str, Dict[str, Any]]:
    """
    Get list of all available platforms and their configuration status.
    Cached for 1 hour to avoid repeated env var lookups.
    
    Returns:
        Dict mapping platform name to configuration details
    """
    global _platform_cache, _platform_cache_time
    
    # Check cache
    current_time = time.time()
    if _platform_cache and _platform_cache_time:
        if current_time - _platform_cache_time < CACHE_TTL:
            return _platform_cache
    
    platforms = {
        "apollo": {
            "name": "Apollo.io",
            "type": "api",
            "category": "B2B Prospecting",
            "tier": "premium",
            "configured": bool(os.getenv("APOLLO_API_KEY")),
            "requires_api_key": True,
            "features": ["company_search", "contact_search", "enrichment"]
        },
        "linkedin": {
            "name": "LinkedIn (Proxycurl)",
            "type": "api",
            "category": "B2B Prospecting",
            "tier": "premium",
            "configured": bool(os.getenv("PROXYCURL_API_KEY")),
            "requires_api_key": True,
            "features": ["live_search", "csv_import", "contact_enrichment"]
        },
        "upwork": {
            "name": "Upwork",
            "type": "rss",
            "category": "Freelance Marketplace",
            "tier": "global",
            "configured": True,
            "requires_api_key": False,
            "features": ["job_search", "client_discovery"]
        },
        "freelancer": {
            "name": "Freelancer.com",
            "type": "rss",
            "category": "Freelance Marketplace",
            "tier": "global",
            "configured": True,
            "requires_api_key": False,
            "features": ["project_search", "client_discovery"]
        },
        "fiverr": {
            "name": "Fiverr",
            "type": "manual",
            "category": "Freelance Marketplace",
            "tier": "global",
            "configured": False,
            "requires_api_key": False,
            "features": ["buyer_requests"]
        },
        "wellfound": {
            "name": "Wellfound (AngelList)",
            "type": "scraping",
            "category": "Startup Jobs",
            "tier": "premium",
            "configured": False,
            "requires_api_key": False,
            "features": ["startup_jobs", "remote_positions"]
        },
        "remoteok": {
            "name": "Remote OK",
            "type": "rss",
            "category": "Remote Jobs",
            "tier": "global",
            "configured": True,
            "requires_api_key": False,
            "features": ["remote_jobs", "category_search"]
        },
        "weworkremotely": {
            "name": "We Work Remotely",
            "type": "rss",
            "category": "Remote Jobs",
            "tier": "global",
            "configured": True,
            "requires_api_key": False,
            "features": ["remote_jobs", "category_filter"]
        },
        "ycombinator": {
            "name": "Y Combinator Jobs",
            "type": "scraping",
            "category": "Startup Jobs",
            "tier": "premium",
            "configured": False,
            "requires_api_key": False,
            "features": ["yc_startup_jobs"]
        },
        "stackoverflow": {
            "name": "Stack Overflow Jobs",
            "type": "api",
            "category": "Tech Jobs",
            "tier": "global",
            "configured": False,
            "requires_api_key": True,
            "features": ["tech_jobs", "tag_search"]
        },
        "indeed": {
            "name": "Indeed",
            "type": "api",
            "category": "General Jobs",
            "tier": "global",
            "configured": bool(os.getenv("INDEED_PUBLISHER_KEY")),
            "requires_api_key": True,
            "features": ["job_search", "company_search"]
        },
        "google_search": {
            "name": "Google Custom Search",
            "type": "api",
            "category": "Website Search",
            "tier": "premium",
            "configured": bool(os.getenv("GOOGLE_API_KEY") and os.getenv("GOOGLE_SEARCH_ENGINE_ID")),
            "requires_api_key": True,
            "features": ["website_search", "company_discovery", "contact_extraction"]
        },
        "yelp_fusion": {
            "name": "Yelp Fusion (RapidAPI)",
            "type": "api",
            "category": "Local Business",
            "tier": "premium",
            "configured": bool(os.getenv("RAPIDAPI_KEY")),
            "requires_api_key": True,
            "features": ["business_search", "location_based", "ratings", "contact_info"]
        }
    }
    
    # Update cache
    _platform_cache = platforms
    _platform_cache_time = current_time
    
    return platforms


def search_all_platforms(
    query: str = "automation engineer",
    platforms: List[str] = None,
    max_results_per_platform: int = 50,
    parallel: bool = True
) -> Dict[str, List[Dict[str, Any]]]:
    """
    Search multiple platforms at once and aggregate results.
    Optimized with parallel execution for 3-5x faster results.
    
    Args:
        query: Search query/keywords
        platforms: List of platform names to search (default: all available)
        max_results_per_platform: Limit results per platform
        parallel: Use parallel execution (default: True for better performance)
    
    Returns:
        Dict mapping platform name to list of leads
    """
    available = get_available_platforms()
    if platforms is None:
        platforms = [p for p, info in available.items() if info["configured"]]
    
    if not platforms:
        return {}
    
    # Pre-initialize integrations (lazy loading)
    integrations = {}
    if "linkedin" in platforms and available.get("linkedin", {}).get("configured"):
        try:
            integrations["linkedin"] = LinkedInIntegration()
        except Exception as e:
            print(f"Failed to initialize LinkedIn: {e}")
    
    def search_platform(platform: str) -> tuple:
        """Search a single platform (thread-safe)."""
        try:
            if platform == "apollo" and available.get("apollo", {}).get("configured"):
                leads = fetch_apollo_leads(max_pages=1)[:max_results_per_platform]
            
            elif platform == "linkedin":
                linkedin = integrations.get("linkedin")
                if linkedin and linkedin.enabled:
                    leads = linkedin.search_people(query=query, limit=max_results_per_platform)
                else:
                    leads = []
            
            elif platform == "upwork":
                leads = fetch_upwork_leads()[:max_results_per_platform]
            
            elif platform == "freelancer":
                leads = fetch_freelancer_leads(query)[:max_results_per_platform]
            
            elif platform == "remoteok":
                leads = fetch_remoteok_leads("dev")[:max_results_per_platform]
            
            elif platform == "weworkremotely":
                leads = fetch_weworkremotely_leads("programming")[:max_results_per_platform]
            
            elif platform == "google_search":
                leads = fetch_google_search_leads(query=query, num_results=min(max_results_per_platform, 10))
            
            elif platform == "yelp_fusion":
                # For Yelp, use query as search term, default location
                leads = fetch_yelp_leads(term=query, location="United States", limit=min(max_results_per_platform, 50))
            
            else:
                leads = []
            
            return (platform, leads)
        
        except Exception as e:
            print(f"Error searching {platform}: {e}")
            return (platform, [])
    
    results = {}
    
    if parallel and len(platforms) > 1:
        # Parallel execution for 3-5x better performance
        max_workers = min(5, len(platforms))
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(search_platform, p): p for p in platforms}
            
            for future in as_completed(futures, timeout=60):
                try:
                    platform_name, leads = future.result(timeout=30)
                    results[platform_name] = leads
                except Exception as e:
                    platform = futures[future]
                    print(f"Error in parallel search for {platform}: {e}")
                    results[platform] = []
    else:
        # Sequential execution (fallback)
        for platform in platforms:
            platform_name, leads = search_platform(platform)
            results[platform_name] = leads
    
    return results


