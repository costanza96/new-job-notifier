#!/usr/bin/env python3
"""
Job Scraper - Main Application Entry Point

This application automatically scrapes job postings from configured websites,
filters them based on criteria, and sends notifications via Telegram.
"""

import sys
import argparse
from typing import List
import asyncio

from config.settings import validate_config
from config.database import init_db, get_db
from scrapers.scraper_factory import ScraperFactory
from services.job_service import JobService
from services.notification_service import NotificationService
from services.scheduler_service import SchedulerService
from utils.logger import log
from models.job import Job

def scrape_and_notify():
    """
    Main scraping function that runs all scrapers and sends notifications.
    """
    try:
        log.info("=" * 50)
        log.info("Starting job scraping process")
        
        # Get all enabled scrapers
        scrapers = ScraperFactory.get_all_scrapers()
        
        if not scrapers:
            log.warning("No scrapers enabled. Check configuration.")
            return
        
        all_new_jobs = []
        
        # Run each scraper
        for source_name, scraper in scrapers.items():
            try:
                log.info(f"Running scraper: {source_name}")
                
                # Scrape jobs
                scraped_jobs = scraper.run()
                
                # Process and save to database
                stats = JobService.process_scraped_jobs(scraped_jobs)
                
                # Collect new jobs for notification
                all_new_jobs.extend(stats.get("new_job_list", []))
                
                log.info(f"{source_name}: {stats['new_jobs']} new, "
                        f"{stats['existing_jobs']} existing, "
                        f"{stats['errors']} errors")
                
            except Exception as e:
                log.error(f"Error running scraper {source_name}: {e}")
                continue
        
        # Send notifications for new jobs
        if all_new_jobs:
            log.info(f"Sending notifications for {len(all_new_jobs)} new jobs")
            notification_service = NotificationService()
            success = notification_service.send_notification_sync(all_new_jobs)
            
            if success:
                # Mark jobs as notified
                with get_db() as db:
                    job_ids = [job.id for job in all_new_jobs]
                    JobService.bulk_mark_notified(job_ids, db)
                    log.info(f"Marked {len(job_ids)} jobs as notified")
            else:
                log.error("Failed to send notifications")
        else:
            log.info("No new jobs found")
        
        log.info("Job scraping process completed")
        log.info("=" * 50)
        
    except Exception as e:
        log.error(f"Fatal error in scrape_and_notify: {e}")
        raise

def run_scheduler():
    """
    Run the application with scheduled scraping.
    """
    log.info("Starting job scraper in scheduled mode")
    
    # Initialize scheduler
    scheduler = SchedulerService(blocking=True)
    
    # Schedule daily scrape
    scheduler.schedule_daily_scrape(scrape_and_notify)
    
    # Also run immediately on startup
    log.info("Running initial scrape...")
    scrape_and_notify()
    
    try:
        # Start scheduler (this will block)
        log.info("Starting scheduler. Press Ctrl+C to stop.")
        scheduler.start()
    except KeyboardInterrupt:
        log.info("Shutting down scheduler...")
        scheduler.stop()
        log.info("Scheduler stopped")

def run_once():
    """
    Run the scraper once and exit.
    """
    log.info("Running job scraper in one-time mode")
    scrape_and_notify()
    log.info("One-time scrape completed")

async def test_telegram():
    """
    Test Telegram bot connection.
    """
    log.info("Testing Telegram connection...")
    notification_service = NotificationService()
    success = await notification_service.test_connection()
    
    if success:
        log.info("✅ Telegram connection successful!")
    else:
        log.error("❌ Telegram connection failed. Check your configuration.")
    
    return success

def list_jobs():
    """
    List all jobs in the database.
    """
    with get_db() as db:
        jobs = db.query(Job).all()
        
        if not jobs:
            print("No jobs in database")
            return
        
        print(f"\nTotal jobs in database: {len(jobs)}\n")
        print("-" * 80)
        
        for job in jobs[-20:]:  # Show last 20 jobs
            print(f"ID: {job.id}")
            print(f"Title: {job.title}")
            print(f"Company: {job.company}")
            print(f"Location: {job.location}")
            print(f"URL: {job.url}")
            print(f"Scraped: {job.scraped_at}")
            print(f"Notified: {'Yes' if job.notified else 'No'}")
            print("-" * 80)

def clear_database():
    """
    Clear all jobs from the database.
    """
    response = input("Are you sure you want to clear all jobs? (yes/no): ")
    if response.lower() == "yes":
        with get_db() as db:
            count = db.query(Job).delete()
            db.commit()
            log.info(f"Deleted {count} jobs from database")
    else:
        log.info("Database clear cancelled")

def main():
    """
    Main entry point for the application.
    """
    parser = argparse.ArgumentParser(description="Job Scraper - Automated job posting scraper")
    parser.add_argument(
        "--mode",
        choices=["schedule", "once", "test"],
        default="schedule",
        help="Run mode: schedule (default), once, or test"
    )
    parser.add_argument(
        "--list-jobs",
        action="store_true",
        help="List all jobs in database"
    )
    parser.add_argument(
        "--clear-db",
        action="store_true",
        help="Clear all jobs from database"
    )
    parser.add_argument(
        "--init-db",
        action="store_true",
        help="Initialize database tables"
    )
    
    args = parser.parse_args()
    
    # Validate configuration
    if not validate_config():
        log.error("Configuration validation failed. Please check your .env file.")
        sys.exit(1)
    
    # Initialize database
    if args.init_db or args.mode != "test":
        log.info("Initializing database...")
        init_db()
        log.info("Database initialized")
        if args.init_db:
            return
    
    # Handle special commands
    if args.list_jobs:
        list_jobs()
        return
    
    if args.clear_db:
        clear_database()
        return
    
    # Run based on mode
    if args.mode == "schedule":
        run_scheduler()
    elif args.mode == "once":
        run_once()
    elif args.mode == "test":
        # Test Telegram connection
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        success = loop.run_until_complete(test_telegram())
        loop.close()
        sys.exit(0 if success else 1)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        log.info("Application interrupted by user")
        sys.exit(0)
    except Exception as e:
        log.error(f"Application error: {e}")
        sys.exit(1)