"""Module for persisting action counts across sessions"""
import json
import os
from datetime import datetime, timedelta


class SessionStore:
    """Persists action counts to track rate limits across sessions"""

    def __init__(self, username, storage_path='./logs/sessions/'):
        """
        Initialize SessionStore for a specific user.
        
        Args:
            username: Twitter username for the session
            storage_path: Directory to store session files
        """
        self.username = username
        self.storage_path = storage_path
        self.filename = os.path.join(storage_path, f"{username}_session.json")
        self.data = self._load_or_create()

    def _ensure_storage_path(self):
        """Create storage directory if it doesn't exist"""
        if not os.path.isdir(self.storage_path):
            os.makedirs(self.storage_path, exist_ok=True)

    def _load_or_create(self):
        """Load existing session data or create new"""
        self._ensure_storage_path()
        
        if os.path.exists(self.filename):
            try:
                with open(self.filename, 'r') as f:
                    data = json.load(f)
                    # Reset counters if needed based on timestamps
                    return self._reset_if_needed(data)
            except (json.JSONDecodeError, IOError):
                pass
        
        return self._create_new_session()

    def _create_new_session(self):
        """Create a new session data structure"""
        now = datetime.now().isoformat()
        return {
            'username': self.username,
            'created_at': now,
            'last_updated': now,
            'hourly_reset': now,
            'daily_reset': now,
            'actions': {
                'like': {'hourly': 0, 'daily': 0, 'total': 0},
                'retweet': {'hourly': 0, 'daily': 0, 'total': 0},
                'dm': {'hourly': 0, 'daily': 0, 'total': 0},
                'follow': {'hourly': 0, 'daily': 0, 'total': 0},
                'unfollow': {'hourly': 0, 'daily': 0, 'total': 0},
            }
        }

    def _reset_if_needed(self, data):
        """Reset hourly/daily counters based on timestamps"""
        now = datetime.now()
        
        # Parse timestamps
        try:
            hourly_reset = datetime.fromisoformat(data.get('hourly_reset', now.isoformat()))
            daily_reset = datetime.fromisoformat(data.get('daily_reset', now.isoformat()))
        except (ValueError, TypeError):
            # Invalid timestamps, reset everything
            return self._create_new_session()
        
        # Check if we need to reset hourly counters (1 hour elapsed)
        if now - hourly_reset >= timedelta(hours=1):
            for action in data.get('actions', {}).values():
                action['hourly'] = 0
            data['hourly_reset'] = now.isoformat()
        
        # Check if we need to reset daily counters (24 hours elapsed)
        if now - daily_reset >= timedelta(hours=24):
            for action in data.get('actions', {}).values():
                action['daily'] = 0
                action['hourly'] = 0  # Also reset hourly on new day
            data['daily_reset'] = now.isoformat()
            data['hourly_reset'] = now.isoformat()
        
        return data

    def _save(self):
        """Save session data to file"""
        self._ensure_storage_path()
        self.data['last_updated'] = datetime.now().isoformat()
        with open(self.filename, 'w') as f:
            json.dump(self.data, f, indent=2)

    def increment(self, action_type, count=1):
        """
        Increment counter for an action type.
        
        Args:
            action_type: One of 'like', 'retweet', 'dm', 'follow', 'unfollow'
            count: Number to increment by (default 1)
        """
        # Ensure we reset if needed before incrementing
        self.data = self._reset_if_needed(self.data)
        
        if action_type not in self.data['actions']:
            self.data['actions'][action_type] = {'hourly': 0, 'daily': 0, 'total': 0}
        
        self.data['actions'][action_type]['hourly'] += count
        self.data['actions'][action_type]['daily'] += count
        self.data['actions'][action_type]['total'] += count
        
        self._save()

    def get_count(self, action_type, period='daily'):
        """
        Get count for an action type and period.
        
        Args:
            action_type: One of 'like', 'retweet', 'dm', 'follow', 'unfollow'
            period: One of 'hourly', 'daily', 'total'
            
        Returns:
            Count for the specified action and period
        """
        # Ensure we reset if needed before checking
        self.data = self._reset_if_needed(self.data)
        
        if action_type in self.data['actions']:
            return self.data['actions'][action_type].get(period, 0)
        return 0

    def get_all_counts(self, action_type):
        """
        Get all counts for an action type.
        
        Args:
            action_type: One of 'like', 'retweet', 'dm', 'follow', 'unfollow'
            
        Returns:
            Dict with 'hourly', 'daily', and 'total' counts
        """
        self.data = self._reset_if_needed(self.data)
        
        if action_type in self.data['actions']:
            return self.data['actions'][action_type].copy()
        return {'hourly': 0, 'daily': 0, 'total': 0}

    def can_perform(self, action_type, safety_config):
        """
        Check if an action can be performed within rate limits.
        
        Args:
            action_type: One of 'like', 'retweet', 'dm', 'follow', 'unfollow'
            safety_config: SafetyConfig instance with limit settings
            
        Returns:
            Tuple of (can_perform: bool, reason: str or None)
        """
        self.data = self._reset_if_needed(self.data)
        
        hourly_count = self.get_count(action_type, 'hourly')
        daily_count = self.get_count(action_type, 'daily')
        
        hourly_limit = safety_config.get_hourly_limit(action_type)
        daily_limit = safety_config.get_daily_limit(action_type)
        
        if daily_limit and daily_count >= daily_limit:
            return (False, f"Daily limit reached ({daily_count}/{daily_limit})")
        
        if hourly_limit and hourly_count >= hourly_limit:
            return (False, f"Hourly limit reached ({hourly_count}/{hourly_limit})")
        
        return (True, None)

    def get_remaining(self, action_type, safety_config):
        """
        Get remaining actions allowed for a type.
        
        Args:
            action_type: One of 'like', 'retweet', 'dm', 'follow', 'unfollow'
            safety_config: SafetyConfig instance with limit settings
            
        Returns:
            Dict with 'hourly_remaining' and 'daily_remaining'
        """
        self.data = self._reset_if_needed(self.data)
        
        hourly_count = self.get_count(action_type, 'hourly')
        daily_count = self.get_count(action_type, 'daily')
        
        hourly_limit = safety_config.get_hourly_limit(action_type) or float('inf')
        daily_limit = safety_config.get_daily_limit(action_type) or float('inf')
        
        return {
            'hourly_remaining': max(0, hourly_limit - hourly_count),
            'daily_remaining': max(0, daily_limit - daily_count),
            'hourly_used': hourly_count,
            'daily_used': daily_count,
        }

    def get_status_summary(self, safety_config):
        """
        Get a summary of all action statuses.
        
        Args:
            safety_config: SafetyConfig instance with limit settings
            
        Returns:
            Dict with status for all action types
        """
        summary = {}
        for action_type in ['like', 'retweet', 'dm', 'follow', 'unfollow']:
            remaining = self.get_remaining(action_type, safety_config)
            can_do, reason = self.can_perform(action_type, safety_config)
            summary[action_type] = {
                **remaining,
                'can_perform': can_do,
                'blocked_reason': reason,
            }
        return summary

    def reset_all(self):
        """Reset all counters (useful for testing or manual reset)"""
        self.data = self._create_new_session()
        self._save()

    def __repr__(self):
        return f"SessionStore(username='{self.username}', file='{self.filename}')"
