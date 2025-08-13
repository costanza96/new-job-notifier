from typing import Dict, Type, Optional
from .base_scraper import BaseScraper
from .philips_scraper import PhilipsScraper
from ..config.settings import WEBSITES
from ..utils.logger import log

# Registry of available scrapers
SCRAPER_REGISTRY: Dict[str, Type[BaseScraper]] = {
    "philips": PhilipsScraper,
}

class ScraperFactory:
    """Factory class for creating scraper instances."""
    
    @staticmethod
    def create_scraper(source_name: str) -> Optional[BaseScraper]:
        """
        Create a scraper instance for the given source.
        
        Args:
            source_name: Name of the job source
            
        Returns:
            Scraper instance or None if not found
        """
        source_lower = source_name.lower()
        
        # Check if scraper is registered
        if source_lower not in SCRAPER_REGISTRY:
            log.error(f"No scraper found for source: {source_name}")
            return None
        
        # Check if source is enabled in config
        config = WEBSITES.get(source_lower, {})
        if not config.get("enabled", False):
            log.warning(f"Scraper for {source_name} is disabled in configuration")
            return None
        
        try:
            scraper_class = SCRAPER_REGISTRY[source_lower]
            return scraper_class()
        except Exception as e:
            log.error(f"Error creating scraper for {source_name}: {e}")
            return None
    
    @staticmethod
    def get_all_scrapers() -> Dict[str, BaseScraper]:
        """
        Get all enabled scraper instances.
        
        Returns:
            Dictionary of source name to scraper instance
        """
        scrapers = {}
        
        for source_name in SCRAPER_REGISTRY.keys():
            scraper = ScraperFactory.create_scraper(source_name)
            if scraper:
                scrapers[source_name] = scraper
        
        return scrapers
    
    @staticmethod
    def register_scraper(source_name: str, scraper_class: Type[BaseScraper]):
        """
        Register a new scraper class.
        
        Args:
            source_name: Name of the job source
            scraper_class: Scraper class to register
        """
        SCRAPER_REGISTRY[source_name.lower()] = scraper_class
        log.info(f"Registered scraper for {source_name}")