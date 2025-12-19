"""Web scraping service for extracting leads from websites."""
import requests
from bs4 import BeautifulSoup
from typing import Dict, List, Optional
import time
from urllib.parse import urljoin, urlparse


class WebScraperService:
    """Service for web scraping operations."""
    
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
    
    def scrape_url(
        self,
        url: str,
        selectors: Dict[str, str],
        pagination_enabled: bool = False,
        pagination_selector: Optional[str] = None,
        max_pages: int = 1
    ) -> List[Dict[str, str]]:
        """
        Scrape data from a URL using CSS selectors.
        
        Args:
            url: Target URL to scrape
            selectors: Dict mapping field names to CSS selectors
            pagination_enabled: Whether to follow pagination
            pagination_selector: CSS selector for next page link
            max_pages: Maximum pages to scrape
            
        Returns:
            List of dictionaries containing scraped data
        """
        all_results = []
        current_url = url
        pages_scraped = 0
        
        while current_url and pages_scraped < max_pages:
            try:
                # Fetch the page
                response = requests.get(current_url, headers=self.headers, timeout=30)
                response.raise_for_status()
                
                # Parse HTML
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Extract data using selectors
                page_results = self._extract_data(soup, selectors)
                all_results.extend(page_results)
                
                pages_scraped += 1
                
                # Check for next page
                if pagination_enabled and pagination_selector and pages_scraped < max_pages:
                    next_page = self._find_next_page(soup, pagination_selector, current_url)
                    if next_page:
                        current_url = next_page
                        time.sleep(2)  # Rate limiting
                    else:
                        break
                else:
                    break
                    
            except requests.RequestException as e:
                print(f"Error scraping {current_url}: {e}")
                break
            except Exception as e:
                print(f"Unexpected error: {e}")
                break
        
        return all_results
    
    def _extract_data(self, soup: BeautifulSoup, selectors: Dict[str, str]) -> List[Dict[str, str]]:
        """
        Extract data from parsed HTML using CSS selectors.
        
        Supports two modes:
        1. Item-based: Extract multiple items (list of people/companies)
        2. Single-page: Extract one set of data from the page
        """
        results = []
        
        # Check if we have a container selector for multiple items
        container_selector = selectors.get('_container')
        
        if container_selector:
            # Item-based extraction (e.g., list of people)
            containers = soup.select(container_selector)
            
            for container in containers:
                item_data = {}
                for field, selector in selectors.items():
                    if field == '_container':
                        continue
                    
                    element = container.select_one(selector)
                    if element:
                        # Try to get text, or specific attribute
                        if selector.endswith('[href]'):
                            item_data[field] = element.get('href', '')
                        elif selector.endswith('[src]'):
                            item_data[field] = element.get('src', '')
                        else:
                            item_data[field] = element.get_text(strip=True)
                
                if item_data:  # Only add if we extracted some data
                    results.append(item_data)
        else:
            # Single-page extraction
            item_data = {}
            for field, selector in selectors.items():
                element = soup.select_one(selector)
                if element:
                    if selector.endswith('[href]'):
                        item_data[field] = element.get('href', '')
                    elif selector.endswith('[src]'):
                        item_data[field] = element.get('src', '')
                    else:
                        item_data[field] = element.get_text(strip=True)
            
            if item_data:
                results.append(item_data)
        
        return results
    
    def _find_next_page(self, soup: BeautifulSoup, selector: str, current_url: str) -> Optional[str]:
        """Find the next page URL using pagination selector."""
        next_element = soup.select_one(selector)
        
        if next_element:
            # Try to get href attribute
            next_url = next_element.get('href')
            
            if next_url:
                # Handle relative URLs
                if not next_url.startswith('http'):
                    next_url = urljoin(current_url, next_url)
                return next_url
        
        return None
    
    def test_selectors(self, url: str, selectors: Dict[str, str]) -> Dict:
        """
        Test CSS selectors on a URL without saving.
        
        Returns preview of what would be extracted.
        """
        try:
            response = requests.get(url, headers=self.headers, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            results = self._extract_data(soup, selectors)
            
            return {
                "success": True,
                "results_count": len(results),
                "preview": results[:5],  # Return first 5 results as preview
                "message": f"Found {len(results)} items"
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": f"Failed to scrape: {str(e)}"
            }
    
    def validate_url(self, url: str) -> bool:
        """Validate that URL is accessible."""
        try:
            # Try HEAD request first (faster)
            response = requests.head(url, headers=self.headers, timeout=10, allow_redirects=True)
            if response.status_code < 400:
                return True
            
            # Fallback to GET if HEAD fails (some servers don't support HEAD)
            response = requests.get(url, headers=self.headers, timeout=10, allow_redirects=True)
            return response.status_code < 400
        except:
            return False
    
    def get_page_title(self, url: str) -> Optional[str]:
        """Get page title for preview."""
        try:
            response = requests.get(url, headers=self.headers, timeout=10)
            soup = BeautifulSoup(response.content, 'html.parser')
            title = soup.find('title')
            return title.get_text(strip=True) if title else None
        except:
            return None
