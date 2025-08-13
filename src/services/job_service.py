from typing import List, Optional, Dict, Any
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from ..models.job import Job
from ..config.database import get_db
from ..utils.logger import log

class JobService:
    """Service for managing job records in the database."""
    
    @staticmethod
    def create_job(job_data: Dict[str, Any], db: Session) -> Optional[Job]:
        """
        Create a new job record.
        
        Args:
            job_data: Dictionary containing job data
            db: Database session
            
        Returns:
            Created Job object or None if already exists
        """
        try:
            job = Job(**job_data)
            db.add(job)
            db.commit()
            db.refresh(job)
            log.info(f"Created new job: {job.title} at {job.company}")
            return job
        except IntegrityError:
            db.rollback()
            log.debug(f"Job already exists: {job_data.get('external_id')}")
            return None
        except Exception as e:
            db.rollback()
            log.error(f"Error creating job: {e}")
            raise
    
    @staticmethod
    def get_job_by_external_id(external_id: str, db: Session) -> Optional[Job]:
        """
        Get a job by its external ID.
        
        Args:
            external_id: External job ID
            db: Database session
            
        Returns:
            Job object or None
        """
        return db.query(Job).filter(Job.external_id == external_id).first()
    
    @staticmethod
    def job_exists(external_id: str, db: Session) -> bool:
        """
        Check if a job already exists in the database.
        
        Args:
            external_id: External job ID
            db: Database session
            
        Returns:
            True if job exists
        """
        return db.query(Job).filter(Job.external_id == external_id).count() > 0
    
    @staticmethod
    def get_unnotified_jobs(db: Session) -> List[Job]:
        """
        Get all jobs that haven't been notified yet.
        
        Args:
            db: Database session
            
        Returns:
            List of unnotified jobs
        """
        return db.query(Job).filter(Job.notified == False).all()
    
    @staticmethod
    def mark_job_notified(job_id: int, db: Session) -> bool:
        """
        Mark a job as notified.
        
        Args:
            job_id: Job ID
            db: Database session
            
        Returns:
            True if successful
        """
        try:
            job = db.query(Job).filter(Job.id == job_id).first()
            if job:
                job.notified = True
                db.commit()
                log.debug(f"Marked job {job_id} as notified")
                return True
            return False
        except Exception as e:
            db.rollback()
            log.error(f"Error marking job as notified: {e}")
            return False
    
    @staticmethod
    def bulk_mark_notified(job_ids: List[int], db: Session) -> int:
        """
        Mark multiple jobs as notified.
        
        Args:
            job_ids: List of job IDs
            db: Database session
            
        Returns:
            Number of jobs marked
        """
        try:
            updated = db.query(Job).filter(Job.id.in_(job_ids)).update(
                {Job.notified: True},
                synchronize_session=False
            )
            db.commit()
            log.info(f"Marked {updated} jobs as notified")
            return updated
        except Exception as e:
            db.rollback()
            log.error(f"Error bulk marking jobs as notified: {e}")
            return 0
    
    @staticmethod
    def get_recent_jobs(days: int, db: Session) -> List[Job]:
        """
        Get jobs from the last N days.
        
        Args:
            days: Number of days to look back
            db: Database session
            
        Returns:
            List of recent jobs
        """
        from datetime import timedelta
        cutoff_date = datetime.now() - timedelta(days=days)
        return db.query(Job).filter(Job.scraped_at >= cutoff_date).all()
    
    @staticmethod
    def get_jobs_by_company(company: str, db: Session) -> List[Job]:
        """
        Get all jobs from a specific company.
        
        Args:
            company: Company name
            db: Database session
            
        Returns:
            List of jobs
        """
        return db.query(Job).filter(Job.company == company).all()
    
    @staticmethod
    def search_jobs(
        keyword: Optional[str] = None,
        location: Optional[str] = None,
        company: Optional[str] = None,
        db: Session = None
    ) -> List[Job]:
        """
        Search for jobs with filters.
        
        Args:
            keyword: Keyword to search in title/description
            location: Location filter
            company: Company filter
            db: Database session
            
        Returns:
            List of matching jobs
        """
        query = db.query(Job)
        
        if keyword:
            search_pattern = f"%{keyword}%"
            query = query.filter(
                (Job.title.ilike(search_pattern)) |
                (Job.description.ilike(search_pattern))
            )
        
        if location:
            query = query.filter(Job.location.ilike(f"%{location}%"))
        
        if company:
            query = query.filter(Job.company.ilike(f"%{company}%"))
        
        return query.all()
    
    @staticmethod
    def process_scraped_jobs(scraped_jobs: List[Job]) -> Dict[str, Any]:
        """
        Process scraped jobs and save new ones to database.
        
        Args:
            scraped_jobs: List of Job objects from scraper
            
        Returns:
            Dictionary with processing statistics
        """
        stats = {
            "total_scraped": len(scraped_jobs),
            "new_jobs": 0,
            "existing_jobs": 0,
            "errors": 0,
            "new_job_list": []
        }
        
        with get_db() as db:
            for job in scraped_jobs:
                try:
                    # Check if job already exists
                    if JobService.job_exists(job.external_id, db):
                        stats["existing_jobs"] += 1
                        log.debug(f"Job already exists: {job.title}")
                    else:
                        # Create new job
                        job_dict = {
                            "external_id": job.external_id,
                            "title": job.title,
                            "company": job.company,
                            "location": job.location,
                            "description": job.description,
                            "url": job.url,
                            "source_website": job.source_website,
                            "posted_date": job.posted_date
                        }
                        
                        created_job = JobService.create_job(job_dict, db)
                        if created_job:
                            stats["new_jobs"] += 1
                            stats["new_job_list"].append(created_job)
                        else:
                            stats["existing_jobs"] += 1
                            
                except Exception as e:
                    log.error(f"Error processing job {job.title}: {e}")
                    stats["errors"] += 1
        
        log.info(f"Processing complete: {stats['new_jobs']} new, "
                f"{stats['existing_jobs']} existing, {stats['errors']} errors")
        
        return stats