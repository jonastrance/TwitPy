"""Module for discovering tweets via search and timeline"""
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import (
    NoSuchElementException, 
    StaleElementReferenceException,
    TimeoutException
)
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from .time_util import sleep
from .selectors import (
    TWEET_SELECTORS, 
    SEARCH_SELECTORS,
    URLS,
    get_search_url,
    get_user_url
)


class TweetDiscovery:
    """Discovers tweets from various sources for liking/retweeting"""

    def __init__(self, browser, logger=None, debug=False):
        """
        Initialize TweetDiscovery.
        
        Args:
            browser: Selenium WebDriver instance
            logger: Optional logger instance
            debug: Enable debug logging
        """
        self.browser = browser
        self.logger = logger
        self.debug = debug

    def search_by_hashtag(self, hashtag, count=20, search_type='latest'):
        """
        Search for tweets by hashtag.
        
        Args:
            hashtag: Hashtag to search (with or without #)
            count: Maximum number of tweets to return
            search_type: One of 'top', 'latest', 'photos', 'videos'
            
        Returns:
            List of tweet WebElement objects
        """
        # Ensure hashtag has # prefix
        if not hashtag.startswith('#'):
            hashtag = f'#{hashtag}'
        
        if self.logger:
            self.logger.info(f"Searching for tweets with hashtag: {hashtag}")
        
        url = get_search_url(hashtag, search_type)
        self.browser.get(url)
        sleep(3)  # Wait for page load
        
        return self._scroll_and_collect(count)

    def search_by_keyword(self, keyword, count=20, search_type='latest'):
        """
        Search for tweets by keyword.
        
        Args:
            keyword: Keyword or phrase to search
            count: Maximum number of tweets to return
            search_type: One of 'top', 'latest', 'photos', 'videos'
            
        Returns:
            List of tweet WebElement objects
        """
        if self.logger:
            self.logger.info(f"Searching for tweets with keyword: {keyword}")
        
        url = get_search_url(keyword, search_type)
        self.browser.get(url)
        sleep(3)  # Wait for page load
        
        return self._scroll_and_collect(count)

    def get_user_timeline(self, username, count=20):
        """
        Get tweets from a user's timeline.
        
        Args:
            username: Twitter username (without @)
            count: Maximum number of tweets to return
            
        Returns:
            List of tweet WebElement objects
        """
        # Remove @ if present
        username = username.lstrip('@')
        
        if self.logger:
            self.logger.info(f"Getting timeline for user: {username}")
        
        url = get_user_url(username)
        self.browser.get(url)
        sleep(3)  # Wait for page load
        
        return self._scroll_and_collect(count)

    def get_home_timeline(self, count=20):
        """
        Get tweets from the home timeline.
        
        Args:
            count: Maximum number of tweets to return
            
        Returns:
            List of tweet WebElement objects
        """
        if self.logger:
            self.logger.info("Getting home timeline")
        
        self.browser.get(URLS['home'])
        sleep(3)  # Wait for page load
        
        return self._scroll_and_collect(count)

    def _scroll_and_collect(self, count, max_scrolls=20):
        """
        Scroll the page and collect tweet elements.
        
        Args:
            count: Target number of tweets to collect
            max_scrolls: Maximum number of scroll attempts
            
        Returns:
            List of tweet WebElement objects
        """
        collected_tweets = []
        seen_tweet_ids = set()
        scroll_count = 0
        no_new_tweets_count = 0
        
        while len(collected_tweets) < count and scroll_count < max_scrolls:
            # Find all tweet elements on the page
            try:
                tweets = self.browser.find_elements(
                    By.XPATH, 
                    TWEET_SELECTORS['tweet_article']
                )
            except Exception as e:
                if self.logger:
                    self.logger.warning(f"Error finding tweets: {e}")
                tweets = []
            
            # Filter to only new tweets we haven't seen
            new_tweets_found = False
            for tweet in tweets:
                try:
                    # Use the element's location as a pseudo-ID
                    tweet_id = self._get_tweet_identifier(tweet)
                    if tweet_id and tweet_id not in seen_tweet_ids:
                        seen_tweet_ids.add(tweet_id)
                        collected_tweets.append(tweet)
                        new_tweets_found = True
                        
                        if len(collected_tweets) >= count:
                            break
                except StaleElementReferenceException:
                    continue
            
            if not new_tweets_found:
                no_new_tweets_count += 1
                if no_new_tweets_count >= 3:
                    if self.logger and self.debug:
                        self.logger.debug("No new tweets found after 3 scrolls, stopping")
                    break
            else:
                no_new_tweets_count = 0
            
            # Scroll down
            self._scroll_down()
            sleep(2)  # Wait for content to load
            scroll_count += 1
            
            if self.logger and self.debug:
                self.logger.debug(
                    f"Scroll {scroll_count}: collected {len(collected_tweets)}/{count} tweets"
                )
        
        if self.logger:
            self.logger.info(f"Collected {len(collected_tweets)} tweets")
        
        return collected_tweets[:count]

    def _get_tweet_identifier(self, tweet_element):
        """
        Get a unique identifier for a tweet element.
        
        Args:
            tweet_element: Tweet WebElement
            
        Returns:
            String identifier or None
        """
        try:
            # Try to get the tweet link which contains the tweet ID
            links = tweet_element.find_elements(By.XPATH, ".//a[contains(@href, '/status/')]")
            if links:
                href = links[0].get_attribute('href')
                # Extract tweet ID from URL
                if '/status/' in href:
                    return href.split('/status/')[-1].split('?')[0].split('/')[0]
        except (NoSuchElementException, StaleElementReferenceException):
            pass
        
        # Fallback: use element location
        try:
            location = tweet_element.location
            return f"{location['x']}_{location['y']}"
        except Exception:
            return None

    def _scroll_down(self):
        """Scroll the page down"""
        try:
            body = self.browser.find_element(By.TAG_NAME, "body")
            body.send_keys(Keys.PAGE_DOWN)
            body.send_keys(Keys.PAGE_DOWN)
        except Exception:
            # Fallback: use JavaScript scroll
            self.browser.execute_script(
                "window.scrollBy(0, window.innerHeight);"
            )

    def filter_likeable(self, tweets):
        """
        Filter tweets to only those that can be liked (not already liked).
        
        Args:
            tweets: List of tweet WebElement objects
            
        Returns:
            List of tweets that haven't been liked yet
        """
        likeable = []
        for tweet in tweets:
            try:
                # Check if the tweet has an unlike button (meaning it's already liked)
                unlike_buttons = tweet.find_elements(
                    By.XPATH, 
                    TWEET_SELECTORS['unlike_button']
                )
                if not unlike_buttons:
                    # Has like button, not unlike - can be liked
                    like_buttons = tweet.find_elements(
                        By.XPATH,
                        TWEET_SELECTORS['like_button']
                    )
                    if like_buttons:
                        likeable.append(tweet)
            except StaleElementReferenceException:
                continue
        return likeable

    def filter_retweetable(self, tweets):
        """
        Filter tweets to only those that can be retweeted (not already retweeted).
        
        Args:
            tweets: List of tweet WebElement objects
            
        Returns:
            List of tweets that haven't been retweeted yet
        """
        retweetable = []
        for tweet in tweets:
            try:
                # Check if the tweet has an unretweet button (meaning it's already retweeted)
                unretweet_buttons = tweet.find_elements(
                    By.XPATH,
                    TWEET_SELECTORS['unretweet_button']
                )
                if not unretweet_buttons:
                    # Has retweet button, not unretweet - can be retweeted
                    retweet_buttons = tweet.find_elements(
                        By.XPATH,
                        TWEET_SELECTORS['retweet_button']
                    )
                    if retweet_buttons:
                        retweetable.append(tweet)
            except StaleElementReferenceException:
                continue
        return retweetable

    def get_tweet_text(self, tweet_element):
        """
        Get the text content of a tweet.
        
        Args:
            tweet_element: Tweet WebElement
            
        Returns:
            Tweet text or empty string
        """
        try:
            text_element = tweet_element.find_element(
                By.XPATH,
                TWEET_SELECTORS['tweet_text']
            )
            return text_element.text
        except (NoSuchElementException, StaleElementReferenceException):
            return ""

    def get_tweet_author(self, tweet_element):
        """
        Get the author username of a tweet.
        
        Args:
            tweet_element: Tweet WebElement
            
        Returns:
            Username or None
        """
        try:
            author_elements = tweet_element.find_elements(
                By.XPATH,
                TWEET_SELECTORS['tweet_author']
            )
            if author_elements:
                href = author_elements[0].get_attribute('href')
                return href.split('/')[-1] if href else None
        except (NoSuchElementException, StaleElementReferenceException):
            pass
        return None
