# Job Scraper Project

## Project Overview
Create an automated job scraping system that monitors company websites for new positions, stores them in a database, and sends notifications via Telegram when new matching jobs are found.

## Key Requirements

### Core Functionality
1. **Daily Scheduling**: Run automatically every day at 8:00 AM
2. **Web Scraping**: Extract job postings from company career pages
3. **Job Filtering**: Filter for specific roles (data scientist, AI engineer, etc.) in specific locations (Netherlands, Switzerland)
4. **Duplicate Detection**: Check against existing database to identify new positions
5. **Database Storage**: Store job details (identifier, title, company, location, description, link)
6. **Telegram Notifications**: Send alerts for new matching positions
7. **Scalability**: Support multiple websites concurrently

### Target Criteria
- **Job Types**: Data Scientist, AI Engineer, Machine Learning Engineer, Data Engineer, AI Researcher, ML Engineer
- **Locations**: Netherlands (Nederland), Switzerland (Schweiz, Suisse, Svizzera)
- **Initial Target**: Philips careers page

## Technical Stack

### Core Technologies
- **Language**: Python 3.9+
- **Web Scraping**: 
  - `requests` + `BeautifulSoup4` for basic scraping
  - `selenium` for JavaScript-heavy sites
  - `scrapy` for advanced concurrent scraping (future scaling)
- **Database**: SQLite (development) → PostgreSQL (production)
- **ORM**: SQLAlchemy
- **Scheduling**: APScheduler or Celery + Redis
- **Notifications**: python-telegram-bot
- **Configuration**: python-dotenv
- **Logging**: Python logging module
- **Testing**: pytest
- **Containerization**: Docker + docker-compose

### Project Structure
```
job-scraper/
├── src/
│   ├── __init__.py
│   ├── config/
│   │   ├── __init__.py
│   │   ├── settings.py
│   │   └── database.py
│   ├── scrapers/
│   │   ├── __init__.py
│   │   ├── base_scraper.py
│   │   ├── philips_scraper.py
│   │   └── scraper_factory.py
│   ├── models/
│   │   ├── __init__.py
│   │   └── job.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── job_service.py
│   │   ├── notification_service.py
│   │   └── scheduler_service.py
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── logger.py
│   │   └── helpers.py
│   └── main.py
├── tests/
│   ├── __init__.py
│   ├── test_scrapers.py
│   ├── test_services.py
│   └── fixtures/
├── migrations/
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
└── claude.md
```

## Implementation Plan

### Phase 1: Core Infrastructure
1. **Project Setup**
   - Initialize Python project with virtual environment
   - Set up project structure and dependencies
   - Configure logging and environment variables
   - Create Docker setup for consistent development

2. **Database Layer**
   - Design Job model with SQLAlchemy
   - Create database migrations
   - Implement job service for CRUD operations
   - Add duplicate detection logic

3. **Base Scraper Architecture**
   - Create abstract base scraper class
   - Implement error handling and retry logic
   - Add rate limiting and respectful scraping practices
   - Create scraper factory pattern for extensibility

### Phase 2: Philips Implementation
1. **Philips Scraper**
   - Analyze Philips career page structure
   - Implement specific scraping logic
   - Handle pagination and dynamic loading
   - Parse job details and extract required fields

2. **Job Filtering**
   - Implement keyword matching for job titles
   - Add location filtering logic
   - Create configurable filter criteria
   - Add fuzzy matching for better coverage

3. **Testing & Validation**
   - Create comprehensive test suite
   - Test scraping accuracy and reliability
   - Validate duplicate detection
   - Performance testing

### Phase 3: Notifications & Scheduling
1. **Telegram Integration**
   - Set up Telegram bot
   - Implement notification service
   - Create formatted job alerts
   - Add error notifications for monitoring

2. **Scheduling System**
   - Implement daily 8 AM scheduling
   - Add job queue for concurrent processing
   - Create monitoring and health checks
   - Add manual trigger capability

3. **Configuration & Deployment**
   - Finalize environment configuration
   - Create deployment documentation
   - Set up monitoring and alerting
   - Production database migration

### Phase 4: Scalability & Enhancement
1. **Multi-Website Support**
   - Refactor for concurrent scraping
   - Implement website-specific configurations
   - Add dynamic scraper registration
   - Optimize database performance

2. **Advanced Features**
   - Add job matching score calculation
   - Implement job alert preferences
   - Create web dashboard for management
   - Add analytics and reporting

## Configuration Requirements

### Environment Variables (.env)
```
# Database
DATABASE_URL=sqlite:///jobs.db
# DATABASE_URL=postgresql://user:pass@localhost/jobscraper

# Telegram
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHAT_ID=your_chat_id_here

# Scraping
USER_AGENT=JobScraper/1.0
REQUEST_DELAY=1  # seconds between requests
MAX_RETRIES=3

# Scheduling
SCRAPE_TIME=08:00
TIMEZONE=Europe/Amsterdam

# Logging
LOG_LEVEL=INFO
LOG_FILE=logs/scraper.log
```

### Job Filtering Configuration
```python
JOB_KEYWORDS = [
    "data scientist", "ai engineer", "machine learning engineer",
    "ml engineer", "data engineer", "ai researcher", 
    "artificial intelligence", "deep learning engineer"
]

LOCATION_KEYWORDS = [
    "netherlands", "nederland", "holland", "amsterdam", 
    "rotterdam", "utrecht", "eindhoven", "the hague",
    "switzerland", "schweiz", "suisse", "svizzera",
    "zurich", "geneva", "basel", "bern"
]
```

## Key Implementation Details

### Database Schema
```sql
CREATE TABLE jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    external_id VARCHAR(255) UNIQUE NOT NULL,
    title VARCHAR(500) NOT NULL,
    company VARCHAR(255) NOT NULL,
    location VARCHAR(255) NOT NULL,
    description TEXT,
    url VARCHAR(1000) NOT NULL,
    source_website VARCHAR(255) NOT NULL,
    posted_date DATETIME,
    scraped_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    notified BOOLEAN DEFAULT FALSE,
    INDEX idx_external_id (external_id),
    INDEX idx_company_location (company, location)
);
```

### Scraper Interface
```python
class BaseScraper(ABC):
    @abstractmethod
    def scrape_jobs(self) -> List[Job]:
        """Scrape jobs from the website"""
        pass
    
    @abstractmethod
    def parse_job_details(self, job_element) -> Job:
        """Parse individual job details"""
        pass
    
    def filter_jobs(self, jobs: List[Job]) -> List[Job]:
        """Filter jobs based on criteria"""
        pass
```

### Notification Template
```
🔔 **New Job Alert**

**{job_title}** at **{company}**
📍 {location}
🔗 [View Job]({job_url})

{brief_description}

---
Found {count} new jobs matching your criteria.
```

## Success Criteria
1. System runs reliably every day at 8 AM
2. Successfully scrapes and filters Philips job postings
3. Accurately detects new vs existing jobs
4. Sends timely Telegram notifications
5. Maintains clean, scalable codebase
6. Handles errors gracefully with appropriate logging
7. Ready for expansion to additional websites

## Next Steps
1. Set up development environment
2. Implement core database and job models
3. Create Philips-specific scraper
4. Integrate Telegram notifications
5. Add scheduling functionality
6. Test end-to-end workflow
7. Deploy and monitor

## Notes
- Follow robots.txt guidelines for each website
- Implement respectful scraping with delays
- Handle dynamic content loading appropriately
- Consider GDPR compliance for data storage
- Plan for website structure changes
- Monitor for IP blocking and implement rotation if needed