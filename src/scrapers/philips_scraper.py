import json
from typing import List, Dict, Any, Optional
from urllib.parse import urljoin, quote
from datetime import datetime

from .base_scraper import BaseScraper
from ..config.settings import WEBSITES
from ..utils.logger import log
from ..utils.helpers import clean_text, generate_job_id, parse_date, make_absolute_url

class PhilipsScraper(BaseScraper):
    """Scraper for Philips careers website."""
    
    def __init__(self):
        super().__init__("Philips")
        self.config = WEBSITES.get("philips", {})
        self.base_url = self.config.get("careers_url", "https://www.careers.philips.com")
        self.api_base = "https://www.careers.philips.com/professional/jobs/api/jobs"
        
    def scrape_jobs(self) -> List[Dict[str, Any]]:
        """
        Scrape jobs from Philips careers website.
        
        Returns:
            List of job dictionaries
        """
        all_jobs = []
        
        try:
            # Try API-based approach first
            jobs = self._scrape_via_api()
            if jobs:
                all_jobs.extend(jobs)
            else:
                # Fallback to HTML scraping
                jobs = self._scrape_via_html()
                all_jobs.extend(jobs)
                
        except Exception as e:
            log.error(f"Error scraping Philips jobs: {e}")
            # Try alternative approach
            try:
                jobs = self._scrape_via_html()
                all_jobs.extend(jobs)
            except Exception as e2:
                log.error(f"Fallback scraping also failed: {e2}")
        
        return all_jobs
    
    def _scrape_via_api(self) -> List[Dict[str, Any]]:
        """
        Scrape jobs using Philips API if available.
        
        Returns:
            List of job dictionaries
        """
        jobs = []
        
        # Build search parameters for relevant keywords
        search_keywords = [
            "data scientist", "ai", "machine learning", 
            "ml engineer", "data engineer", "artificial intelligence"
        ]
        
        for keyword in search_keywords:
            try:
                # API parameters
                params = {
                    "keywords": keyword,
                    "location": "",  # We'll filter by location later
                    "offset": 0,
                    "limit": 100,
                    "sortBy": "relevance"
                }
                
                # Make API request
                response = self._make_request(self.api_base, params=params)
                
                if response.status_code == 200:
                    data = response.json()
                    
                    # Parse jobs from response
                    if "jobs" in data:
                        for job_data in data["jobs"]:
                            job = self._parse_api_job(job_data)
                            if job and job not in jobs:
                                jobs.append(job)
                                
                    log.info(f"Found {len(data.get('jobs', []))} jobs for keyword: {keyword}")
                    
            except Exception as e:
                log.debug(f"API scraping failed for keyword {keyword}: {e}")
                continue
        
        return jobs
    
    def _scrape_via_html(self) -> List[Dict[str, Any]]:
        """
        Scrape jobs by parsing HTML pages.
        
        Returns:
            List of job dictionaries
        """
        jobs = []
        
        # Search URLs for different regions
        search_urls = [
            f"{self.base_url}/professional/jobs?location=Netherlands",
            f"{self.base_url}/professional/jobs?location=Switzerland",
            f"{self.base_url}/professional/jobs?keywords=data+scientist",
            f"{self.base_url}/professional/jobs?keywords=ai+engineer",
            f"{self.base_url}/professional/jobs?keywords=machine+learning"
        ]
        
        for search_url in search_urls:
            try:
                log.info(f"Scraping: {search_url}")
                response = self._make_request(search_url)
                soup = self._parse_html(response.text)
                
                # Find job listings
                job_elements = soup.find_all("div", class_="job-tile") or \
                              soup.find_all("article", class_="job-listing") or \
                              soup.find_all("div", {"data-job-id": True})
                
                for element in job_elements:
                    job = self.parse_job_details(element)
                    if job and job not in jobs:
                        jobs.append(job)
                
                log.info(f"Found {len(job_elements)} job elements on page")
                
                # Check for pagination
                next_page = soup.find("a", {"aria-label": "Next page"}) or \
                           soup.find("a", class_="pagination-next")
                
                if next_page and next_page.get("href"):
                    # Limited pagination to avoid infinite loops
                    # This is handled by the max_pages config
                    pass
                    
            except Exception as e:
                log.error(f"Error scraping {search_url}: {e}")
                continue
        
        return jobs
    
    def parse_job_details(self, job_element: Any) -> Optional[Dict[str, Any]]:
        """
        Parse job details from HTML element.
        
        Args:
            job_element: BeautifulSoup element containing job data
            
        Returns:
            Dictionary with job details or None
        """
        try:
            # Try different selectors
            title_elem = job_element.find("h3") or \
                        job_element.find("h2", class_="job-title") or \
                        job_element.find("a", class_="job-link")
            
            if not title_elem:
                return None
            
            title = clean_text(title_elem.get_text())
            
            # Extract job URL
            url_elem = job_element.find("a", href=True)
            if url_elem:
                url = make_absolute_url(url_elem["href"], self.base_url)
            else:
                return None
            
            # Extract location
            location_elem = job_element.find("span", class_="location") or \
                           job_element.find("div", class_="job-location") or \
                           job_element.find("span", {"data-test": "job-location"})
            
            location = clean_text(location_elem.get_text()) if location_elem else "Not specified"
            
            # Extract job ID
            job_id = job_element.get("data-job-id") or \
                    job_element.get("id") or \
                    generate_job_id("Philips", title, location)
            
            # Extract description if available
            desc_elem = job_element.find("div", class_="job-description") or \
                       job_element.find("p", class_="job-summary")
            
            description = clean_text(desc_elem.get_text()) if desc_elem else ""
            
            # Extract posted date
            date_elem = job_element.find("span", class_="posted-date") or \
                       job_element.find("time")
            
            posted_date = None
            if date_elem:
                date_str = date_elem.get("datetime") or date_elem.get_text()
                posted_date = parse_date(date_str)
            
            return {
                "external_id": job_id,
                "title": title,
                "company": "Philips",
                "location": location,
                "description": description,
                "url": url,
                "posted_date": posted_date
            }
            
        except Exception as e:
            log.debug(f"Error parsing job element: {e}")
            return None
    
    def _parse_api_job(self, job_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Parse job from API response.
        
        Args:
            job_data: Job data from API
            
        Returns:
            Dictionary with job details or None
        """
        try:
            return {
                "external_id": job_data.get("id") or job_data.get("jobId"),
                "title": clean_text(job_data.get("title")),
                "company": "Philips",
                "location": clean_text(job_data.get("location", {}).get("city", "")) or \
                           clean_text(job_data.get("locationName", "")),
                "description": clean_text(job_data.get("description", "")),
                "url": make_absolute_url(
                    job_data.get("url") or f"/professional/jobs/{job_data.get('id')}",
                    self.base_url
                ),
                "posted_date": parse_date(job_data.get("postedDate"))
            }
        except Exception as e:
            log.debug(f"Error parsing API job: {e}")
            return None