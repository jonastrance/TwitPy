"""OS Modules environ method to get the setup vars from the Environment"""
from datetime import datetime
from pyvirtualdisplay import Display
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

from .utils import get_logger, parse_args
from .login_util import login_user
from .print_log_writer import log_follower_num
from .follow_util import FollowUtil
from .unfollow_util import UnfollowUtil
from .like_util import LikeUtil
from .retweet_util import RetweetUtil
from .dm_util import DMUtil
from .safety_config import SafetyConfig
from .session_store import SessionStore
from .rate_limiter import RateLimiter

LOGGER = get_logger()
ARGS = parse_args()

class TwitPy:
    """Class to be instantiated to use the script"""

    def __init__(self, username=None, password=None, nogui=False, 
                 chrome_path="./assets/chromedriver", safety_config=None):
        """
        Initialize TwitPy.
        
        Args:
            username: Twitter username or email
            password: Twitter password
            nogui: Run in headless mode (for servers)
            chrome_path: Path to chromedriver executable
            safety_config: Optional SafetyConfig instance for rate limiting
        """
        if nogui:
            self.display = Display(visible=0, size=(800, 600))
            self.display.start()

        chrome_options = Options()
        chrome_options.add_argument("--dns-prefetch-disable")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--lang=en-US")
        chrome_options.add_experimental_option("prefs", {"intl.accept_languages": "en-US"})

        # managed_default_content_settings.images = 2: Disable images load, this setting can improve pageload & save bandwidth
        # default_content_setting_values.notifications = 2: Disable notifications
        # credentials_enable_service & password_manager_enabled = false: Ignore save password prompt from chrome
        chrome_prefs = {
            "intl.accept_languages": "en-US",
            "profile.managed_default_content_settings.images": 2,
            "profile.default_content_setting_values.notifications": 2,
            "credentials_enable_service": False,
            "profile": {"password_manager_enabled": False},
        }
        chrome_options.add_experimental_option("prefs", chrome_prefs)

        self.browser = webdriver.Chrome(chrome_path, chrome_options=chrome_options)
        self.browser.implicitly_wait(5)

        self.logFile = open("./logs/logFile.txt", "a+")
        self.logFile.write("Session started - %s\n" % (datetime.now().strftime("%Y-%m-%d %H:%M:%S")))

        if not username or not password:
            LOGGER.info("Please provide Username and Password")
            return

        self.username = username
        self.password = password
        self.nogui = nogui

        self.followed = 0
        self.liked = 0
        self.retweeted = 0
        self.dms_sent = 0

        self.ignore_users = []

        self.aborting = False
        
        # Initialize safety infrastructure
        self.safety_config = safety_config or SafetyConfig()
        self.session_store = SessionStore(username)
        self.rate_limiter = RateLimiter(
            self.session_store,
            self.safety_config,
            logger=LOGGER
        )

    def login(self):
        """Used to login the user either with the username and password"""
        LOGGER.info("Logging in...")
        if not login_user(self.browser, self.username, self.password):
            LOGGER.info("Wrong login data!")
            self.logFile.write("Wrong login data!\n")

            self.aborting = True
        else:
            LOGGER.info("Logged in successfully!")
            self.logFile.write("Logged in successfully!\n")

        try:
            # get the username from the logo image link, in case we log in with the email.
            profile_logos = self.browser.find_elements_by_xpath("//div[@style='flex-basis: 49px;']//a")
            self.username = profile_logos[0].get_attribute("href").split("/")[-1]
        except IndexError:
            pass

        log_follower_num(self.browser, self.username)

        return self

    def follow_from_recommended(self, amount=50):
        """Follows given amount of users from the 'Who to follow' list"""

        if self.aborting:
            return self

        followed = amount

        follow_util = FollowUtil(self.browser, amount, logger=LOGGER, debug=ARGS.debug)

        while followed > 0:
            new_followed = follow_util.follow_from_recommended()

            if new_followed == 0:
                print("Aborting because no recommendations left")
                self.logFile.write("Aborting because no recommendations left\n")
                break

            followed -= new_followed

            LOGGER.info("New followed {}".format(new_followed))


        self.followed += followed

        return self

    def unfollow_users(self, amount=50):
        """Unfollows given amount of users"""

        if self.aborting:
            return self

        to_unfollow = amount
        unfollow_util = UnfollowUtil(self.browser, amount, logger=LOGGER, debug=ARGS.debug)

        while to_unfollow > 0:
            new_unfollowed = unfollow_util.unfollow_users()

            if new_unfollowed == 0:
                break

            to_unfollow -= new_unfollowed

            LOGGER.info("New unfollowed {}".format(new_unfollowed))

        return self

    # ==================== NEW LIKE METHODS ====================

    def like_from_hashtag(self, hashtag, amount=50, search_type='latest'):
        """
        Like tweets from a hashtag search.
        
        Args:
            hashtag: Hashtag to search (with or without #)
            amount: Maximum number of tweets to like
            search_type: One of 'top', 'latest'
            
        Returns:
            self for method chaining
        """
        if self.aborting:
            return self

        LOGGER.info(f"Starting to like {amount} tweets from #{hashtag}")
        self.logFile.write(f"Liking tweets from #{hashtag}\n")

        like_util = LikeUtil(
            self.browser, amount, self.rate_limiter,
            logger=LOGGER, debug=ARGS.debug
        )
        
        self.liked = like_util.like_from_hashtag(hashtag, search_type)
        
        LOGGER.info(f"Liked {self.liked} tweets from #{hashtag}")
        self.logFile.write(f"Liked {self.liked} tweets\n")

        return self

    def like_from_keyword(self, keyword, amount=50, search_type='latest'):
        """
        Like tweets from a keyword search.
        
        Args:
            keyword: Keyword or phrase to search
            amount: Maximum number of tweets to like
            search_type: One of 'top', 'latest'
            
        Returns:
            self for method chaining
        """
        if self.aborting:
            return self

        LOGGER.info(f"Starting to like {amount} tweets with keyword: {keyword}")
        self.logFile.write(f"Liking tweets with keyword: {keyword}\n")

        like_util = LikeUtil(
            self.browser, amount, self.rate_limiter,
            logger=LOGGER, debug=ARGS.debug
        )
        
        self.liked = like_util.like_from_keyword(keyword, search_type)
        
        LOGGER.info(f"Liked {self.liked} tweets with keyword: {keyword}")
        self.logFile.write(f"Liked {self.liked} tweets\n")

        return self

    def like_from_timeline(self, username=None, amount=50):
        """
        Like tweets from a user's timeline or home timeline.
        
        Args:
            username: Twitter username to get timeline from.
                     If None, uses home timeline.
            amount: Maximum number of tweets to like
            
        Returns:
            self for method chaining
        """
        if self.aborting:
            return self

        target = username if username else "home timeline"
        LOGGER.info(f"Starting to like {amount} tweets from {target}")
        self.logFile.write(f"Liking tweets from {target}\n")

        like_util = LikeUtil(
            self.browser, amount, self.rate_limiter,
            logger=LOGGER, debug=ARGS.debug
        )
        
        self.liked = like_util.like_from_timeline(username)
        
        LOGGER.info(f"Liked {self.liked} tweets from {target}")
        self.logFile.write(f"Liked {self.liked} tweets\n")

        return self

    # ==================== NEW RETWEET METHODS ====================

    def retweet_from_hashtag(self, hashtag, amount=25, search_type='latest'):
        """
        Retweet tweets from a hashtag search.
        
        Args:
            hashtag: Hashtag to search (with or without #)
            amount: Maximum number of tweets to retweet
            search_type: One of 'top', 'latest'
            
        Returns:
            self for method chaining
        """
        if self.aborting:
            return self

        LOGGER.info(f"Starting to retweet {amount} tweets from #{hashtag}")
        self.logFile.write(f"Retweeting tweets from #{hashtag}\n")

        retweet_util = RetweetUtil(
            self.browser, amount, self.rate_limiter,
            logger=LOGGER, debug=ARGS.debug
        )
        
        self.retweeted = retweet_util.retweet_from_hashtag(hashtag, search_type)
        
        LOGGER.info(f"Retweeted {self.retweeted} tweets from #{hashtag}")
        self.logFile.write(f"Retweeted {self.retweeted} tweets\n")

        return self

    def retweet_from_keyword(self, keyword, amount=25, search_type='latest'):
        """
        Retweet tweets from a keyword search.
        
        Args:
            keyword: Keyword or phrase to search
            amount: Maximum number of tweets to retweet
            search_type: One of 'top', 'latest'
            
        Returns:
            self for method chaining
        """
        if self.aborting:
            return self

        LOGGER.info(f"Starting to retweet {amount} tweets with keyword: {keyword}")
        self.logFile.write(f"Retweeting tweets with keyword: {keyword}\n")

        retweet_util = RetweetUtil(
            self.browser, amount, self.rate_limiter,
            logger=LOGGER, debug=ARGS.debug
        )
        
        self.retweeted = retweet_util.retweet_from_keyword(keyword, search_type)
        
        LOGGER.info(f"Retweeted {self.retweeted} tweets with keyword: {keyword}")
        self.logFile.write(f"Retweeted {self.retweeted} tweets\n")

        return self

    def retweet_from_timeline(self, username=None, amount=25):
        """
        Retweet tweets from a user's timeline or home timeline.
        
        Args:
            username: Twitter username to get timeline from.
                     If None, uses home timeline.
            amount: Maximum number of tweets to retweet
            
        Returns:
            self for method chaining
        """
        if self.aborting:
            return self

        target = username if username else "home timeline"
        LOGGER.info(f"Starting to retweet {amount} tweets from {target}")
        self.logFile.write(f"Retweeting tweets from {target}\n")

        retweet_util = RetweetUtil(
            self.browser, amount, self.rate_limiter,
            logger=LOGGER, debug=ARGS.debug
        )
        
        self.retweeted = retweet_util.retweet_from_timeline(username)
        
        LOGGER.info(f"Retweeted {self.retweeted} tweets from {target}")
        self.logFile.write(f"Retweeted {self.retweeted} tweets\n")

        return self

    # ==================== NEW DM METHODS ====================

    def send_dm(self, username, message):
        """
        Send a direct message to a user.
        
        Args:
            username: Twitter username (without @)
            message: Message text to send
            
        Returns:
            self for method chaining
        """
        if self.aborting:
            return self

        LOGGER.info(f"Sending DM to {username}")
        self.logFile.write(f"Sending DM to {username}\n")

        dm_util = DMUtil(
            self.browser, self.rate_limiter,
            logger=LOGGER, debug=ARGS.debug
        )
        
        if dm_util.send_dm(username, message):
            self.dms_sent += 1
            self.logFile.write(f"Successfully sent DM to {username}\n")
        else:
            self.logFile.write(f"Failed to send DM to {username}\n")

        return self

    def send_dm_to_list(self, usernames, message):
        """
        Send the same message to multiple users.
        
        Args:
            usernames: List of Twitter usernames
            message: Message text to send to all users
            
        Returns:
            self for method chaining
        """
        if self.aborting:
            return self

        LOGGER.info(f"Sending DM to {len(usernames)} users")
        self.logFile.write(f"Sending DM to {len(usernames)} users\n")

        dm_util = DMUtil(
            self.browser, self.rate_limiter,
            logger=LOGGER, debug=ARGS.debug
        )
        
        sent = dm_util.send_dm_to_list(usernames, message)
        self.dms_sent += sent
        
        LOGGER.info(f"Successfully sent {sent} DMs")
        self.logFile.write(f"Successfully sent {sent} DMs\n")

        return self

    def send_dm_to_new_followers(self, message, count=10):
        """
        Send a welcome DM to recent followers.
        
        Args:
            message: Welcome message to send
            count: Maximum number of followers to message
            
        Returns:
            self for method chaining
        """
        if self.aborting:
            return self

        LOGGER.info(f"Sending welcome DM to up to {count} new followers")
        self.logFile.write(f"Sending welcome DM to new followers\n")

        dm_util = DMUtil(
            self.browser, self.rate_limiter,
            logger=LOGGER, debug=ARGS.debug
        )
        
        sent = dm_util.send_dm_to_new_followers(message, count)
        self.dms_sent += sent
        
        LOGGER.info(f"Successfully sent {sent} welcome DMs")
        self.logFile.write(f"Successfully sent {sent} welcome DMs\n")

        return self

    # ==================== STATUS METHODS ====================

    def get_rate_limit_status(self):
        """
        Get current rate limit status for all actions.
        
        Returns:
            self for method chaining (prints status to log)
        """
        status = self.rate_limiter.get_status()
        
        LOGGER.info("=" * 40)
        LOGGER.info("Rate Limit Status:")
        for action, info in status.items():
            LOGGER.info(f"  {action}:")
            LOGGER.info(f"    Hourly: {info['hourly_used']}/{info['hourly_used'] + info['hourly_remaining']}")
            LOGGER.info(f"    Daily: {info['daily_used']}/{info['daily_used'] + info['daily_remaining']}")
            if not info['can_perform']:
                LOGGER.info(f"    BLOCKED: {info['blocked_reason']}")
        LOGGER.info("=" * 40)
        
        return self

    def get_session_stats(self):
        """
        Get statistics for the current session.
        
        Returns:
            Dict with session statistics
        """
        return {
            'followed': self.followed,
            'liked': self.liked,
            'retweeted': self.retweeted,
            'dms_sent': self.dms_sent,
            'rate_limits': self.rate_limiter.get_status(),
        }

    def end(self):
        """Closes the current session"""
        self.browser.delete_all_cookies()
        self.browser.close()

        if self.nogui:
            self.display.stop()

        LOGGER.info("Session ended")
        LOGGER.info("-------------")

        self.logFile.write("\nSession ended - {}\n".format(datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        self.logFile.write("-" * 20 + "\n\n")
        self.logFile.close()

        with open("./logs/followed.txt", "w") as followFile:
            followFile.write(str(self.followed))
