"""
TwitPy Quickstart Script

This script demonstrates how to use TwitPy for Twitter automation.
Edit the examples below to suit your needs.
"""
from twitpy import TwitPy, SafetyConfig

try:
    import config
except ImportError:
    raise ImportError("Missing config.py. Did you copy it from config.py.dist?")


# =============================================================================
# BASIC USAGE (Original functionality)
# =============================================================================

def basic_example():
    """Basic follow/unfollow automation"""
    TwitPy(
        username=config.USERNAME, 
        password=config.PASSWORD,
        chrome_path=config.CHROME_PATH
    ) \
        .login() \
        .unfollow_users(amount=15) \
        .follow_from_recommended(amount=100) \
        .end()


# =============================================================================
# NEW FEATURES: Like, Retweet, and DM
# =============================================================================

def engagement_example():
    """
    Engagement automation: like and retweet tweets by hashtag
    """
    TwitPy(
        username=config.USERNAME,
        password=config.PASSWORD,
        chrome_path=config.CHROME_PATH
    ) \
        .login() \
        .like_from_hashtag('#python', amount=30) \
        .like_from_hashtag('#automation', amount=20) \
        .retweet_from_hashtag('#coding', amount=10) \
        .get_rate_limit_status() \
        .end()


def timeline_engagement_example():
    """
    Engage with tweets from specific users' timelines
    """
    TwitPy(
        username=config.USERNAME,
        password=config.PASSWORD,
        chrome_path=config.CHROME_PATH
    ) \
        .login() \
        .like_from_timeline('elonmusk', amount=5) \
        .like_from_timeline(amount=10)  # Home timeline \
        .retweet_from_timeline('python', amount=3) \
        .end()


def dm_example():
    """
    Send direct messages to users
    """
    TwitPy(
        username=config.USERNAME,
        password=config.PASSWORD,
        chrome_path=config.CHROME_PATH
    ) \
        .login() \
        .send_dm('friend_username', 'Hey! Check out my new project!') \
        .send_dm_to_new_followers('Thanks for following! Feel free to reach out.', count=5) \
        .end()


# =============================================================================
# ADVANCED: Custom Rate Limits
# =============================================================================

def custom_rate_limits_example():
    """
    Use custom rate limits for safer automation
    """
    # Custom safety configuration with more conservative limits
    custom_limits = {
        'like': {
            'hourly': 30,      # Max 30 likes per hour
            'daily': 200,      # Max 200 likes per day
            'delay_min': 5,    # Minimum 5 seconds between likes
            'delay_max': 15,   # Maximum 15 seconds between likes
        },
        'retweet': {
            'hourly': 10,      # Max 10 retweets per hour
            'daily': 50,       # Max 50 retweets per day
            'delay_min': 10,   # Minimum 10 seconds between retweets
            'delay_max': 30,   # Maximum 30 seconds between retweets
        },
        'dm': {
            'hourly': 5,       # Max 5 DMs per hour
            'daily': 20,       # Max 20 DMs per day
            'delay_min': 60,   # Minimum 60 seconds between DMs
            'delay_max': 120,  # Maximum 120 seconds between DMs
        },
        'follow': {
            'hourly': 15,
            'daily': 100,
            'delay_min': 10,
            'delay_max': 20,
        },
        'unfollow': {
            'hourly': 15,
            'daily': 100,
            'delay_min': 10,
            'delay_max': 20,
        },
    }
    
    safety = SafetyConfig(custom_limits)
    
    TwitPy(
        username=config.USERNAME,
        password=config.PASSWORD,
        chrome_path=config.CHROME_PATH,
        safety_config=safety
    ) \
        .login() \
        .like_from_hashtag('#python', amount=50) \
        .retweet_from_hashtag('#coding', amount=20) \
        .follow_from_recommended(amount=50) \
        .get_rate_limit_status() \
        .end()


# =============================================================================
# FULL WORKFLOW EXAMPLE
# =============================================================================

def full_workflow_example():
    """
    Complete automation workflow combining all features
    """
    # Use default safety limits (conservative)
    bot = TwitPy(
        username=config.USERNAME,
        password=config.PASSWORD,
        chrome_path=config.CHROME_PATH
    )
    
    bot.login()
    
    # 1. Engage with content in your niche
    bot.like_from_hashtag('#python', amount=25)
    bot.like_from_hashtag('#webdev', amount=25)
    bot.retweet_from_hashtag('#coding', amount=10)
    
    # 2. Follow potential connections
    bot.follow_from_recommended(amount=30)
    
    # 3. Clean up your following list
    bot.unfollow_users(amount=20)
    
    # 4. Send welcome messages to new followers
    bot.send_dm_to_new_followers(
        "Thanks for the follow! I tweet about Python and web development. "
        "Feel free to reach out if you have any questions!",
        count=5
    )
    
    # 5. Check rate limit status
    bot.get_rate_limit_status()
    
    # 6. Get session statistics
    stats = bot.get_session_stats()
    print(f"\n=== Session Stats ===")
    print(f"Followed: {stats['followed']}")
    print(f"Liked: {stats['liked']}")
    print(f"Retweeted: {stats['retweeted']}")
    print(f"DMs Sent: {stats['dms_sent']}")
    
    bot.end()


# =============================================================================
# MAIN
# =============================================================================

if __name__ == "__main__":
    # Run the basic example by default
    # Uncomment the example you want to run
    
    basic_example()
    # engagement_example()
    # timeline_engagement_example()
    # dm_example()
    # custom_rate_limits_example()
    # full_workflow_example()
