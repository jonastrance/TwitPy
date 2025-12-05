"""Module for centralized rate limit and safety configuration"""

# Default rate limits per action type
# These are conservative defaults to avoid account suspension
DEFAULT_LIMITS = {
    'like': {
        'hourly': 50,
        'daily': 500,
        'delay_min': 3,
        'delay_max': 10,
    },
    'retweet': {
        'hourly': 25,
        'daily': 200,
        'delay_min': 5,
        'delay_max': 15,
    },
    'dm': {
        'hourly': 10,
        'daily': 50,
        'delay_min': 30,
        'delay_max': 60,
    },
    'follow': {
        'hourly': 20,
        'daily': 200,
        'delay_min': 5,
        'delay_max': 15,
    },
    'unfollow': {
        'hourly': 20,
        'daily': 200,
        'delay_min': 5,
        'delay_max': 15,
    },
}


class SafetyConfig:
    """Configuration class for rate limits and safety measures"""

    def __init__(self, custom_limits=None):
        """
        Initialize SafetyConfig with optional custom limits.
        
        Args:
            custom_limits: Dict to override default limits. Structure should match DEFAULT_LIMITS.
                          Partial overrides are supported (only specified values are changed).
        """
        # Deep copy defaults
        self.limits = {}
        for action, limits in DEFAULT_LIMITS.items():
            self.limits[action] = limits.copy()
        
        # Apply custom overrides
        if custom_limits:
            for action, limits in custom_limits.items():
                if action in self.limits:
                    self.limits[action].update(limits)
                else:
                    self.limits[action] = limits

    def get_limit(self, action_type, limit_type):
        """
        Get a specific limit value for an action type.
        
        Args:
            action_type: One of 'like', 'retweet', 'dm', 'follow', 'unfollow'
            limit_type: One of 'hourly', 'daily', 'delay_min', 'delay_max'
            
        Returns:
            The limit value, or None if not found
        """
        if action_type in self.limits and limit_type in self.limits[action_type]:
            return self.limits[action_type][limit_type]
        return None

    def get_delay_range(self, action_type):
        """
        Get the delay range for an action type.
        
        Args:
            action_type: One of 'like', 'retweet', 'dm', 'follow', 'unfollow'
            
        Returns:
            Tuple of (delay_min, delay_max) in seconds
        """
        if action_type in self.limits:
            return (
                self.limits[action_type].get('delay_min', 3),
                self.limits[action_type].get('delay_max', 10)
            )
        return (3, 10)  # Default fallback

    def get_hourly_limit(self, action_type):
        """Get hourly limit for an action type"""
        return self.get_limit(action_type, 'hourly')

    def get_daily_limit(self, action_type):
        """Get daily limit for an action type"""
        return self.get_limit(action_type, 'daily')

    def __repr__(self):
        return f"SafetyConfig(limits={self.limits})"
