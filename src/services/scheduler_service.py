import pytz
from datetime import datetime
from typing import Optional, Callable
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_ERROR

from ..config.settings import SCRAPE_TIME, TIMEZONE
from ..utils.logger import log

class SchedulerService:
    """Service for scheduling job scraping tasks."""
    
    def __init__(self, blocking: bool = False):
        """
        Initialize the scheduler service.
        
        Args:
            blocking: If True, use BlockingScheduler; otherwise use BackgroundScheduler
        """
        self.timezone = pytz.timezone(TIMEZONE)
        
        if blocking:
            self.scheduler = BlockingScheduler(timezone=self.timezone)
        else:
            self.scheduler = BackgroundScheduler(timezone=self.timezone)
        
        # Add event listeners
        self.scheduler.add_listener(
            self._job_executed_listener,
            EVENT_JOB_EXECUTED
        )
        self.scheduler.add_listener(
            self._job_error_listener,
            EVENT_JOB_ERROR
        )
        
        # Parse scrape time
        self.scrape_hour, self.scrape_minute = self._parse_time(SCRAPE_TIME)
        
        log.info(f"Scheduler initialized for {SCRAPE_TIME} {TIMEZONE}")
    
    def _parse_time(self, time_str: str) -> tuple:
        """
        Parse time string in HH:MM format.
        
        Args:
            time_str: Time string (e.g., "08:00")
            
        Returns:
            Tuple of (hour, minute)
        """
        try:
            parts = time_str.split(":")
            hour = int(parts[0])
            minute = int(parts[1]) if len(parts) > 1 else 0
            return hour, minute
        except Exception:
            log.warning(f"Invalid time format '{time_str}', using default 08:00")
            return 8, 0
    
    def schedule_daily_scrape(self, job_function: Callable, job_id: str = "daily_scrape"):
        """
        Schedule a daily scraping job.
        
        Args:
            job_function: Function to execute
            job_id: Unique identifier for the job
        """
        trigger = CronTrigger(
            hour=self.scrape_hour,
            minute=self.scrape_minute,
            timezone=self.timezone
        )
        
        self.scheduler.add_job(
            job_function,
            trigger=trigger,
            id=job_id,
            name="Daily Job Scrape",
            replace_existing=True,
            max_instances=1,
            coalesce=True
        )
        
        log.info(f"Scheduled daily scrape at {self.scrape_hour:02d}:{self.scrape_minute:02d} {TIMEZONE}")
        
        # Log next run time
        job = self.scheduler.get_job(job_id)
        if job:
            next_run = job.next_run_time
            log.info(f"Next scheduled run: {next_run}")
    
    def schedule_interval_job(
        self,
        job_function: Callable,
        interval_minutes: int,
        job_id: str = "interval_job"
    ):
        """
        Schedule a job to run at regular intervals.
        
        Args:
            job_function: Function to execute
            interval_minutes: Interval in minutes
            job_id: Unique identifier for the job
        """
        self.scheduler.add_job(
            job_function,
            'interval',
            minutes=interval_minutes,
            id=job_id,
            name=f"Interval Job ({interval_minutes} min)",
            replace_existing=True,
            max_instances=1,
            coalesce=True
        )
        
        log.info(f"Scheduled interval job every {interval_minutes} minutes")
    
    def schedule_one_time_job(
        self,
        job_function: Callable,
        run_date: datetime,
        job_id: str = "one_time_job"
    ):
        """
        Schedule a one-time job.
        
        Args:
            job_function: Function to execute
            run_date: When to run the job
            job_id: Unique identifier for the job
        """
        self.scheduler.add_job(
            job_function,
            'date',
            run_date=run_date,
            id=job_id,
            name="One-time Job",
            replace_existing=True
        )
        
        log.info(f"Scheduled one-time job for {run_date}")
    
    def run_job_now(self, job_id: str) -> bool:
        """
        Trigger a scheduled job immediately.
        
        Args:
            job_id: Job identifier
            
        Returns:
            True if job was triggered
        """
        try:
            job = self.scheduler.get_job(job_id)
            if job:
                job.modify(next_run_time=datetime.now(self.timezone))
                log.info(f"Triggered immediate run of job: {job_id}")
                return True
            else:
                log.warning(f"Job not found: {job_id}")
                return False
        except Exception as e:
            log.error(f"Error triggering job {job_id}: {e}")
            return False
    
    def start(self):
        """Start the scheduler."""
        if not self.scheduler.running:
            self.scheduler.start()
            log.info("Scheduler started")
        else:
            log.warning("Scheduler is already running")
    
    def stop(self):
        """Stop the scheduler."""
        if self.scheduler.running:
            self.scheduler.shutdown()
            log.info("Scheduler stopped")
        else:
            log.warning("Scheduler is not running")
    
    def pause(self):
        """Pause all jobs."""
        self.scheduler.pause()
        log.info("Scheduler paused")
    
    def resume(self):
        """Resume all jobs."""
        self.scheduler.resume()
        log.info("Scheduler resumed")
    
    def get_jobs(self) -> list:
        """
        Get list of scheduled jobs.
        
        Returns:
            List of job details
        """
        jobs = []
        for job in self.scheduler.get_jobs():
            jobs.append({
                "id": job.id,
                "name": job.name,
                "next_run": job.next_run_time,
                "trigger": str(job.trigger)
            })
        return jobs
    
    def remove_job(self, job_id: str) -> bool:
        """
        Remove a scheduled job.
        
        Args:
            job_id: Job identifier
            
        Returns:
            True if job was removed
        """
        try:
            self.scheduler.remove_job(job_id)
            log.info(f"Removed job: {job_id}")
            return True
        except Exception as e:
            log.error(f"Error removing job {job_id}: {e}")
            return False
    
    def _job_executed_listener(self, event):
        """Handle successful job execution."""
        log.debug(f"Job executed successfully: {event.job_id}")
    
    def _job_error_listener(self, event):
        """Handle job execution errors."""
        log.error(f"Job {event.job_id} crashed: {event.exception}")
    
    @staticmethod
    def get_next_run_time() -> Optional[datetime]:
        """
        Calculate the next scheduled run time.
        
        Returns:
            Next run datetime
        """
        try:
            tz = pytz.timezone(TIMEZONE)
            now = datetime.now(tz)
            
            # Parse scheduled time
            hour, minute = SCRAPE_TIME.split(":")
            hour = int(hour)
            minute = int(minute)
            
            # Create next run time
            next_run = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
            
            # If time has passed today, schedule for tomorrow
            if next_run <= now:
                from datetime import timedelta
                next_run += timedelta(days=1)
            
            return next_run
        except Exception as e:
            log.error(f"Error calculating next run time: {e}")
            return None