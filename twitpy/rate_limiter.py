"""Module for rate limiting and action throttling"""
from random import uniform
from .time_util import sleep


class RateLimiter:
    """Manages rate limiting for all action types"""

    def __init__(self, session_store, safety_config, logger=None):
        """
        Initialize RateLimiter.
        
        Args:
            session_store: SessionStore instance for persistence
            safety_config: SafetyConfig instance for limits
            logger: Optional logger instance
        """
        self.session_store = session_store
        self.safety_config = safety_config
        self.logger = logger

    def check_and_wait(self, action_type):
        """
        Check if an action can be performed and wait if needed.
        
        This method checks rate limits and:
        - Returns True if the action is allowed
        - Returns False if daily limit is reached
        - Waits automatically if approaching hourly limit (soft throttle)
        
        Args:
            action_type: One of 'like', 'retweet', 'dm', 'follow', 'unfollow'
            
        Returns:
            True if action is allowed, False if blocked
        """
        can_perform, reason = self.session_store.can_perform(
            action_type, self.safety_config
        )
        
        if not can_perform:
            if self.logger:
                self.logger.warning(f"Rate limit reached for {action_type}: {reason}")
            return False
        
        # Check if we're approaching hourly limit (80% threshold)
        remaining = self.session_store.get_remaining(action_type, self.safety_config)
        hourly_limit = self.safety_config.get_hourly_limit(action_type)
        
        if hourly_limit:
            usage_ratio = remaining['hourly_used'] / hourly_limit
            
            # If over 80% of hourly limit, add extra delay
            if usage_ratio > 0.8:
                extra_delay = self._calculate_throttle_delay(action_type, usage_ratio)
                if self.logger:
                    self.logger.debug(
                        f"Approaching hourly limit for {action_type} "
                        f"({remaining['hourly_used']}/{hourly_limit}). "
                        f"Adding {extra_delay:.1f}s delay."
                    )
                sleep(extra_delay)
        
        return True

    def _calculate_throttle_delay(self, action_type, usage_ratio):
        """
        Calculate extra delay when approaching rate limits.
        
        The delay increases exponentially as we approach the limit.
        
        Args:
            action_type: Type of action
            usage_ratio: Current usage as ratio (0.0 to 1.0)
            
        Returns:
            Extra delay in seconds
        """
        delay_min, delay_max = self.safety_config.get_delay_range(action_type)
        
        # Base extra delay is the max delay
        base_extra = delay_max
        
        # Scale from 1x at 80% to 3x at 100%
        # usage_ratio is 0.8 to 1.0, scale to 1.0 to 3.0
        scale = 1.0 + ((usage_ratio - 0.8) / 0.2) * 2.0
        
        return base_extra * scale

    def get_delay(self, action_type):
        """
        Get a randomized delay for an action type.
        
        Args:
            action_type: One of 'like', 'retweet', 'dm', 'follow', 'unfollow'
            
        Returns:
            Delay in seconds (randomized within configured range)
        """
        delay_min, delay_max = self.safety_config.get_delay_range(action_type)
        return uniform(delay_min, delay_max)

    def wait(self, action_type):
        """
        Wait for the configured delay for an action type.
        
        Args:
            action_type: One of 'like', 'retweet', 'dm', 'follow', 'unfollow'
        """
        delay = self.get_delay(action_type)
        if self.logger:
            self.logger.debug(f"Waiting {delay:.1f}s before next {action_type}")
        sleep(delay)

    def record_action(self, action_type, count=1):
        """
        Record that an action was performed.
        
        Args:
            action_type: One of 'like', 'retweet', 'dm', 'follow', 'unfollow'
            count: Number of actions to record (default 1)
        """
        self.session_store.increment(action_type, count)
        
        if self.logger:
            remaining = self.session_store.get_remaining(action_type, self.safety_config)
            self.logger.debug(
                f"Recorded {count} {action_type}(s). "
                f"Remaining: {remaining['hourly_remaining']} hourly, "
                f"{remaining['daily_remaining']} daily"
            )

    def get_remaining(self, action_type):
        """
        Get remaining actions allowed for a type.
        
        Args:
            action_type: One of 'like', 'retweet', 'dm', 'follow', 'unfollow'
            
        Returns:
            Dict with remaining counts and usage info
        """
        return self.session_store.get_remaining(action_type, self.safety_config)

    def get_status(self):
        """
        Get complete status for all action types.
        
        Returns:
            Dict with status for all action types
        """
        return self.session_store.get_status_summary(self.safety_config)

    def can_perform_batch(self, action_type, count):
        """
        Check if a batch of actions can be performed.
        
        Args:
            action_type: One of 'like', 'retweet', 'dm', 'follow', 'unfollow'
            count: Number of actions in the batch
            
        Returns:
            Tuple of (can_perform: bool, available: int)
            - can_perform: True if at least one action is possible
            - available: Number of actions that can be performed
        """
        remaining = self.get_remaining(action_type)
        available = min(
            remaining['hourly_remaining'],
            remaining['daily_remaining'],
            count
        )
        return (available > 0, available)

    def execute_with_limit(self, action_type, action_func, items, 
                           on_success=None, on_skip=None, on_error=None):
        """
        Execute an action on multiple items with rate limiting.
        
        This is a convenience method that handles the full rate-limiting flow.
        
        Args:
            action_type: One of 'like', 'retweet', 'dm', 'follow', 'unfollow'
            action_func: Function to call for each item. Should return True on success.
            items: Iterable of items to process
            on_success: Optional callback(item, index) called after successful action
            on_skip: Optional callback(item, reason) called when action is skipped
            on_error: Optional callback(item, exception) called on error
            
        Returns:
            Dict with 'completed', 'skipped', and 'errors' counts
        """
        results = {'completed': 0, 'skipped': 0, 'errors': 0}
        
        for index, item in enumerate(items):
            # Check rate limits
            if not self.check_and_wait(action_type):
                if on_skip:
                    on_skip(item, "Rate limit reached")
                results['skipped'] += 1
                continue
            
            try:
                success = action_func(item)
                if success:
                    self.record_action(action_type)
                    results['completed'] += 1
                    if on_success:
                        on_success(item, index)
                else:
                    results['skipped'] += 1
                    if on_skip:
                        on_skip(item, "Action returned False")
                        
            except Exception as e:
                results['errors'] += 1
                if on_error:
                    on_error(item, e)
                if self.logger:
                    self.logger.error(f"Error performing {action_type}: {e}")
            
            # Wait before next action
            self.wait(action_type)
        
        return results

    def __repr__(self):
        return f"RateLimiter(session_store={self.session_store})"
