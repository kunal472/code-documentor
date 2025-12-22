"""
Sliding Window Rate Limiter
Implements per-model rate limiting for Gemini API calls.
"""
import asyncio
import time
from collections import deque
from typing import Dict, Deque
from enum import Enum

from app.core.exceptions import RateLimitExceeded


class GeminiModel(str, Enum):
    """Supported Gemini model types."""
    PRO = "gemini-2.5-pro"
    FLASH = "gemini-2.5-flash"


class RateLimiter:
    """
    Sliding window rate limiter with per-minute and per-day tracking.
    Thread-safe for async operations.
    """

    def __init__(self, rpm: int, rpd: int):
        """
        Args:
            rpm: Requests per minute limit
            rpd: Requests per day limit
        """
        self.rpm = rpm
        self.rpd = rpd

        # Sliding windows: store timestamps of requests
        self.minute_window: Deque[float] = deque()
        self.day_window: Deque[float] = deque()

        # Lock for thread-safety
        self.lock = asyncio.Lock()

    async def acquire(self) -> None:
        """
        Acquire permission to make a request.
        Waits asynchronously if rate limit is hit.
        """
        async with self.lock:
            current_time = time.time()

            # Clean up old entries
            self._cleanup_windows(current_time)

            # Check if we can proceed
            while not self._can_proceed(current_time):
                wait_time = self._calculate_wait_time(current_time)
                await asyncio.sleep(wait_time)
                current_time = time.time()
                self._cleanup_windows(current_time)

            # Record this request
            self.minute_window.append(current_time)
            self.day_window.append(current_time)

    def _cleanup_windows(self, current_time: float) -> None:
        """Remove expired timestamps from sliding windows."""
        minute_ago = current_time - 60
        day_ago = current_time - 86400

        # Remove timestamps older than 1 minute
        while self.minute_window and self.minute_window[0] < minute_ago:
            self.minute_window.popleft()

        # Remove timestamps older than 1 day
        while self.day_window and self.day_window[0] < day_ago:
            self.day_window.popleft()

    def _can_proceed(self, current_time: float) -> bool:
        """Check if request can proceed without waiting."""
        return (len(self.minute_window) < self.rpm and
                len(self.day_window) < self.rpd)

    def _calculate_wait_time(self, current_time: float) -> float:
        """Calculate minimum wait time before next request can proceed."""
        wait_times = []

        # If minute limit hit, wait until oldest request expires
        if len(self.minute_window) >= self.rpm:
            oldest_minute = self.minute_window[0]
            wait_times.append(oldest_minute + 60 - current_time)

        # If day limit hit, wait until oldest request expires
        if len(self.day_window) >= self.rpd:
            oldest_day = self.day_window[0]
            wait_times.append(oldest_day + 86400 - current_time)

        # Return minimum wait time (must wait at least this long)
        return max(min(wait_times), 0.1) if wait_times else 0.1


class GeminiRateLimitManager:
    """
    Global manager for Gemini API rate limiting.
    Maintains separate limiters for each model and global concurrency.
    """

    def __init__(
            self,
            max_concurrent: int,
            pro_rpm: int,
            pro_rpd: int,
            flash_rpm: int,
            flash_rpd: int
    ):
        """
        Args:
            max_concurrent: Maximum concurrent LLM calls across all models
            pro_rpm: Gemini Pro requests per minute
            pro_rpd: Gemini Pro requests per day
            flash_rpm: Gemini Flash requests per minute
            flash_rpd: Gemini Flash requests per day
        """
        self.limiters: Dict[GeminiModel, RateLimiter] = {
            GeminiModel.PRO: RateLimiter(pro_rpm, pro_rpd),
            GeminiModel.FLASH: RateLimiter(flash_rpm, flash_rpd),
        }

        # Global concurrency semaphore
        self.semaphore = asyncio.Semaphore(max_concurrent)

    async def acquire(self, model: GeminiModel) -> None:
        """
        Acquire permission for a request to the specified model.
        Enforces both model-specific rate limits and global concurrency.
        """
        # First acquire global concurrency slot
        await self.semaphore.acquire()

        try:
            # Then acquire model-specific rate limit
            limiter = self.limiters.get(model)
            if limiter:
                await limiter.acquire()
        except Exception:
            # If rate limit acquisition fails, release semaphore
            self.semaphore.release()
            raise

    def release(self) -> None:
        """Release global concurrency slot after request completes."""
        self.semaphore.release()


# Global singleton instance (initialized in main.py)
rate_limit_manager: GeminiRateLimitManager = None


def init_rate_limiter(
        max_concurrent: int,
        pro_rpm: int,
        pro_rpd: int,
        flash_rpm: int,
        flash_rpd: int
) -> None:
    """Initialize the global rate limiter instance."""
    global rate_limit_manager
    rate_limit_manager = GeminiRateLimitManager(
        max_concurrent, pro_rpm, pro_rpd, flash_rpm, flash_rpd
    )


def get_rate_limiter() -> GeminiRateLimitManager:
    """Get the global rate limiter instance."""
    if rate_limit_manager is None:
        raise RuntimeError("Rate limiter not initialized")
    return rate_limit_manager