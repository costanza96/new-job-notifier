from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
import time
import requests
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from requests.exceptions import RequestException, Timeout

from ..models.job import Job
from ..config.settings import USER_AGENT, REQUEST_DELAY, MAX_RETRIES, TIMEOUT, JOB_KEYWORDS, LOCATION_KEYWORDS
from ..utils.logger import log
from ..utils.helpers import clean_text, is_valid_url

class BaseScraper(ABC):
    """Abstract base class for all job scrapers."""
    
    def __init__(self, source_name: str):
        """
        Initialize the base scraper.
        
        Args:
            source_name: Name of the job source website
        """
        self.source_name = source_name
        self.session = self._create_session()
        self.job_keywords = JOB_KEYWORDS
        self.location_keywords = LOCATION_KEYWORDS
        
    def _create_session(self) -> requests.Session:
        """Create a requests session with proper headers."""
        session = requests.Session()
        session.headers.update({
            'User-Agent': USER_AGENT,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        })
        return session
    
    @retry(
        stop=stop_after_attempt(MAX_RETRIES),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=retry_if_exception_type(RequestException)
    )
    def _make_request(self, url: str, **kwargs) -> requests.Response:
        """
        Make an HTTP request with retry logic.
        
        Args:
            url: URL to request
            **kwargs: Additional arguments for requests
            
        Returns:
            Response object
        """
        log.debug(f"Making request to: {url}")
        
        # Add timeout if not specified
        if 'timeout' not in kwargs:
            kwargs['timeout'] = TIMEOUT
        
        response = self.session.get(url, **kwargs)
        response.raise_for_status()
        
        # Respect rate limiting
        time.sleep(REQUEST_DELAY)
        
        return response
    
    def _parse_html(self, html: str) -> BeautifulSoup:
        """
        Parse HTML content with BeautifulSoup.
        
        Args:
            html: HTML content to parse
            
        Returns:
            BeautifulSoup object
        """
        return BeautifulSoup(html, 'lxml')
    
    @abstractmethod
    def scrape_jobs(self) -> List[Dict[str, Any]]:
        """
        Scrape jobs from the website.
        
        Returns:
            List of job dictionaries
        """
        pass
    
    @abstractmethod
    def parse_job_details(self, job_element: Any) -> Optional[Dict[str, Any]]:
        """
        Parse individual job details from a job element.
        
        Args:
            job_element: Job element from the webpage
            
        Returns:
            Dictionary with job details or None if parsing fails
        """
        pass
    
    def filter_jobs(self, jobs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Filter jobs based on configured criteria.
        
        Args:
            jobs: List of job dictionaries
            
        Returns:
            Filtered list of jobs
        """
        filtered_jobs = []
        
        for job in jobs:
            if self._matches_criteria(job):
                filtered_jobs.append(job)
                log.info(f"Job matches criteria: {job.get('title')} at {job.get('location')}")
            else:
                log.debug(f"Job filtered out: {job.get('title')} at {job.get('location')}")
        
        log.info(f"Filtered {len(filtered_jobs)} jobs from {len(jobs)} total")
        return filtered_jobs
    
    def _matches_criteria(self, job: Dict[str, Any]) -> bool:
        """
        Check if a job matches the filtering criteria.
        
        Args:
            job: Job dictionary
            
        Returns:
            True if job matches criteria
        """
        title = clean_text(job.get('title', '')).lower()
        location = clean_text(job.get('location', '')).lower()
        description = clean_text(job.get('description', '')).lower()
        
        # Check job title/description match
        job_match = False
        for keyword in self.job_keywords:
            if keyword in title or keyword in description:
                job_match = True
                break
        
        if not job_match:
            return False
        
        # Check location match
        location_match = False
        for keyword in self.location_keywords:
            if keyword in location:
                location_match = True
                break
        
        return location_match
    
    def validate_job(self, job: Dict[str, Any]) -> bool:
        """
        Validate that a job has all required fields.
        
        Args:
            job: Job dictionary
            
        Returns:
            True if valid
        """
        required_fields = ['external_id', 'title', 'company', 'location', 'url']
        
        for field in required_fields:
            if not job.get(field):
                log.warning(f"Job missing required field '{field}': {job}")
                return False
        
        # Validate URL
        if not is_valid_url(job['url']):
            log.warning(f"Invalid URL in job: {job['url']}")
            return False
        
        return True
    
    def run(self) -> List[Job]:
        """
        Run the scraper and return Job objects.
        
        Returns:
            List of Job objects
        """
        try:
            log.info(f"Starting scraper for {self.source_name}")
            
            # Scrape jobs
            raw_jobs = self.scrape_jobs()
            log.info(f"Scraped {len(raw_jobs)} jobs from {self.source_name}")
            
            # Filter jobs
            filtered_jobs = self.filter_jobs(raw_jobs)
            
            # Validate and convert to Job objects
            job_objects = []
            for job_data in filtered_jobs:
                if self.validate_job(job_data):
                    job = Job.from_scraper_data(job_data, self.source_name)
                    job_objects.append(job)
            
            log.info(f"Returning {len(job_objects)} valid jobs from {self.source_name}")
            return job_objects
            
        except Exception as e:
            log.error(f"Error running scraper for {self.source_name}: {e}")
            raise