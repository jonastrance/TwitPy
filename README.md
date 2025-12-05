# TwitPy
<img src="http://theinspirationroom.com/daily/design/2012/6/new_twitter_logo.jpg" align="right" width=100>

### Twitter automation for follow, unfollow, like, retweet, and DM.

[![MIT license](https://img.shields.io/badge/license-MIT-blue.svg)](https://github.com/timgrossmann/InstaPy/blob/master/LICENSE)
[![built with Selenium](https://img.shields.io/badge/built%20with-Selenium-red.svg)](https://github.com/SeleniumHQ/selenium)
[![built with Python3](https://img.shields.io/badge/built%20with-Python3-green.svg)](https://www.python.org/)

## Features

- **Follow** users from Twitter's recommendations
- **Unfollow** users from your following list
- **Like** tweets by hashtag, keyword, or from timelines
- **Retweet** tweets by hashtag, keyword, or from timelines
- **Send DMs** to individual users or new followers
- **Rate Limiting** with configurable hourly/daily caps
- **Session Persistence** to track totals across sessions

## Getting Started

```bash
git clone https://github.com/timgrossmann/TwitPy.git
cd TwitPy
pip install .
# or depending on your system
python setup.py install
```

Make sure to get the right `chromedriver` for your system [from here](https://sites.google.com/a/chromium.org/chromedriver/downloads). Just put it in /assets.

Copy `config.py.dist` to `config.py` and fill in your credentials:

```bash
cp config.py.dist config.py
```

Now edit the `quickstart.py` file to your needs.

## API Reference

### Basic Usage

```python
from twitpy import TwitPy

TwitPy(username="****", password="****", nogui=False) \
    .login() \
    .follow_from_recommended(amount=100) \
    .unfollow_users(amount=50) \
    .end()
```

### Like Tweets

```python
from twitpy import TwitPy

TwitPy(username="****", password="****") \
    .login() \
    # Like tweets from hashtag search
    .like_from_hashtag('#python', amount=50) \
    # Like tweets from keyword search
    .like_from_keyword('machine learning', amount=30) \
    # Like tweets from a user's timeline
    .like_from_timeline('elonmusk', amount=10) \
    # Like tweets from your home timeline
    .like_from_timeline(amount=20) \
    .end()
```

### Retweet Tweets

```python
from twitpy import TwitPy

TwitPy(username="****", password="****") \
    .login() \
    # Retweet from hashtag search
    .retweet_from_hashtag('#coding', amount=20) \
    # Retweet from keyword search
    .retweet_from_keyword('open source', amount=10) \
    # Retweet from a user's timeline
    .retweet_from_timeline('github', amount=5) \
    .end()
```

### Send Direct Messages

```python
from twitpy import TwitPy

TwitPy(username="****", password="****") \
    .login() \
    # Send a single DM
    .send_dm('username', 'Hello! Great to connect!') \
    # Send to multiple users
    .send_dm_to_list(['user1', 'user2'], 'Check out my project!') \
    # Send welcome message to new followers
    .send_dm_to_new_followers('Thanks for following!', count=10) \
    .end()
```

### Custom Rate Limits

```python
from twitpy import TwitPy, SafetyConfig

# Configure custom rate limits
custom_limits = {
    'like': {'hourly': 30, 'daily': 200, 'delay_min': 5, 'delay_max': 15},
    'retweet': {'hourly': 10, 'daily': 50, 'delay_min': 10, 'delay_max': 30},
    'dm': {'hourly': 5, 'daily': 20, 'delay_min': 60, 'delay_max': 120},
    'follow': {'hourly': 15, 'daily': 100, 'delay_min': 10, 'delay_max': 20},
    'unfollow': {'hourly': 15, 'daily': 100, 'delay_min': 10, 'delay_max': 20},
}

safety = SafetyConfig(custom_limits)

TwitPy(username="****", password="****", safety_config=safety) \
    .login() \
    .like_from_hashtag('#python', amount=50) \
    .get_rate_limit_status() \
    .end()
```

### Check Rate Limit Status

```python
from twitpy import TwitPy

bot = TwitPy(username="****", password="****")
bot.login()

# Print current rate limit status
bot.get_rate_limit_status()

# Get session statistics
stats = bot.get_session_stats()
print(f"Liked: {stats['liked']}")
print(f"Retweeted: {stats['retweeted']}")
print(f"DMs Sent: {stats['dms_sent']}")

bot.end()
```

## Default Rate Limits

To prevent account suspension, TwitPy uses conservative default rate limits:

| Action   | Hourly Limit | Daily Limit | Delay (seconds) |
|----------|--------------|-------------|-----------------|
| Like     | 50           | 500         | 3-10            |
| Retweet  | 25           | 200         | 5-15            |
| DM       | 10           | 50          | 30-60           |
| Follow   | 20           | 200         | 5-15            |
| Unfollow | 20           | 200         | 5-15            |

## Session Persistence

TwitPy automatically tracks your actions across sessions. Session data is stored in `./logs/sessions/` and includes:

- Hourly and daily action counts
- Automatic counter reset based on timestamps
- Prevention of exceeding rate limits even across script restarts

## Headless Mode (Servers)

To run TwitPy on a server without a display:

```python
TwitPy(username="****", password="****", nogui=True) \
    .login() \
    # ... your automation here
    .end()
```

## Project Structure

```
twitpy/
├── __init__.py           # Package exports
├── twitpy.py             # Main TwitPy class
├── safety_config.py      # Rate limit configuration
├── session_store.py      # Session persistence
├── rate_limiter.py       # Rate limiting logic
├── selectors.py          # Twitter DOM selectors
├── tweet_discovery.py    # Tweet search/discovery
├── like_util.py          # Like functionality
├── retweet_util.py       # Retweet functionality
├── dm_util.py            # DM functionality
├── follow_util.py        # Follow functionality
├── unfollow_util.py      # Unfollow functionality
├── login_util.py         # Login functionality
├── actions.py            # Selenium ActionChains
├── time_util.py          # Time utilities
├── print_log_writer.py   # Logging utilities
└── utils.py              # General utilities
```

## Disclaimer

This tool is for educational purposes only. Use responsibly and in accordance with Twitter's Terms of Service. Automated actions may result in account suspension if used aggressively.

## License

MIT License - see [LICENSE](LICENSE) for details.
