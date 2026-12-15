"""
External platform integration helpers for multiple job/lead platforms.
Supports: Apollo, LinkedIn, Upwork, Freelancer, Fiverr, Wellfound, RemoteOK, 
WeWorkRemotely, YC Jobs, and more.
Direct API integration (alternative to n8n workflows).
Optimized for performance with connection pooling, caching, and parallel execution.
"""
import os
import re
import requests
from typing import List, Dict, Any, Optional
import feedparser
from datetime import datetime
import time
from functools import lru_cache
from concurrent.futures import ThreadPoolExecutor, as_completed
from ..services.lead_identity import synthetic_email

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


class GoogleMapsIntegration:
    """
    Google Maps Places API integration for local business lead generation.
    Searches for businesses by category/keyword and location with rich data.
    """
    
    BASE_URL = "https://maps.googleapis.com/maps/api/place"
    _instance = None
    
    def __new__(cls, api_key: Optional[str] = None):
        """Singleton pattern for connection reuse."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self, api_key: Optional[str] = None):
        if hasattr(self, '_initialized'):
            return
        self.api_key = api_key or os.getenv("GOOGLE_MAPS_API_KEY") or os.getenv("GOOGLE_API_KEY")
        self.enabled = bool(self.api_key)
        self.session = get_http_session()
        self._initialized = True
    
    def search_places(
        self, 
        query: str, 
        location: Optional[str] = None,
        radius: int = 50000,  # 50km default
        limit: int = 60
    ) -> List[Dict[str, Any]]:
        """
        Search for businesses on Google Maps.
        
        Args:
            query: Business type/keyword (e.g., "restaurant", "plumber", "real estate agent")
            location: City/address (e.g., "New York, NY", "San Francisco")
            radius: Search radius in meters (max 50,000)
            limit: Maximum number of results (API returns max 60)
        
        Returns:
            List of business leads with contact info and details
        """
        if not self.enabled:
            raise ValueError("Google Maps API key not configured")
        
        leads = []
        
        # Step 1: Text search to find places
        text_search_url = f"{self.BASE_URL}/textsearch/json"
        search_query = f"{query} in {location}" if location else query
        
        params = {
            "query": search_query,
            "key": self.api_key
        }
        
        if location and not any(x in query.lower() for x in ['in ', 'near ']):
            # Geocode location first to get lat/lng
            geocode_url = "https://maps.googleapis.com/maps/api/geocode/json"
            geo_params = {"address": location, "key": self.api_key}
            
            try:
                geo_response = self.session.get(geocode_url, params=geo_params, timeout=10)
                geo_data = geo_response.json()
                
                if geo_data.get("results"):
                    loc = geo_data["results"][0]["geometry"]["location"]
                    params["location"] = f"{loc['lat']},{loc['lng']}"
                    params["radius"] = radius
            except Exception as e:
                print(f"Geocoding warning: {e}")
        
        try:
            # Initial search
            response = self.session.get(text_search_url, params=params, timeout=15)
            response.raise_for_status()
            data = response.json()
            
            if data.get("status") not in ["OK", "ZERO_RESULTS"]:
                raise ValueError(f"Google Maps API error: {data.get('status')} - {data.get('error_message', '')}")
            
            places = data.get("results", [])
            
            # Pagination - get more results if available
            next_page_token = data.get("next_page_token")
            while next_page_token and len(places) < limit:
                time.sleep(2)  # Required delay for next_page_token
                page_params = {"pagetoken": next_page_token, "key": self.api_key}
                page_response = self.session.get(text_search_url, params=page_params, timeout=15)
                page_data = page_response.json()
                
                if page_data.get("status") == "OK":
                    places.extend(page_data.get("results", []))
                    next_page_token = page_data.get("next_page_token")
                else:
                    break
            
            # Step 2: Get detailed info for each place
            leads = self._get_place_details_batch(places[:limit])
            
        except requests.exceptions.RequestException as e:
            raise ValueError(f"Google Maps API request failed: {str(e)}")
        
        return leads
    
    def _get_place_details_batch(self, places: List[Dict]) -> List[Dict[str, Any]]:
        """Get detailed information for multiple places in parallel."""
        def get_details(place: Dict) -> Optional[Dict[str, Any]]:
            try:
                place_id = place.get("place_id")
                if not place_id:
                    return None
                
                # Get detailed place information
                details_url = f"{self.BASE_URL}/details/json"
                params = {
                    "place_id": place_id,
                    "fields": "name,formatted_address,formatted_phone_number,international_phone_number,website,rating,user_ratings_total,opening_hours,types,geometry,business_status",
                    "key": self.api_key
                }
                
                response = self.session.get(details_url, params=params, timeout=10)
                details_data = response.json()
                
                if details_data.get("status") != "OK":
                    return self._transform_place_basic(place)
                
                return self._transform_place_detailed(details_data.get("result", {}), place)
                
            except Exception as e:
                print(f"Error fetching place details: {e}")
                return self._transform_place_basic(place)
        
        # Use parallel execution for better performance
        max_workers = min(10, len(places))
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            results = list(executor.map(get_details, places))
        
        return [r for r in results if r is not None]
    
    def _transform_place_basic(self, place: Dict) -> Dict[str, Any]:
        """Transform basic place data to Lead format (fallback when details fail)."""
        return {
            "name": place.get("name", "Unknown Business"),
            "email": "",  # Not available in basic data
            "phone": place.get("formatted_phone_number", "N/A"),
            "source": "google_maps",
            "source_id": place.get("place_id"),
            "extra_data": {
                "address": place.get("formatted_address", ""),
                "rating": place.get("rating"),
                "total_ratings": place.get("user_ratings_total"),
                "types": place.get("types", []),
                "location": {
                    "lat": place.get("geometry", {}).get("location", {}).get("lat"),
                    "lng": place.get("geometry", {}).get("location", {}).get("lng")
                }
            }
        }
    
    def _transform_place_detailed(self, result: Dict, basic_place: Dict) -> Dict[str, Any]:
        """Transform detailed place data to Lead format."""
        # Extract phone number (prefer international format)
        phone = (result.get("international_phone_number") or 
                result.get("formatted_phone_number") or 
                basic_place.get("formatted_phone_number", "N/A"))
        
        # Try to extract email from website (not provided by API directly)
        website = result.get("website", "")
        
        return {
            "name": result.get("name", basic_place.get("name", "Unknown Business")),
            "email": "",  # Google Maps API doesn't provide emails
            "phone": phone,
            "source": "google_maps",
            "source_id": result.get("place_id") or basic_place.get("place_id"),
            "extra_data": {
                "address": result.get("formatted_address", ""),
                "website": website,
                "rating": result.get("rating"),
                "total_ratings": result.get("user_ratings_total"),
                "business_status": result.get("business_status"),
                "types": result.get("types", []),
                "opening_hours": result.get("opening_hours", {}).get("weekday_text", []),
                "location": {
                    "lat": result.get("geometry", {}).get("location", {}).get("lat"),
                    "lng": result.get("geometry", {}).get("location", {}).get("lng")
                },
                "google_maps_url": f"https://www.google.com/maps/place/?q=place_id:{result.get('place_id', '')}"
            }
        }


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
            raise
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
            email = synthetic_email("linkedin", slug)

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
                "email": synthetic_email("upwork", str(source_id)),  # Upwork exposes no address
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


def fetch_google_maps_leads(
    query: str = "restaurant",
    location: str = "New York, NY",
    radius: int = 50000,
    limit: int = 60
) -> List[Dict[str, Any]]:
    """
    Fetch business leads from Google Maps.
    
    Args:
        query: Business type/keyword (e.g., "plumber", "real estate agent")
        location: City or address to search in
        radius: Search radius in meters (default 50km)
        limit: Maximum number of results (max 60)
    
    Returns:
        List of business leads with contact info
    """
    google_maps = GoogleMapsIntegration()
    return google_maps.search_places(
        query=query,
        location=location,
        radius=radius,
        limit=limit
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
                    "email": synthetic_email("freelancer", str(source_id)),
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
                    "name": company,
                    "email": synthetic_email("remoteok", str(source_id)),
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
                    "name": company,
                    "email": synthetic_email("weworkremotely", str(source_id)),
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


class YellowPagesIntegration:
    """
    Yellow Pages web scraping for local business discovery.
    FREE - No API key required! Great for B2B local lead generation.
    """
    
    BASE_URL = "https://www.yellowpages.com"
    _instance = None
    
    def __new__(cls):
        """Singleton pattern for connection reuse."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if hasattr(self, 'initialized'):
            return
        self.session = get_http_session()
        self.enabled = True  # Always enabled - no API key needed!
        self.initialized = True
        print(f"✅ Yellow Pages enabled (FREE - no API key needed)")
    
    def search_businesses(
        self,
        term: str = "software companies",
        location: str = "San Francisco, CA",
        limit: int = 30
    ) -> List[Dict[str, Any]]:
        """
        Search Yellow Pages for local businesses (FREE).
        
        Args:
            term: Search term (e.g., "software companies", "plumber", "dentist")
            location: Location string (e.g., "San Francisco, CA", "New York, NY")
            limit: Number of results to return
        
        Returns:
            List of leads extracted from business listings
        """
        from urllib.parse import quote_plus
        from bs4 import BeautifulSoup
        
        leads = []
        encoded_term = quote_plus(term)
        encoded_location = quote_plus(location)
        
        # Yellow Pages search URL format
        search_url = f"{self.BASE_URL}/search?search_terms={encoded_term}&geo_location_terms={encoded_location}"
        
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Referer': 'https://www.yellowpages.com/',
                'DNT': '1'
            }
            
            response = self.session.get(search_url, headers=headers, timeout=15, allow_redirects=True)
            
            # Handle 403 gracefully
            if response.status_code == 403:
                print(f"⚠️  Yellow Pages blocked request (403) - site may be blocking scrapers")
                response.raise_for_status()
                return []
            
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Find all business listings
            listings = soup.find_all('div', class_='result', limit=limit)
            
            for listing in listings:
                try:
                    # Extract business name
                    name_elem = listing.find('a', class_='business-name')
                    name = name_elem.get_text(strip=True) if name_elem else "Unknown Business"
                    
                    # Extract phone
                    phone_elem = listing.find('div', class_='phones')
                    phone = phone_elem.get_text(strip=True) if phone_elem else "N/A"
                    
                    # Extract address
                    address_elem = listing.find('div', class_='street-address')
                    address = address_elem.get_text(strip=True) if address_elem else ""
                    
                    # Extract city, state, zip
                    locality_elem = listing.find('div', class_='locality')
                    locality = locality_elem.get_text(strip=True) if locality_elem else ""
                    
                    # Extract categories
                    categories_elem = listing.find('div', class_='categories')
                    categories = categories_elem.get_text(strip=True) if categories_elem else ""
                    
                    # Generate email placeholder
                    slug = "".join(ch for ch in name.lower() if ch.isalnum()) or "business"
                    placeholder_email = synthetic_email("yellowpages", slug)
                    
                    lead = {
                        "name": name,
                        "email": placeholder_email,
                        "phone": phone,
                        "source": "yellow_pages",
                        "source_id": None,
                        "company_size": None,
                        "extra_data": {
                            "company": name,
                            "address": address,
                            "locality": locality,
                            "categories": categories,
                            "search_term": term,
                            "search_location": location,
                        }
                    }
                    
                    leads.append(lead)
                    
                except Exception as e:
                    print(f"Error parsing listing: {e}")
                    continue
            
            print(f"Yellow Pages found {len(leads)} businesses for: {term} in {location}")
            return leads
            
        except requests.RequestException as e:
            print(f"Yellow Pages scraping error: {e}")
            # Re-raise so the caller can distinguish "blocked" from "no results".
            raise
            return []
        except Exception as e:
            print(f"Yellow Pages parsing error: {e}")
            return []


