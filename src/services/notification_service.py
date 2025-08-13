import asyncio
from typing import List, Optional
from telegram import Bot
from telegram.error import TelegramError
from telegram.constants import ParseMode

from ..models.job import Job
from ..config.settings import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
from ..utils.logger import log
from ..utils.helpers import truncate_text

class NotificationService:
    """Service for sending Telegram notifications about new jobs."""
    
    def __init__(self):
        """Initialize the notification service."""
        self.bot_token = TELEGRAM_BOT_TOKEN
        self.chat_id = TELEGRAM_CHAT_ID
        self.bot = None
        
        if self.bot_token and self.bot_token != "your_bot_token_here":
            self.bot = Bot(token=self.bot_token)
        else:
            log.warning("Telegram bot token not configured")
    
    async def send_job_notification(self, job: Job) -> bool:
        """
        Send a notification for a single job.
        
        Args:
            job: Job object to notify about
            
        Returns:
            True if notification sent successfully
        """
        if not self.bot:
            log.warning("Telegram bot not configured, skipping notification")
            return False
        
        try:
            message = self._format_job_message(job)
            await self.bot.send_message(
                chat_id=self.chat_id,
                text=message,
                parse_mode=ParseMode.MARKDOWN,
                disable_web_page_preview=False
            )
            log.info(f"Sent notification for job: {job.title}")
            return True
            
        except TelegramError as e:
            log.error(f"Telegram error sending notification: {e}")
            return False
        except Exception as e:
            log.error(f"Error sending notification: {e}")
            return False
    
    async def send_batch_notification(self, jobs: List[Job]) -> bool:
        """
        Send a notification for multiple jobs.
        
        Args:
            jobs: List of Job objects
            
        Returns:
            True if notification sent successfully
        """
        if not self.bot:
            log.warning("Telegram bot not configured, skipping notification")
            return False
        
        if not jobs:
            log.debug("No jobs to notify about")
            return True
        
        try:
            message = self._format_batch_message(jobs)
            
            # Split message if too long (Telegram limit is 4096 characters)
            if len(message) > 4000:
                # Send summary first
                summary = self._format_summary_message(jobs)
                await self.bot.send_message(
                    chat_id=self.chat_id,
                    text=summary,
                    parse_mode=ParseMode.MARKDOWN
                )
                
                # Send individual job notifications
                for job in jobs[:10]:  # Limit to first 10 jobs
                    await self.send_job_notification(job)
                    await asyncio.sleep(0.5)  # Rate limiting
            else:
                await self.bot.send_message(
                    chat_id=self.chat_id,
                    text=message,
                    parse_mode=ParseMode.MARKDOWN,
                    disable_web_page_preview=True
                )
            
            log.info(f"Sent batch notification for {len(jobs)} jobs")
            return True
            
        except TelegramError as e:
            log.error(f"Telegram error sending batch notification: {e}")
            return False
        except Exception as e:
            log.error(f"Error sending batch notification: {e}")
            return False
    
    def _format_job_message(self, job: Job) -> str:
        """
        Format a single job for Telegram message.
        
        Args:
            job: Job object
            
        Returns:
            Formatted message string
        """
        # Escape special characters for Markdown
        title = self._escape_markdown(job.title)
        company = self._escape_markdown(job.company)
        location = self._escape_markdown(job.location)
        
        # Truncate description
        description = ""
        if job.description:
            desc_text = truncate_text(job.description, 200)
            description = f"\n\n{self._escape_markdown(desc_text)}"
        
        message = f"""🔔 *New Job Alert*

*{title}*
📢 {company}
📍 {location}{description}

🔗 [View Job]({job.url})

———————————————————"""
        
        return message
    
    def _format_batch_message(self, jobs: List[Job]) -> str:
        """
        Format multiple jobs for a single Telegram message.
        
        Args:
            jobs: List of Job objects
            
        Returns:
            Formatted message string
        """
        header = f"🎯 *Found {len(jobs)} New Job{'s' if len(jobs) > 1 else ''}*\n\n"
        
        job_lines = []
        for i, job in enumerate(jobs, 1):
            title = self._escape_markdown(job.title)
            company = self._escape_markdown(job.company)
            location = self._escape_markdown(job.location)
            
            job_line = f"{i}\\. *{title}*\n   📢 {company} \\| 📍 {location}\n   🔗 [View]({job.url})\n"
            job_lines.append(job_line)
        
        footer = "\n———————————————————\n_Check your email or the website for more details_"
        
        return header + "\n".join(job_lines) + footer
    
    def _format_summary_message(self, jobs: List[Job]) -> str:
        """
        Format a summary message for many jobs.
        
        Args:
            jobs: List of Job objects
            
        Returns:
            Formatted summary message
        """
        # Group jobs by company
        by_company = {}
        for job in jobs:
            if job.company not in by_company:
                by_company[job.company] = []
            by_company[job.company].append(job)
        
        lines = [f"🎯 *Found {len(jobs)} New Jobs*\n"]
        
        for company, company_jobs in by_company.items():
            company_escaped = self._escape_markdown(company)
            lines.append(f"\n*{company_escaped}*: {len(company_jobs)} position{'s' if len(company_jobs) > 1 else ''}")
            
            # List first few job titles
            for job in company_jobs[:3]:
                title = self._escape_markdown(job.title)
                lines.append(f"  • {title}")
            
            if len(company_jobs) > 3:
                lines.append(f"  _\\.\\.\\.and {len(company_jobs) - 3} more_")
        
        lines.append("\n_Individual job details will follow\\.\\.\\._")
        
        return "\n".join(lines)
    
    def _escape_markdown(self, text: str) -> str:
        """
        Escape special characters for Telegram Markdown V2.
        
        Args:
            text: Text to escape
            
        Returns:
            Escaped text
        """
        if not text:
            return ""
        
        # Characters that need escaping in MarkdownV2
        escape_chars = ['_', '*', '[', ']', '(', ')', '~', '`', '>', '#', '+', '-', '=', '|', '{', '}', '.', '!']
        
        for char in escape_chars:
            text = text.replace(char, f'\\{char}')
        
        return text
    
    async def test_connection(self) -> bool:
        """
        Test the Telegram bot connection.
        
        Returns:
            True if connection successful
        """
        if not self.bot:
            log.error("Telegram bot not configured")
            return False
        
        try:
            me = await self.bot.get_me()
            log.info(f"Telegram bot connected: @{me.username}")
            
            # Send test message
            await self.bot.send_message(
                chat_id=self.chat_id,
                text="✅ Job scraper bot is connected and ready!"
            )
            return True
            
        except Exception as e:
            log.error(f"Failed to connect to Telegram: {e}")
            return False
    
    def send_notification_sync(self, jobs: List[Job]) -> bool:
        """
        Synchronous wrapper for sending notifications.
        
        Args:
            jobs: List of Job objects
            
        Returns:
            True if notifications sent successfully
        """
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            result = loop.run_until_complete(self.send_batch_notification(jobs))
            loop.close()
            return result
        except Exception as e:
            log.error(f"Error in sync notification wrapper: {e}")
            return False