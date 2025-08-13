import hashlib
import re
from datetime import datetime
from typing import Optional, Dict, Any
from urllib.parse import urljoin, urlparse

def generate_job_id(company: str, title: str, location: str) -> str:
    """
    Generate a unique ID for a job based on company, title, and location.
    
    Args:
        company: Company name
        title: Job title
        location: Job location
        
    Returns:
        MD5 hash of the combined fields
    """
    combined = f"{company.lower()}_{title.lower()}_{location.lower()}"
    return hashlib.md5(combined.encode()).hexdigest()

def clean_text(text: Optional[str]) -> str:
    """
    Clean and normalize text by removing extra whitespace and special characters.
    
    Args:
        text: Text to clean
        
    Returns:
        Cleaned text
    """
    if not text:
        return ""
    
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Remove leading/trailing whitespace
    text = text.strip()
    
    return text

def parse_date(date_str: Optional[str]) -> Optional[datetime]:
    """
    Parse various date formats commonly used in job postings.
    
    Args:
        date_str: Date string to parse
        
    Returns:
        Parsed datetime or None if parsing fails
    """
    if not date_str:
        return None
    
    date_formats = [
        "%Y-%m-%d",
        "%d-%m-%Y",
        "%Y/%m/%d",
        "%d/%m/%Y",
        "%B %d, %Y",
        "%d %B %Y",
        "%b %d, %Y",
        "%d %b %Y",
    ]
    
    for fmt in date_formats:
        try:
            return datetime.strptime(date_str.strip(), fmt)
        except ValueError:
            continue
    
    # Try relative dates
    date_str_lower = date_str.lower()
    if "today" in date_str_lower or "vandaag" in date_str_lower:
        return datetime.now()
    elif "yesterday" in date_str_lower or "gisteren" in date_str_lower:
        from datetime import timedelta
        return datetime.now() - timedelta(days=1)
    
    return None

def is_valid_url(url: str) -> bool:
    """
    Check if a URL is valid.
    
    Args:
        url: URL to validate
        
    Returns:
        True if valid, False otherwise
    """
    try:
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except:
        return False

def make_absolute_url(url: str, base_url: str) -> str:
    """
    Convert a relative URL to an absolute URL.
    
    Args:
        url: URL to convert (may be relative or absolute)
        base_url: Base URL for relative URLs
        
    Returns:
        Absolute URL
    """
    if not url:
        return ""
    
    return urljoin(base_url, url)

def truncate_text(text: str, max_length: int = 500, suffix: str = "...") -> str:
    """
    Truncate text to a maximum length.
    
    Args:
        text: Text to truncate
        max_length: Maximum length
        suffix: Suffix to add if truncated
        
    Returns:
        Truncated text
    """
    if not text or len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix

def extract_salary(text: str) -> Optional[Dict[str, Any]]:
    """
    Extract salary information from text.
    
    Args:
        text: Text containing salary information
        
    Returns:
        Dictionary with salary information or None
    """
    if not text:
        return None
    
    # Common salary patterns
    patterns = [
        r'€\s*(\d+(?:\.\d{3})*(?:,\d+)?)\s*-\s*€\s*(\d+(?:\.\d{3})*(?:,\d+)?)',
        r'(\d+(?:\.\d{3})*(?:,\d+)?)\s*-\s*(\d+(?:\.\d{3})*(?:,\d+)?)\s*EUR',
        r'CHF\s*(\d+(?:\'\d{3})*(?:\.\d+)?)\s*-\s*CHF\s*(\d+(?:\'\d{3})*(?:\.\d+)?)',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            try:
                min_salary = match.group(1).replace('.', '').replace(',', '.').replace("'", "")
                max_salary = match.group(2).replace('.', '').replace(',', '.').replace("'", "")
                
                return {
                    "min": float(min_salary),
                    "max": float(max_salary),
                    "currency": "EUR" if "€" in text or "EUR" in text else "CHF"
                }
            except:
                continue
    
    return None

def is_remote_job(text: str) -> bool:
    """
    Check if a job is remote based on text content.
    
    Args:
        text: Job description or location text
        
    Returns:
        True if job appears to be remote
    """
    if not text:
        return False
    
    remote_keywords = [
        "remote", "work from home", "wfh", "anywhere", "distributed",
        "thuiswerk", "vanuit huis", "op afstand", "télétravail"
    ]
    
    text_lower = text.lower()
    return any(keyword in text_lower for keyword in remote_keywords)