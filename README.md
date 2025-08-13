# Job Scraper - Automated Job Notification System

An automated job scraping system that monitors company websites for new positions, stores them in a database, and sends notifications via Telegram when new matching jobs are found.

## Features

- 🔍 **Automated Web Scraping**: Scrapes job postings from company career pages
- 🎯 **Smart Filtering**: Filters for specific roles and locations
- 📊 **Database Storage**: Stores job details with duplicate detection
- 📱 **Telegram Notifications**: Sends alerts for new matching positions
- ⏰ **Scheduled Execution**: Runs automatically at configured times
- 🐳 **Docker Support**: Easy deployment with Docker Compose
- 🔧 **Extensible Design**: Easy to add new job sources

## Target Jobs & Locations

**Job Types:**
- Data Scientist
- AI Engineer
- Machine Learning Engineer
- ML Engineer
- Data Engineer
- AI Researcher

**Locations:**
- Netherlands (Amsterdam, Rotterdam, Utrecht, Eindhoven, The Hague)
- Switzerland (Zurich, Geneva, Basel, Bern)

## Quick Start

### Prerequisites

- Python 3.9+
- Telegram Bot Token (get from [@BotFather](https://t.me/botfather))
- Docker & Docker Compose (optional)

### Installation

1. **Clone the repository:**
```bash
git clone <repository-url>
cd new-job-notifier
```

2. **Create virtual environment:**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies:**
```bash
pip install -r requirements.txt
```

4. **Configure environment:**
```bash
cp .env.example .env
# Edit .env with your configuration
```

5. **Set up Telegram Bot:**
   - Create a bot via [@BotFather](https://t.me/botfather)
   - Get your bot token
   - Get your chat ID (send a message to your bot, then visit: `https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates`)
   - Add token and chat ID to `.env`

### Usage

#### Run Once
```bash
python src/main.py --mode once
```

#### Run with Scheduler (8 AM daily)
```bash
python src/main.py --mode schedule
```

#### Test Telegram Connection
```bash
python src/main.py --mode test
```

#### Database Management
```bash
# Initialize database
python src/main.py --init-db

# List jobs in database
python src/main.py --list-jobs

# Clear database
python src/main.py --clear-db
```

### Docker Deployment

1. **Build and run with Docker Compose:**
```bash
docker-compose up -d
```

2. **Run once for testing:**
```bash
docker-compose --profile test up scraper-test
```

3. **View logs:**
```bash
docker-compose logs -f scraper
```

4. **Stop services:**
```bash
docker-compose down
```

## Configuration

Edit `.env` file to configure:

```env
# Database (SQLite for dev, PostgreSQL for production)
DATABASE_URL=sqlite:///jobs.db

# Telegram Bot
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHAT_ID=your_chat_id_here

# Scraping Settings
REQUEST_DELAY=1  # Seconds between requests
MAX_RETRIES=3

# Schedule (24-hour format)
SCRAPE_TIME=08:00
TIMEZONE=Europe/Amsterdam

# Job Filtering
JOB_KEYWORDS=data scientist,ai engineer,machine learning
LOCATION_KEYWORDS=netherlands,switzerland
```

## Project Structure

```
new-job-notifier/
├── src/
│   ├── config/         # Configuration and database setup
│   ├── scrapers/       # Web scraping modules
│   ├── models/         # Database models
│   ├── services/       # Business logic services
│   ├── utils/          # Helper utilities
│   └── main.py         # Application entry point
├── tests/              # Test suite
├── migrations/         # Database migrations
├── logs/               # Application logs
├── docker-compose.yml  # Docker orchestration
├── Dockerfile          # Container definition
├── requirements.txt    # Python dependencies
├── .env.example        # Environment template
└── README.md           # Documentation
```

## Adding New Job Sources

To add a new job source:

1. Create a new scraper in `src/scrapers/`:
```python
from .base_scraper import BaseScraper

class YourScraper(BaseScraper):
    def __init__(self):
        super().__init__("YourSource")
    
    def scrape_jobs(self):
        # Implementation
        pass
    
    def parse_job_details(self, job_element):
        # Implementation
        pass
```

2. Register in `src/scrapers/scraper_factory.py`:
```python
SCRAPER_REGISTRY = {
    "your_source": YourScraper,
}
```

3. Add configuration in `.env`:
```env
YOUR_SOURCE_URL=https://careers.example.com
```

## Monitoring

- Logs are stored in `logs/scraper.log`
- Database can be inspected with SQLite browser
- Telegram bot will notify on errors

## Troubleshooting

### Telegram Bot Not Sending Messages
- Verify bot token and chat ID in `.env`
- Ensure bot has sent you at least one message
- Run test mode: `python src/main.py --mode test`

### No Jobs Found
- Check job keywords and location filters
- Verify website structure hasn't changed
- Review logs for scraping errors

### Database Issues
- Ensure write permissions for SQLite file
- For PostgreSQL, check connection string
- Run `python src/main.py --init-db` to reinitialize

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

MIT License - See LICENSE file for details

## Support

For issues and questions, please create an issue in the GitHub repository.