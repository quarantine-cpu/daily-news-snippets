"""Background asynchronous scheduler for periodic news sync."""
import asyncio
import logging
from app.config import DEFAULT_REFRESH_INTERVAL_MINUTES
from app.services.news_fetcher import fetch_all_feeds
from app.database import cleanup_old_snippets

logger = logging.getLogger(__name__)

class NewsSyncScheduler:
    """Manages background recurring fetch tasks for daily news feeds."""
    def __init__(self, interval_minutes: int = DEFAULT_REFRESH_INTERVAL_MINUTES):
        self.interval_seconds = interval_minutes * 60
        self.is_running = False
        self.task: asyncio.Task = None

    async def _run_loop(self):
        logger.info(f"News Sync Scheduler started. Refreshing every {self.interval_seconds // 60} minutes.")
        # Perform initial fetch on boot
        try:
            await fetch_all_feeds()
        except Exception as e:
            logger.error(f"Error during initial news fetch: {e}")

        while self.is_running:
            try:
                await asyncio.sleep(self.interval_seconds)
                if not self.is_running:
                    break
                logger.info("Executing scheduled news feeds synchronization...")
                await fetch_all_feeds()
                cleanup_old_snippets(days_to_keep=14)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in scheduler execution loop: {e}")

    def start(self):
        if not self.is_running:
            self.is_running = True
            self.task = asyncio.create_task(self._run_loop())

    def stop(self):
        self.is_running = False
        if self.task and not self.task.done():
            self.task.cancel()
            logger.info("News Sync Scheduler stopped.")

scheduler = NewsSyncScheduler()