class GitHubIntegration:
    """
    GitHub search integration for finding developers and companies (FREE).
    No API key needed for basic search! Great for B2B tech lead generation.
    """
    
    BASE_URL = "https://api.github.com"
    _instance = None
    
    def __new__(cls):
        """Singleton pattern for connection reuse."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if hasattr(self, 'initialized'):
            return
        self.session = get_http_session()
        self.enabled = True  # Always enabled - no API key needed!
        self.initialized = True
        print(f"✅ GitHub search enabled (FREE - no API key needed)")
    
    def search_users(self, query: str = "python developer", location: str = None, limit: int = 30) -> List[Dict[str, Any]]:
        """
        Search GitHub for users/developers (FREE).
        
        Args:
            query: Search query (e.g., "python developer", "javascript", "react")
            location: Location filter (e.g., "San Francisco", "New York")
            limit: Number of results
        
        Returns:
            List of developer leads
        """
        leads = []
        search_query = query
        if location:
            search_query += f" location:{location}"
        
        try:
            url = f"{self.BASE_URL}/search/users"
            params = {
                "q": search_query,
                "per_page": min(limit, 100),
                "sort": "followers"
            }
            headers = {"Accept": "application/vnd.github.v3+json"}
            
            response = self.session.get(url, params=params, headers=headers, timeout=15)
            response.raise_for_status()
            data = response.json()
            
            for user in data.get("items", [])[:limit]:
                # Get user details
                user_url = user.get("url")
                user_response = self.session.get(user_url, headers=headers, timeout=10)
                user_data = user_response.json() if user_response.status_code == 200 else {}
                
                name = user_data.get("name") or user.get("login", "Unknown")
                email = user_data.get("email", "")
                company = user_data.get("company", "")
                bio = user_data.get("bio", "")
                
                # Generate email placeholder if not available
                if not email:
                    slug = user.get("login", "user").lower()
                    email = synthetic_email("github", slug)
                
                lead = {
                    "name": name,
                    "email": email,
                    "phone": "N/A",
                    "source": "github",
                    "source_id": user.get("id"),
                    "company_size": None,
                    "extra_data": {
                        "company": company,
                        "github_url": user.get("html_url"),
                        "username": user.get("login"),
                        "bio": bio,
                        "location": user_data.get("location"),
                        "followers": user.get("followers", 0),
                        "public_repos": user_data.get("public_repos", 0),
                        "blog": user_data.get("blog"),
                        "twitter": user_data.get("twitter_username"),
                        "hireable": user_data.get("hireable"),
                    }
                }
                leads.append(lead)
            
            print(f"GitHub found {len(leads)} developers for: {query}")
            return leads
            
        except Exception as e:
            print(f"GitHub search error: {e}")
            # Re-raise so the caller can distinguish "blocked" from "no results".
            raise
            return []


class HackerNewsIntegration:
    """
    Hacker News Who's Hiring thread scraper (FREE).
    Monthly hiring posts with thousands of tech job opportunities.
    """
    
    BASE_URL = "https://hacker-news.firebaseio.com/v0"
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if hasattr(self, 'initialized'):
            return
        self.session = get_http_session()
        self.enabled = True
        self.initialized = True
        print(f"✅ Hacker News Who's Hiring enabled (FREE)")
    
    def search_who_is_hiring(self, keywords: str = "python", limit: int = 50) -> List[Dict[str, Any]]:
        """
        Search latest Hacker News Who's Hiring thread (FREE).
        
        Args:
            keywords: Keywords to filter jobs (e.g., "python", "remote", "senior")
            limit: Number of results
        
        Returns:
            List of job/company leads
        """
        from bs4 import BeautifulSoup
        import re
        
        leads = []
        
        try:
            # Search for latest "Who is hiring?" post
            algolia_url = "https://hn.algolia.com/api/v1/search"
            params = {
                "query": "Who is hiring?",
                "tags": "story",
                "hitsPerPage": 1
            }
            
            response = self.session.get(algolia_url, params=params, timeout=15)
            data = response.json()
            
            if not data.get("hits"):
                return []
            
            story_id = data["hits"][0]["objectID"]
            
            # Get comments from the hiring thread
            item_url = f"{self.BASE_URL}/item/{story_id}.json"
            item_response = self.session.get(item_url, timeout=15)
            item_data = item_response.json()
            
            comment_ids = item_data.get("kids", [])[:limit * 2]  # Get more to filter
            
            keywords_lower = keywords.lower().split()
            
            for comment_id in comment_ids[:limit]:
                try:
                    comment_url = f"{self.BASE_URL}/item/{comment_id}.json"
                    comment_response = self.session.get(comment_url, timeout=10)
                    comment_data = comment_response.json()
                    
                    if not comment_data:
                        continue
                    
                    text = comment_data.get("text", "")
                    soup = BeautifulSoup(text, 'html.parser')
                    clean_text = soup.get_text()
                    
                    # Filter by keywords
                    if keywords and not any(kw in clean_text.lower() for kw in keywords_lower):
                        continue
                    
                    # Extract company name (usually in first line)
                    lines = clean_text.split('\n')
                    company = lines[0][:100] if lines else "Unknown Company"
                    
                    # Try to extract email
                    email_match = re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', clean_text)
                    email = (
                        email_match.group(0)
                        if email_match
                        # Guessing jobs@<company>.com produced malformed values
                        # ("jobs@notion|engineer,desi.com") that failed
                        # validation, and worse, occasionally a *valid*
                        # address at a real company nobody opted in to.
                        else synthetic_email("hackernews", str(comment_id))
                    )
                    
                    # Try to extract location
                    location_match = re.search(r'(Remote|REMOTE|SF|San Francisco|NYC|New York|London|Berlin|Austin)', clean_text)
                    location = location_match.group(0) if location_match else ""
                    
                    lead = {
                        "name": company,
                        "email": email,
                        "phone": "N/A",
                        "source": "hackernews",
                        "source_id": str(comment_id),
                        "company_size": None,
                        "extra_data": {
                            "company": company,
                            "description": clean_text[:500],
                            "location": location,
                            "hn_url": f"https://news.ycombinator.com/item?id={comment_id}",
                            "posted_by": comment_data.get("by"),
                        }
                    }
                    leads.append(lead)
                    
                    if len(leads) >= limit:
                        break
                        
                except Exception as e:
                    continue
            
            print(f"Hacker News found {len(leads)} hiring posts for: {keywords}")
            return leads
            
        except Exception as e:
            print(f"Hacker News search error: {e}")
            # Re-raise so the caller can distinguish "blocked" from "no results".
            raise
            return []


class ProductHuntIntegration:
    """
    Product Hunt scraper for finding new startups and makers (FREE).
    Great for B2B SaaS lead generation.
    """
    
    BASE_URL = "https://www.producthunt.com"
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if hasattr(self, 'initialized'):
            return
        self.session = get_http_session()
        self.enabled = True
        self.initialized = True
        print(f"✅ Product Hunt enabled (FREE)")
    
    def search_products(self, category: str = "developer-tools", limit: int = 30) -> List[Dict[str, Any]]:
        """
        Search Product Hunt for new products/startups (FREE).
        
        Args:
            category: Category slug (developer-tools, marketing, design, etc.)
            limit: Number of results
        
        Returns:
            List of startup/maker leads
        """
        from bs4 import BeautifulSoup
        
        leads = []
        
        try:
            # Use RSS feed (free and easy)
            feed_url = f"{self.BASE_URL}/feed"
            if category:
                feed_url = f"{self.BASE_URL}/topics/{category}/feed"
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'application/rss+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Referer': 'https://www.producthunt.com/',
                'DNT': '1'
            }
            
            response = self.session.get(feed_url, headers=headers, timeout=15, allow_redirects=True)
            
            # Handle 403 gracefully
            if response.status_code == 403:
                print(f"⚠️  Product Hunt blocked request (403) - site may require authentication")
                response.raise_for_status()
                return []
            
            response.raise_for_status()
            
            import feedparser
            feed = feedparser.parse(response.content)
            
            for entry in feed.entries[:limit]:
                title = entry.get('title', 'Unknown Product')
                description = entry.get('summary', '')
                link = entry.get('link', '')
                
                # Extract maker/company from description
                soup = BeautifulSoup(description, 'html.parser')
                clean_desc = soup.get_text()
                
                # Generate placeholder email
                slug = "".join(ch for ch in title.lower() if ch.isalnum())[:20]
                email = synthetic_email("producthunt", slug)
                
                lead = {
                    "name": title,
                    "email": email,
                    "phone": "N/A",
                    "source": "producthunt",
                    "source_id": link.split('/')[-1] if link else None,
                    "company_size": None,
                    "extra_data": {
                        "company": title,
                        "description": clean_desc[:500],
                        "product_url": link,
                        "category": category,
                        "published": entry.get('published', ''),
                    }
                }
                leads.append(lead)
            
            print(f"Product Hunt found {len(leads)} products in: {category}")
            return leads
            
        except Exception as e:
            print(f"Product Hunt search error: {e}")
            # Re-raise so the caller can distinguish "blocked" from "no results".
            raise
            return []


class RedditIntegration:
    """
    Reddit search integration for finding users, discussions, and opportunities (FREE).
    Great for niche community targeting and B2B prospecting.
    """
    
    BASE_URL = "https://www.reddit.com"
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if hasattr(self, 'initialized'):
            return
        self.session = get_http_session()
        self.client_id = os.getenv("REDDIT_CLIENT_ID")
        self.client_secret = os.getenv("REDDIT_CLIENT_SECRET")
        # A descriptive UA is required by Reddit's API rules.
        self.user_agent = os.getenv(
            "REDDIT_USER_AGENT", "leadgen/1.0 (lead discovery)"
        )
        self._token = None
        # Reddit closed unauthenticated .json access — every request now returns
        # 403 regardless of user-agent, so credentials are not optional.
        self.enabled = bool(self.client_id and self.client_secret)
        self.initialized = True
        if self.enabled:
            print("✅ Reddit search enabled (OAuth)")
        else:
            print(
                "⚠️  Reddit disabled — set REDDIT_CLIENT_ID and "
                "REDDIT_CLIENT_SECRET (free: reddit.com/prefs/apps, type 'script')"
            )

    def _get_token(self) -> Optional[str]:
        """Fetch an app-only OAuth token (client_credentials)."""
        if self._token:
            return self._token
        response = requests.post(
            "https://www.reddit.com/api/v1/access_token",
            auth=(self.client_id, self.client_secret),
            data={"grant_type": "client_credentials"},
            headers={"User-Agent": self.user_agent},
            timeout=15,
        )
        response.raise_for_status()
        self._token = response.json().get("access_token")
        return self._token
    
    def search_posts(self, query: str = "hiring", subreddit: str = None, limit: int = 50) -> List[Dict[str, Any]]:
        """
        Search Reddit for posts and extract leads (FREE).
        
        Args:
            query: Search keywords (e.g., "hiring", "freelance", "looking for")
            subreddit: Specific subreddit to search (e.g., "forhire", "startups")
            limit: Number of results
        
        Returns:
            List of leads from Reddit posts
        """
        from bs4 import BeautifulSoup
        import re
        
        leads = []
        
        try:
            if not self.enabled:
                raise ValueError(
                    "Reddit needs OAuth credentials. Set REDDIT_CLIENT_ID and "
                    "REDDIT_CLIENT_SECRET in .env — create a free 'script' app "
                    "at https://www.reddit.com/prefs/apps"
                )

            # oauth.reddit.com with a bearer token. www.reddit.com/*.json now
            # returns 403 to every unauthenticated client.
            base = "https://oauth.reddit.com"
            if subreddit:
                search_url = f"{base}/r/{subreddit}/search"
            else:
                search_url = f"{base}/search"
            
            params = {
                "q": query,
                "limit": limit,
                "sort": "new",
                "restrict_sr": "on" if subreddit else "off"
            }
            
            headers = {
                "User-Agent": self.user_agent,
                "Authorization": f"Bearer {self._get_token()}",
            }
            response = self.session.get(search_url, params=params, headers=headers, timeout=15)
            response.raise_for_status()
            data = response.json()
            
            for post in data.get("data", {}).get("children", [])[:limit]:
                post_data = post.get("data", {})
                
                title = post_data.get("title", "")
                selftext = post_data.get("selftext", "")
                author = post_data.get("author", "")
                subreddit_name = post_data.get("subreddit", "")
                permalink = post_data.get("permalink", "")
                
                # Extract email if present
                email_match = re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', selftext)
                email = email_match.group(0) if email_match else f"{author}@reddit.com"
                
                # Extract company/name from title
                name = title[:100] if title else f"u/{author}"
                
                lead = {
                    "name": name,
                    "email": email,
                    "phone": "N/A",
                    "source": "reddit",
                    "source_id": post_data.get("id"),
                    "company_size": None,
                    "extra_data": {
                        "company": name,
                        "author": author,
                        "subreddit": subreddit_name,
                        "title": title,
                        "description": selftext[:500],
                        "reddit_url": f"https://reddit.com{permalink}",
                        "upvotes": post_data.get("ups", 0),
                        "comments": post_data.get("num_comments", 0),
                    }
                }
                leads.append(lead)
            
            print(f"Reddit found {len(leads)} posts for: {query}")
            return leads
            
        except Exception as e:
            print(f"Reddit search error: {e}")
            # Re-raise so the caller can distinguish "blocked" from "no results".
            raise
            return []


class DevToIntegration:
    """
    Dev.to (developer community) integration for finding tech writers and developers (FREE).
    Public API with no authentication required.
    """
    
    BASE_URL = "https://dev.to/api"
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if hasattr(self, 'initialized'):
            return
        self.session = get_http_session()
        self.enabled = True
        self.initialized = True
        print(f"✅ Dev.to enabled (FREE)")
    
    def search_articles(self, tag: str = "python", limit: int = 30) -> List[Dict[str, Any]]:
        """
        Search Dev.to articles and extract author leads (FREE).
        
        Args:
            tag: Topic tag (python, javascript, react, devops, etc.)
            limit: Number of results
        
        Returns:
            List of developer/writer leads
        """
        leads = []
        
        try:
            url = f"{self.BASE_URL}/articles"
            params = {
                "tag": tag,
                "per_page": min(limit, 100),
                "top": 7  # Top posts from last week
            }
            
            response = self.session.get(url, params=params, timeout=15)
            response.raise_for_status()
            articles = response.json()
            
            # Track unique authors
            seen_authors = set()
            
            for article in articles[:limit]:
                user_data = article.get("user", {})
                username = user_data.get("username", "")
                
                # Skip duplicates
                if username in seen_authors:
                    continue
                seen_authors.add(username)
                
                name = user_data.get("name") or username
                profile_url = f"https://dev.to/{username}"
                
                # Generate email placeholder
                email = synthetic_email("devto", username)
                
                lead = {
                    "name": name,
                    "email": email,
                    "phone": "N/A",
                    "source": "devto",
                    "source_id": user_data.get("user_id"),
                    "company_size": None,
                    "extra_data": {
                        "company": name,
                        "username": username,
                        "profile_url": profile_url,
                        "profile_image": user_data.get("profile_image"),
                        "twitter": user_data.get("twitter_username"),
                        "github": user_data.get("github_username"),
                        "website": user_data.get("website_url"),
                        "article_title": article.get("title"),
                        "article_url": article.get("url"),
                        "tags": article.get("tag_list", []),
                    }
                }
                leads.append(lead)
            
            print(f"Dev.to found {len(leads)} developers for tag: {tag}")
            return leads
            
        except Exception as e:
            print(f"Dev.to search error: {e}")
            # Re-raise so the caller can distinguish "blocked" from "no results".
            raise
            return []


class DribbbleIntegration:
    """
    Dribbble integration for finding designers and creative professionals (FREE).
    Uses public RSS feeds - no API key required.
    """
    
    BASE_URL = "https://dribbble.com"
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if hasattr(self, 'initialized'):
            return
        self.session = get_http_session()
        self.enabled = True
        self.initialized = True
        print(f"✅ Dribbble enabled (FREE)")
    
    def search_designers(self, tag: str = "ui-design", limit: int = 30) -> List[Dict[str, Any]]:
        """
        Search Dribbble for designers via RSS feed (FREE).
        
        Args:
            tag: Design tag (ui-design, logo, branding, illustration, etc.)
            limit: Number of results
        
        Returns:
            List of designer leads
        """
        leads = []
        
        try:
            # Use RSS feed (public, no auth)
            feed_url = f"{self.BASE_URL}/tags/{tag}.rss"
            
            response = self.session.get(feed_url, timeout=15)
            response.raise_for_status()
            
            import feedparser
            feed = feedparser.parse(response.content)
            
            seen_authors = set()
            
            for entry in feed.entries[:limit]:
                author = entry.get('author', 'Unknown Designer')
                
                # Skip duplicates
                if author in seen_authors:
                    continue
                seen_authors.add(author)
                
                title = entry.get('title', '')
                link = entry.get('link', '')
                
                # Extract username from link
                import re
                username_match = re.search(r'dribbble\.com/([^/]+)/', link)
                username = username_match.group(1) if username_match else author.lower().replace(' ', '')
                
                profile_url = f"{self.BASE_URL}/{username}"
                email = synthetic_email("dribbble", username)
                
                lead = {
                    "name": author,
                    "email": email,
                    "phone": "N/A",
                    "source": "dribbble",
                    "source_id": username,
                    "company_size": None,
                    "extra_data": {
                        "company": author,
                        "username": username,
                        "profile_url": profile_url,
                        "shot_title": title,
                        "shot_url": link,
                        "tag": tag,
                    }
                }
                leads.append(lead)
            
            print(f"Dribbble found {len(leads)} designers for tag: {tag}")
            return leads
            
        except Exception as e:
            print(f"Dribbble search error: {e}")
            # Re-raise so the caller can distinguish "blocked" from "no results".
            raise
            return []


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
        # Prefer a dedicated Custom Search key; fall back to the shared key so
        # single-key setups keep working. Custom Search can't share a
        # Maps-restricted key (it's not a Maps Platform API).
        self.api_key = api_key or os.getenv("GOOGLE_SEARCH_API_KEY") or os.getenv("GOOGLE_API_KEY")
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

            # A 403 from Custom Search has two distinct causes, and Google's
            # message tells them apart. Steering the operator to the wrong one
            # wastes a lot of time (the same key works for Places either way),
            # so classify it:
            #   * "…are blocked"  -> API_KEY_SERVICE_BLOCKED: the key's API
            #     restrictions don't allow Custom Search. Fix on the key.
            #   * "has not been used… or it is disabled" -> the API isn't
            #     enabled on the project. Fix in the API library.
            if response.status_code == 403:
                detail = ""
                try:
                    detail = response.json().get("error", {}).get("message", "")
                except Exception:
                    pass
                low = detail.lower()
                enable_url = (
                    "https://console.cloud.google.com/apis/library/"
                    "customsearch.googleapis.com"
                )
                if "block" in low or "restrict" in low:
                    guidance = (
                        "Google Custom Search is blocked by this API key's "
                        "restrictions — the key is allowed to call Maps/Places "
                        "but not the Custom Search API. Fix: on the key used "
                        "for search (GOOGLE_SEARCH_API_KEY if set, otherwise "
                        "GOOGLE_API_KEY), add 'Custom Search API' to its allowed "
                        "APIs (or set 'Don't restrict key'). Custom Search is "
                        "not a Maps product, so it can't live on a Maps-only "
                        f"key. Also ensure it's enabled: {enable_url}."
                    )
                else:
                    guidance = (
                        "Google Custom Search API is not enabled for this key's "
                        f"project. Enable it at {enable_url} (it is separate "
                        "from the Places API)."
                    )
                raise RuntimeError(
                    guidance + (f" Google said: {detail}" if detail else "")
                )

            response.raise_for_status()
            data = response.json()

            items = data.get("items", [])
            leads = self._transform_to_leads(items, query)

            print(f"Google Search found {len(leads)} results for: {query}")
            return leads

        except requests.RequestException as e:
            print(f"Google Search API error: {e}")
            # Re-raise so search_all_platforms can classify and report it,
            # rather than reporting an empty result as "found nothing".
            raise
    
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
            
            # No address is published; never guess contact@{domain} — that is
            # a deliverable mailbox at a real company nobody opted in from.
            placeholder_email = synthetic_email("google_search", url or title)
            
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
    google = GoogleSearchIntegration()
    if google.enabled:
        return google.search_websites(query=query, num_results=num_results)


def fetch_yellow_pages_leads(
    term: str = "software companies",
    location: str = "San Francisco, CA",
    limit: int = 30
) -> List[Dict[str, Any]]:
    """Fetch leads from Yellow Pages (FREE - no API key needed)."""
    yp = YellowPagesIntegration()
    return yp.search_businesses(term=term, location=location, limit=limit)


def fetch_github_leads(
    query: str = "python developer",
    location: str = None,
    limit: int = 30
) -> List[Dict[str, Any]]:
    """Fetch developer leads from GitHub (FREE)."""
    gh = GitHubIntegration()
    return gh.search_users(query=query, location=location, limit=limit)


def fetch_hackernews_leads(
    keywords: str = "python",
    limit: int = 50
) -> List[Dict[str, Any]]:
    """Fetch hiring leads from Hacker News (FREE)."""
    hn = HackerNewsIntegration()
    return hn.search_who_is_hiring(keywords=keywords, limit=limit)


def fetch_producthunt_leads(
    category: str = "developer-tools",
    limit: int = 30
) -> List[Dict[str, Any]]:
    """Fetch startup leads from Product Hunt (FREE)."""
    ph = ProductHuntIntegration()
    return ph.search_products(category=category, limit=limit)


def fetch_reddit_leads(
    query: str = "hiring",
    subreddit: str = None,
    limit: int = 50
) -> List[Dict[str, Any]]:
    """Fetch leads from Reddit (FREE)."""
    reddit = RedditIntegration()
    return reddit.search_posts(query=query, subreddit=subreddit, limit=limit)


def fetch_devto_leads(
    tag: str = "python",
    limit: int = 30
) -> List[Dict[str, Any]]:
    """Fetch developer leads from Dev.to (FREE)."""
    devto = DevToIntegration()
    return devto.search_articles(tag=tag, limit=limit)


def fetch_dribbble_leads(
    tag: str = "ui-design",
    limit: int = 30
) -> List[Dict[str, Any]]:
    """Fetch designer leads from Dribbble (FREE)."""
    dribbble = DribbbleIntegration()
    return dribbble.search_designers(tag=tag, limit=limit)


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
        "google_maps": {
            "name": "Google Maps",
            "type": "api",
            "category": "Local Business",
            "tier": "premium",
            "configured": bool(os.getenv("GOOGLE_MAPS_API_KEY") or os.getenv("GOOGLE_API_KEY")),
            "requires_api_key": True,
            "features": ["business_search", "location_based", "contact_info", "ratings"]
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
            "configured": bool((os.getenv("GOOGLE_SEARCH_API_KEY") or os.getenv("GOOGLE_API_KEY")) and os.getenv("GOOGLE_SEARCH_ENGINE_ID")),
            "requires_api_key": True,
            "features": ["website_search", "company_discovery", "contact_extraction"]
        },
        "yellow_pages": {
            "name": "Yellow Pages",
            "type": "scraping",
            "category": "Local Business",
            "tier": "free",
            # yellowpages.com returns 403 to automated requests regardless of
            # user-agent, so every search wasted a round trip and reported a
            # failure. `configured` is what puts a platform in the default
            # search list, so it has to be False to actually drop it.
            "configured": False,
            "unavailable_reason": (
                "Yellow Pages blocks automated access (HTTP 403). Needs a "
                "residential proxy or an official API to re-enable."
            ),
            "requires_api_key": False,
            "features": ["business_search", "location_based", "contact_info", "categories"]
        },
        "github": {
            "name": "GitHub",
            "type": "api",
            "category": "Developer Search",
            "tier": "free",
            "configured": True,  # FREE - no API key needed!
            "requires_api_key": False,
            "features": ["developer_search", "company_search", "location_based", "skill_filtering"]
        },
        "hackernews": {
            "name": "Hacker News (Who's Hiring)",
            "type": "scraping",
            "category": "Tech Jobs",
            "tier": "free",
            "configured": True,
            "requires_api_key": False,
            "features": ["job_search", "company_discovery", "tech_hiring"]
        },
        "producthunt": {
            "name": "Product Hunt",
            "type": "rss",
            "category": "Startup Discovery",
            "tier": "free",
            "configured": True,
            "requires_api_key": False,
            "features": ["startup_discovery", "product_launches", "maker_leads"]
        },
        "reddit": {
            "configured": bool(
                os.getenv("REDDIT_CLIENT_ID") and os.getenv("REDDIT_CLIENT_SECRET")
            ),
            "unavailable_reason": (
                "Reddit requires OAuth. Create a free 'script' app at "
                "reddit.com/prefs/apps and set REDDIT_CLIENT_ID / "
                "REDDIT_CLIENT_SECRET in .env"
            ),
            "name": "Reddit",
            "type": "api",
            "category": "Community Search",
            "tier": "free",
            "requires_api_key": True,
            "features": ["community_search", "discussion_leads", "niche_targeting", "hiring_posts"]
        },
        "devto": {
            "name": "Dev.to",
            "type": "api",
            "category": "Developer Community",
            "tier": "free",
            "configured": True,
            "requires_api_key": False,
            "features": ["developer_search", "tech_writers", "content_creators"]
        },
        "dribbble": {
            "name": "Dribbble",
            "type": "rss",
            "category": "Designer Community",
            "tier": "free",
            "configured": True,
            "requires_api_key": False,
            "features": ["designer_search", "creative_professionals", "portfolio_discovery"]
        }
    }
    
    # Update cache
    _platform_cache = platforms
    _platform_cache_time = current_time
    
    return platforms





def collapse_job_postings(leads: List[Dict[str, Any]], source: str) -> List[Dict[str, Any]]:
    """One lead per company, not one per job advert.

    Job boards return postings. Mapping each posting straight to a lead gives
    you the same company three times with a fabricated contact called
    "Hiring Manager at <company>" — which is not a person, and not three
    prospects. For B2B prospecting the company is the entity, and several open
    roles at once is a stronger buying signal than one, so the roles are kept
    together on a single record.
    """
    by_company: Dict[str, Dict[str, Any]] = {}

    for lead in leads:
        extra = lead.get("extra_data") or {}
        company = (extra.get("company") or "").strip()
        if not company or company.lower() in ("unknown company", "unknown"):
            # No company to group on — keep it as-is rather than merging
            # unrelated postings together.
            by_company[f"__ungrouped__{lead.get('source_id')}"] = lead
            continue

        key = company.lower()
        role = extra.get("job_title") or extra.get("title") or ""
        # Feed titles are usually "Company: Role" — keep just the role.
        if role.lower().startswith(company.lower() + ":"):
            role = role[len(company) + 1:].strip()

        if key not in by_company:
            merged = dict(lead)
            merged["name"] = company
            merged_extra = dict(extra)
            merged_extra["open_roles"] = [role] if role else []
            merged_extra["role_count"] = 1 if role else 0
            merged_extra.pop("job_title", None)
            merged["extra_data"] = merged_extra
            by_company[key] = merged
        else:
            existing = by_company[key]["extra_data"]
            if role and role not in existing["open_roles"]:
                existing["open_roles"].append(role)
                existing["role_count"] = len(existing["open_roles"])

    return list(by_company.values())


def _split_query_location(query: str) -> tuple:
    """Split "plumbers in Austin, TX" into ("plumbers", "Austin, TX").

    Returns the whole query and an empty location when no place is stated.
    """
    import re as _re

    match = _re.search(r"\s+in\s+(.+)$", query, flags=_re.IGNORECASE)
    if match:
        return query[: match.start()].strip(), match.group(1).strip()
    return query.strip(), ""


def _record_platform_error(
    errors: Dict[str, Dict[str, str]], platform: str, exc: Exception
) -> None:
    """Classify a platform failure so the caller can act on it.

    These used to collapse into `results[platform] = []`, which is
    indistinguishable from "this platform found nothing". A search would report
    success while three of its sources were actually blocked, and the only
    trace was a line in the server console.
    """
    status = getattr(getattr(exc, "response", None), "status_code", None)
    # Request URLs carry API keys as query params (?key=...); never echo them.
    text = re.sub(r"([?&](?:key|api_key|apikey|token|access_token)=)[^&\s'\"]+", r"\1REDACTED", str(exc))

    # A configuration failure the operator can actually fix — keep the full
    # message (it carries the console URL and the exact remedy) rather than the
    # generic 403 line. Covers both Custom Search 403 sub-cases: API disabled
    # ("is not enabled") and key restriction ("Custom Search is blocked").
    if "is not enabled" in text or "PERMISSION_DENIED" in text or "Custom Search" in text:
        kind, message = "not_configured", text
    elif status in (401, 403) or "403" in text:
        kind, message = "blocked", (
            f"{platform} refused the request (HTTP {status or 403}). The site "
            "blocks automated access from this address."
        )
    elif status == 404 or "404" in text:
        kind, message = "not_found", (
            f"{platform} returned 404 — the search URL or page layout has changed."
        )
    elif status == 429:
        kind, message = "rate_limited", f"{platform} is rate limiting. Try again later."
    elif isinstance(exc, requests.Timeout):
        kind, message = "timeout", f"{platform} did not respond in time."
    elif isinstance(exc, requests.ConnectionError):
        kind, message = "unreachable", f"Could not reach {platform}."
    else:
        kind, message = "error", f"{platform}: {exc.__class__.__name__}: {text[:180]}"

    errors[platform] = {"kind": kind, "message": message}


def search_all_platforms(
    query: str = "automation engineer",
    platforms: List[str] = None,
    max_results_per_platform: int = 50,
    parallel: bool = True,
    errors: Optional[Dict[str, Dict[str, str]]] = None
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
    if errors is None:
        errors = {}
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
    
    if "google_maps" in platforms and available.get("google_maps", {}).get("configured"):
        try:
            integrations["google_maps"] = GoogleMapsIntegration()
        except Exception as e:
            print(f"Failed to initialize Google Maps: {e}")
    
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
            
            elif platform == "google_maps":
                google_maps = integrations.get("google_maps")
                if google_maps and google_maps.enabled:
                    # Extract location if present in query (e.g., "restaurants in New York")
                    location = None
                    if " in " in query.lower():
                        parts = query.lower().split(" in ", 1)
                        query_term = parts[0].strip()
                        location = parts[1].strip()
                    else:
                        query_term = query
                    
                    leads = google_maps.search_places(
                        query=query_term, 
                        location=location,
                        limit=max_results_per_platform
                    )
                else:
                    leads = []
            
            elif platform == "upwork":
                leads = fetch_upwork_leads()[:max_results_per_platform]
            
            elif platform == "freelancer":
                leads = collapse_job_postings(
                    fetch_freelancer_leads(query)[:max_results_per_platform], platform
                )
            
            elif platform == "remoteok":
                leads = collapse_job_postings(
                    fetch_remoteok_leads("dev")[:max_results_per_platform], platform
                )
            
            elif platform == "weworkremotely":
                leads = collapse_job_postings(
                    fetch_weworkremotely_leads("programming"), platform
                )[:max_results_per_platform]
            
            elif platform == "google_search":
                leads = fetch_google_search_leads(query=query, num_results=min(max_results_per_platform, 10))
            
            elif platform == "yellow_pages":
                # Yellow Pages is a US directory and needs a real place, not a
                # country. Pull a location out of the query when one is stated
                # ("plumbers in Austin, TX"); otherwise leave it empty rather
                # than pinning every search to "United States", which returned
                # nothing useful for a query like "SaaS companies in UK".
                term, place = _split_query_location(query)
                leads = fetch_yellow_pages_leads(
                    term=term, location=place, limit=min(max_results_per_platform, 30)
                )
            
            elif platform == "github":
                # GitHub developer search
                leads = fetch_github_leads(query=query, location=None, limit=min(max_results_per_platform, 30))
            
            elif platform == "hackernews":
                # Hacker News Who's Hiring
                leads = fetch_hackernews_leads(keywords=query, limit=min(max_results_per_platform, 50))
            
            elif platform == "producthunt":
                # Product Hunt - extract category from query if possible
                leads = fetch_producthunt_leads(category="developer-tools", limit=min(max_results_per_platform, 30))
            
            elif platform == "reddit":
                # Reddit search - can target specific subreddits
                subreddit = "forhire" if "hiring" in query.lower() else None
                leads = fetch_reddit_leads(query=query, subreddit=subreddit, limit=min(max_results_per_platform, 50))
            
            elif platform == "devto":
                # Dev.to - extract tag from query (default to python)
                tag = query.lower().split()[0] if query else "python"
                leads = fetch_devto_leads(tag=tag, limit=min(max_results_per_platform, 30))
            
            elif platform == "dribbble":
                # Dribbble - extract design tag from query
                tag = "ui-design" if "ui" in query.lower() else "design"
                leads = fetch_dribbble_leads(tag=tag, limit=min(max_results_per_platform, 30))
            
            else:
                leads = []
            
            return (platform, leads)
        
        except Exception as e:
            print(f"Error searching {platform}: {e}")
            _record_platform_error(errors, platform, e)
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
                    _record_platform_error(errors, platform, e)
                    results[platform] = []
    else:
        # Sequential execution (fallback)
        for platform in platforms:
            platform_name, leads = search_platform(platform)
            results[platform_name] = leads
    
    return results


