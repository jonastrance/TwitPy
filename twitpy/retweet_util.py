"""Module for retweeting tweets"""
from selenium.webdriver.common.by import By
from selenium.common.exceptions import (
    StaleElementReferenceException,
    NoSuchElementException,
    ElementClickInterceptedException
)

from .actions import Actions
from .time_util import sleep
from .tweet_discovery import TweetDiscovery
from .selectors import TWEET_SELECTORS


class RetweetUtil:
    """Utility class for retweeting tweets"""

    def __init__(self, browser, amount, rate_limiter,
                 delay_click=8, logger=None, debug=False):
        """
        Initialize RetweetUtil.
        
        Args:
            browser: Selenium WebDriver instance
            amount: Maximum number of tweets to retweet
            rate_limiter: RateLimiter instance for rate limiting
            delay_click: Delay between clicks in seconds
            logger: Optional logger instance
            debug: Enable debug logging
        """
        self.browser = browser
        self.amount = amount
        self.rate_limiter = rate_limiter
        self.delay_click = delay_click
        self.logger = logger
        self.debug = debug
        self.num_retweeted = 0
        self.tweet_discovery = TweetDiscovery(browser, logger, debug)

    def retweet_from_hashtag(self, hashtag, search_type='latest'):
        """
        Retweet tweets from a hashtag search.
        
        Args:
            hashtag: Hashtag to search (with or without #)
            search_type: One of 'top', 'latest'
            
        Returns:
            Number of tweets retweeted
        """
        if self.logger:
            self.logger.info(f"Retweeting tweets from hashtag: {hashtag}")
        
        # Discover tweets
        tweets = self.tweet_discovery.search_by_hashtag(
            hashtag,
            count=self.amount * 2,  # Get extra in case some are already retweeted
            search_type=search_type
        )
        
        # Filter to only retweetable tweets
        retweetable_tweets = self.tweet_discovery.filter_retweetable(tweets)
        
        if self.logger:
            self.logger.info(f"Found {len(retweetable_tweets)} retweetable tweets")
        
        return self._retweet_tweets(retweetable_tweets)

    def retweet_from_keyword(self, keyword, search_type='latest'):
        """
        Retweet tweets from a keyword search.
        
        Args:
            keyword: Keyword or phrase to search
            search_type: One of 'top', 'latest'
            
        Returns:
            Number of tweets retweeted
        """
        if self.logger:
            self.logger.info(f"Retweeting tweets from keyword: {keyword}")
        
        tweets = self.tweet_discovery.search_by_keyword(
            keyword,
            count=self.amount * 2,
            search_type=search_type
        )
        
        retweetable_tweets = self.tweet_discovery.filter_retweetable(tweets)
        
        if self.logger:
            self.logger.info(f"Found {len(retweetable_tweets)} retweetable tweets")
        
        return self._retweet_tweets(retweetable_tweets)

    def retweet_from_timeline(self, username=None):
        """
        Retweet tweets from a user's timeline or home timeline.
        
        Args:
            username: Twitter username to get timeline from.
                     If None, uses home timeline.
            
        Returns:
            Number of tweets retweeted
        """
        if username:
            if self.logger:
                self.logger.info(f"Retweeting tweets from {username}'s timeline")
            tweets = self.tweet_discovery.get_user_timeline(
                username,
                count=self.amount * 2
            )
        else:
            if self.logger:
                self.logger.info("Retweeting tweets from home timeline")
            tweets = self.tweet_discovery.get_home_timeline(
                count=self.amount * 2
            )
        
        retweetable_tweets = self.tweet_discovery.filter_retweetable(tweets)
        
        if self.logger:
            self.logger.info(f"Found {len(retweetable_tweets)} retweetable tweets")
        
        return self._retweet_tweets(retweetable_tweets)

    def _retweet_tweets(self, tweets):
        """
        Retweet a list of tweet elements.
        
        Args:
            tweets: List of tweet WebElement objects
            
        Returns:
            Number of tweets successfully retweeted
        """
        self.num_retweeted = 0
        
        for tweet in tweets:
            if self.num_retweeted >= self.amount:
                break
            
            # Check rate limits
            if not self.rate_limiter.check_and_wait('retweet'):
                if self.logger:
                    self.logger.warning("Rate limit reached, stopping retweets")
                break
            
            try:
                if self._perform_retweet(tweet):
                    self.num_retweeted += 1
                    self.rate_limiter.record_action('retweet')
                    
                    if self.logger:
                        self.logger.info(
                            f"Retweeted tweet {self.num_retweeted}/{self.amount}"
                        )
                    
                    # Wait before next action
                    self.rate_limiter.wait('retweet')
                    
            except StaleElementReferenceException:
                if self.logger and self.debug:
                    self.logger.debug("Tweet element went stale, skipping")
                continue
            except Exception as e:
                if self.logger:
                    self.logger.error(f"Error retweeting: {e}")
                continue
        
        if self.logger:
            self.logger.info(f"Finished retweeting. Total retweeted: {self.num_retweeted}")
        
        return self.num_retweeted

    def _perform_retweet(self, tweet_element):
        """
        Perform the retweet action on a single tweet.
        
        Args:
            tweet_element: Tweet WebElement to retweet
            
        Returns:
            True if retweet was successful, False otherwise
        """
        try:
            # Find the retweet button within the tweet
            retweet_button = tweet_element.find_element(
                By.XPATH,
                TWEET_SELECTORS['retweet_button']
            )
            
            # Create action chain for human-like interaction
            action_chain = Actions(self.browser)
            action_chain.move_to_element(retweet_button)
            action_chain.wait(0.5)  # Small pause before clicking
            action_chain.click()
            action_chain.perform()
            
            # Wait for the retweet menu to appear
            sleep(1)
            
            # Click the confirm retweet option
            if not self._confirm_retweet():
                return False
            
            # Small delay to let the action register
            sleep(1)
            
            # Verify the retweet was successful
            try:
                tweet_element.find_element(
                    By.XPATH,
                    TWEET_SELECTORS['unretweet_button']
                )
                return True
            except NoSuchElementException:
                if self.logger and self.debug:
                    self.logger.debug("Could not verify retweet success")
                return True  # Assume success anyway
                
        except NoSuchElementException:
            if self.logger and self.debug:
                self.logger.debug("Retweet button not found on tweet")
            return False
        except ElementClickInterceptedException:
            if self.logger and self.debug:
                self.logger.debug("Click intercepted, tweet might be promoted")
            return False
        except StaleElementReferenceException:
            raise  # Re-raise to be handled by caller
        except Exception as e:
            if self.logger:
                self.logger.error(f"Unexpected error performing retweet: {e}")
            return False

    def _confirm_retweet(self):
        """
        Click the confirm retweet button in the popup menu.
        
        Returns:
            True if confirmation was successful, False otherwise
        """
        try:
            # Find the retweet confirmation button
            confirm_button = self.browser.find_element(
                By.XPATH,
                TWEET_SELECTORS['retweet_confirm']
            )
            
            action_chain = Actions(self.browser)
            action_chain.move_to_element(confirm_button)
            action_chain.wait(0.3)
            action_chain.click()
            action_chain.perform()
            
            return True
            
        except NoSuchElementException:
            # Try alternative: sometimes the menu structure is different
            try:
                # Look for any menu item with "Retweet" text
                retweet_option = self.browser.find_element(
                    By.XPATH,
                    "//div[@role='menuitem']//span[text()='Retweet']"
                )
                
                action_chain = Actions(self.browser)
                action_chain.move_to_element(retweet_option)
                action_chain.wait(0.3)
                action_chain.click()
                action_chain.perform()
                
                return True
            except NoSuchElementException:
                if self.logger and self.debug:
                    self.logger.debug("Could not find retweet confirmation button")
                return False
        except Exception as e:
            if self.logger:
                self.logger.error(f"Error confirming retweet: {e}")
            return False

    def get_stats(self):
        """
        Get statistics about the retweeting session.
        
        Returns:
            Dict with session statistics
        """
        remaining = self.rate_limiter.get_remaining('retweet')
        return {
            'retweeted_this_session': self.num_retweeted,
            'target_amount': self.amount,
            **remaining
        }
