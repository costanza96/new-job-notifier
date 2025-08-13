from datetime import datetime
from typing import Optional
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, Index
from sqlalchemy.sql import func

from ..config.database import Base

class Job(Base):
    """Job model representing scraped job postings."""
    
    __tablename__ = "jobs"
    
    # Primary key
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # Job identifiers
    external_id = Column(String(255), unique=True, nullable=False)
    
    # Job details
    title = Column(String(500), nullable=False)
    company = Column(String(255), nullable=False)
    location = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    url = Column(String(1000), nullable=False)
    
    # Source information
    source_website = Column(String(255), nullable=False)
    
    # Dates
    posted_date = Column(DateTime, nullable=True)
    scraped_at = Column(DateTime, server_default=func.now(), nullable=False)
    
    # Status
    notified = Column(Boolean, default=False, nullable=False)
    
    # Indexes for better query performance
    __table_args__ = (
        Index('idx_external_id', 'external_id'),
        Index('idx_company_location', 'company', 'location'),
        Index('idx_notified', 'notified'),
        Index('idx_scraped_at', 'scraped_at'),
    )
    
    def __repr__(self):
        return f"<Job(id={self.id}, title='{self.title}', company='{self.company}', location='{self.location}')>"
    
    def to_dict(self) -> dict:
        """Convert job to dictionary."""
        return {
            "id": self.id,
            "external_id": self.external_id,
            "title": self.title,
            "company": self.company,
            "location": self.location,
            "description": self.description,
            "url": self.url,
            "source_website": self.source_website,
            "posted_date": self.posted_date.isoformat() if self.posted_date else None,
            "scraped_at": self.scraped_at.isoformat() if self.scraped_at else None,
            "notified": self.notified
        }
    
    @classmethod
    def from_scraper_data(cls, data: dict, source_website: str) -> "Job":
        """
        Create a Job instance from scraper data.
        
        Args:
            data: Dictionary containing job data from scraper
            source_website: Name of the source website
            
        Returns:
            Job instance
        """
        return cls(
            external_id=data.get("external_id"),
            title=data.get("title"),
            company=data.get("company"),
            location=data.get("location"),
            description=data.get("description"),
            url=data.get("url"),
            source_website=source_website,
            posted_date=data.get("posted_date"),
            notified=False
        )
    
    def matches_criteria(self, job_keywords: list, location_keywords: list) -> bool:
        """
        Check if job matches the filtering criteria.
        
        Args:
            job_keywords: List of job title keywords to match
            location_keywords: List of location keywords to match
            
        Returns:
            True if job matches criteria, False otherwise
        """
        # Check job title match
        title_lower = self.title.lower() if self.title else ""
        title_match = any(keyword in title_lower for keyword in job_keywords)
        
        # Check location match
        location_lower = self.location.lower() if self.location else ""
        location_match = any(keyword in location_lower for keyword in location_keywords)
        
        return title_match and location_match