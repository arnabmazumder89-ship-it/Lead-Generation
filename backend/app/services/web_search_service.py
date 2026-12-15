"""
Web Search Service for finding real companies and leads online.
Supports Google Custom Search API and web scraping.
"""
import re
import requests
from typing import List, Dict, Any, Optional
from bs4 import BeautifulSoup
from urllib.parse import urlparse, urljoin
from ..core.config import settings


class WebSearchService:
    """Service for searching the web and extracting lead information."""
    
    def __init__(self):
        # Prefer a dedicated Custom Search key; fall back to the shared key.
        # Lets GOOGLE_API_KEY stay Maps-restricted while Custom Search uses its
        # own key (or the same one, when GOOGLE_SEARCH_API_KEY is unset).
        self.google_api_key = settings.GOOGLE_SEARCH_API_KEY or settings.GOOGLE_API_KEY
        self.google_cx = settings.GOOGLE_SEARCH_ENGINE_ID
        # Check if both values exist and are not empty strings
        self.enabled = bool(self.google_api_key and self.google_api_key.strip() and 
                           self.google_cx and self.google_cx.strip())
        
        if self.enabled:
            print(f"✅ Web Search enabled - API key: {self.google_api_key[:10]}..., CX: {self.google_cx}")
        else:
            print(f"⚠️  Web Search disabled - API key present: {bool(self.google_api_key and self.google_api_key.strip())}, CX present: {bool(self.google_cx and self.google_cx.strip())}")
    
    def search_google(self, query: str, num_results: int = 10) -> List[Dict[str, Any]]:
        """
        Search Google for companies/websites matching the query.
        
        Args:
            query: Search query (e.g., "manufacturing companies automation software")
            num_results: Number of results to return (max 10 per request)
            
        Returns:
            List of search results with URLs and snippets
        """
        if not self.enabled:
            print("Google Search API not configured. Set GOOGLE_API_KEY and GOOGLE_SEARCH_ENGINE_ID")
            return []
        
        try:
            url = "https://www.googleapis.com/customsearch/v1"
            
            # Refine query to exclude common noise
            refined_query = f"{query} -site:reddit.com -site:quora.com -site:wikipedia.org -site:youtube.com -site:pinterest.com"
            
            params = {
                "key": self.google_api_key,
                "cx": self.google_cx,
                "q": refined_query,
                "num": min(num_results, 10)
            }
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            results = []
            
            for item in data.get("items", []):
                results.append({
                    "title": item.get("title"),
                    "url": item.get("link"),
                    "snippet": item.get("snippet"),
                    "domain": urlparse(item.get("link", "")).netloc
                })
            
            print(f"Google Search found {len(results)} results for: {query}")
            return results
            
        except Exception as e:
            print(f"Google Search error: {e}")
            return []
    
    def extract_contact_info(self, url: str, crawl_contact_pages: bool = True) -> Dict[str, Any]:
        """
        Scrape a website to extract contact information.
        
        Args:
            url: Website URL to scrape
            crawl_contact_pages: Whether to visit linked "Contact Us" pages if no email found
            
        Returns:
            Dict with extracted emails, phone numbers, company info
        """
        extracted_data = {
            "url": url,
            "company_name": "",
            "emails": [],
            "phones": [],
            "contact_pages": [],
            "success": False,
            "error": None
        }
        
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.5",
                # "Accept-Encoding": "gzip, deflate, br", # Removing compression to simplify debugging
                "DNT": "1",
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1"
            }
            
            print(f"   Scraping main page: {url}")
            response = requests.get(url, headers=headers, timeout=15, allow_redirects=True)
            
            # Skip 403/blocked sites silently
            if response.status_code in [403, 406]:
                print(f"⚠️  Access denied for {url} ({response.status_code}) - skipping")
                extracted_data["error"] = f"Access denied ({response.status_code})"
                return extracted_data
            
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            text = soup.get_text()
            
            # Extract basic info
            title = soup.find('title')
            extracted_data["company_name"] = title.string.strip() if title and title.string else urlparse(url).netloc
            extracted_data["success"] = True
            
            # Helper to extract emails and phones from text
            def extract_from_text(content_text):
                # emails
                email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
                found_emails = list(set(re.findall(email_pattern, content_text)))
                # filter bad emails
                clean_emails = [
                    e for e in found_emails 
                    if not any(x in e.lower() for x in ['example.com', 'test.com', 'gmail.com', 'yahoo.com', 'hotmail.com', '.png', '.jpg', '.jpeg', '.gif'])
                ]
                
                # phones
                phone_pattern = r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
                found_phones = list(set(re.findall(phone_pattern, content_text)))
                return clean_emails, found_phones

            # 1. Extract from Homepage
            emails, phones = extract_from_text(text)
            extracted_data["emails"].extend(emails)
            extracted_data["phones"].extend(phones)
            
            # Find contact links
            contact_links = []
            for link in soup.find_all('a', href=True):
                href = link['href'].lower()
                link_text = link.get_text().strip().lower()
                if any(word in href or word in link_text for word in ['contact', 'about', 'team', 'connect']):
                    full_url = urljoin(url, link['href'])
                    # Simple check to keep within same domain or relevant subdomains
                    if urlparse(full_url).netloc == urlparse(url).netloc:
                        # Score the link relevance
                        score = 0
                        if "contact" in href or "contact" in link_text:
                            score += 2
                        if "about" in href or "about" in link_text:
                            score += 1
                        
                        contact_links.append((score, full_url))
            
            # Sort by score desc, then unique urls
            contact_links.sort(key=lambda x: x[0], reverse=True)
            unique_links = []
            seen = set()
            for score, link in contact_links:
                if link not in seen:
                    unique_links.append(link)
                    seen.add(link)
            
            extracted_data["contact_pages"] = unique_links[:5]
            
            # 2. Crawl Contact Pages if enabled and no emails found (or just to be thorough)
            # If we don't have at least one email, we DEFINITELY dig deeper.
            if crawl_contact_pages and not extracted_data["emails"] and unique_links:
                print(f"   No emails on homepage. Visiting {len(unique_links[:2])} contact pages...")
                
                for link in unique_links[:2]: # Visit max 2 contact pages
                    try:
                        print(f"     -> Visiting: {link}")
                        sub_resp = requests.get(link, headers=headers, timeout=10)
                        if sub_resp.status_code == 200:
                            sub_soup = BeautifulSoup(sub_resp.content, 'html.parser')
                            sub_text = sub_soup.get_text()
                            sub_emails, sub_phones = extract_from_text(sub_text)
                            
                            if sub_emails:
                                print(f"        Found {len(sub_emails)} emails!")
                                extracted_data["emails"].extend(sub_emails)
                            if sub_phones:
                                extracted_data["phones"].extend(sub_phones)
                                
                            # If we found an email, we can stop crawling to save time? 
                            # Maybe continue to 2nd page just in case.
                    except Exception as sub_e:
                        print(f"        Failed to visit {link}: {sub_e}")
                        continue

            # Final cleanup
            extracted_data["emails"] = list(set(extracted_data["emails"]))[:5]
            extracted_data["phones"] = list(set(extracted_data["phones"]))[:3]

            return extracted_data
            
        except Exception as e:
            print(f"Error scraping {url}: {e}")
            extracted_data["error"] = str(e)
            return extracted_data
    
    def find_companies(self, industry: str, keywords: List[str], max_results: int = 10) -> List[Dict[str, Any]]:

        """
        Find companies in a specific industry using web search.
        
        Args:
            industry: Industry name (e.g., "manufacturing", "healthcare")
            keywords: Additional keywords (e.g., ["automation", "software"])
            max_results: Maximum number of companies to find
            
        Returns:
            List of companies with contact information
        """
        # Build search query
        query = f"{industry} companies {' '.join(keywords)}"
        
        # Search Google
        search_results = self.search_google(query, max_results)
        
        companies = []
        for result in search_results:
            # Extract contact info from each website
            contact_info = self.extract_contact_info(result["url"])
            
            if contact_info["success"] and contact_info["emails"]:
                companies.append({
                    "name": result["title"],
                    "domain": result["domain"],
                    "url": result["url"],
                    "description": result["snippet"],
                    "email": contact_info["emails"][0] if contact_info["emails"] else None,
                    "phone": contact_info["phones"][0] if contact_info["phones"] else None,
                    "all_emails": contact_info["emails"],
                    "all_phones": contact_info["phones"],
                    "contact_pages": contact_info["contact_pages"]
                })
        
        print(f"Found {len(companies)} companies with contact info")
        return companies
    
    def search_by_product_description(self, product_description: str, target_criteria: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Search for potential customers based on product description.
        
        Args:
            product_description: Description of your product/service
            target_criteria: Optional criteria (industry, size, etc.)
            
        Returns:
            List of potential customer companies
        """
        # Extract key terms from product description
        keywords = []
        if "automation" in product_description.lower():
            keywords.append("automation")
        if "crm" in product_description.lower():
            keywords.append("crm")
        if "sales" in product_description.lower():
            keywords.append("sales")
        
        # Use target criteria if provided
        industries = []
        if target_criteria:
            industries = [target_criteria]
        else:
            # Default industries that often need automation
            industries = ["manufacturing", "healthcare", "e-commerce", "logistics"]
        
        all_companies = []
        for industry in industries[:2]:  # Limit to 2 industries to avoid rate limits
            companies = self.find_companies(industry, keywords, max_results=5)
            all_companies.extend(companies)
        
        return all_companies


# Create singleton instance
web_search_service = WebSearchService()
