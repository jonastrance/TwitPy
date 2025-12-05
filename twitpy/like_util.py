"""Module for liking tweets"""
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


class LikeUtil:
    """Utility class for liking tweets"""

    def __init__(self, browser, amount, rate_limiter, 
                 delay_click=6, logger=None, debug=False):
        """
        Initialize LikeUtil.
        
        Args:
            browser: Selenium WebDriver instance
            amount: Maximum number of tweets to like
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
        self.num_liked = 0
        self.tweet_discovery = TweetDiscovery(browser, logger, debug)

    def like_from_hashtag(self, hashtag, search_type='latest'):
        """
        Like tweets from a hashtag search.
        
        Args:
            hashtag: Hashtag to search (with or without #)
            search_type: One of 'top', 'latest'
            
        Returns:
            Number of tweets liked
        """
        if self.logger:
            self.logger.info(f"Liking tweets from hashtag: {hashtag}")
        
        # Discover tweets
        tweets = self.tweet_discovery.search_by_hashtag(
            hashtag, 
            count=self.amount * 2,  # Get extra in case some are already liked
            search_type=search_type
        )
        
        # Filter to only likeable tweets
        likeable_tweets = self.tweet_discovery.filter_likeable(tweets)
        
        if self.logger:
            self.logger.info(f"Found {len(likeable_tweets)} likeable tweets")
        
        return self._like_tweets(likeable_tweets)

    def like_from_keyword(self, keyword, search_type='latest'):
        """
        Like tweets from a keyword search.
        
        Args:
            keyword: Keyword or phrase to search
            search_type: One of 'top', 'latest'
            
        Returns:
            Number of tweets liked
        """
        if self.logger:
            self.logger.info(f"Liking tweets from keyword: {keyword}")
        
        tweets = self.tweet_discovery.search_by_keyword(
            keyword,
            count=self.amount * 2,
            search_type=search_type
        )
        
        likeable_tweets = self.tweet_discovery.filter_likeable(tweets)
        
        if self.logger:
            self.logger.info(f"Found {len(likeable_tweets)} likeable tweets")
        
        return self._like_tweets(likeable_tweets)

    def like_from_timeline(self, username=None):
        """
        Like tweets from a user's timeline or home timeline.
        
        Args:
            username: Twitter username to get timeline from. 
                     If None, uses home timeline.
            
        Returns:
            Number of tweets liked
        """
        if username:
            if self.logger:
                self.logger.info(f"Liking tweets from {username}'s timeline")
            tweets = self.tweet_discovery.get_user_timeline(
                username, 
                count=self.amount * 2
            )
        else:
            if self.logger:
                self.logger.info("Liking tweets from home timeline")
            tweets = self.tweet_discovery.get_home_timeline(
                count=self.amount * 2
            )
        
        likeable_tweets = self.tweet_discovery.filter_likeable(tweets)
        
        if self.logger:
            self.logger.info(f"Found {len(likeable_tweets)} likeable tweets")
        
        return self._like_tweets(likeable_tweets)

    def _like_tweets(self, tweets):
        """
        Like a list of tweet elements.
        
        Args:
            tweets: List of tweet WebElement objects
            
        Returns:
            Number of tweets successfully liked
        """
        self.num_liked = 0
        
        for tweet in tweets:
            if self.num_liked >= self.amount:
                break
            
            # Check rate limits
            if not self.rate_limiter.check_and_wait('like'):
                if self.logger:
                    self.logger.warning("Rate limit reached, stopping likes")
                break
            
            try:
                if self._perform_like(tweet):
                    self.num_liked += 1
                    self.rate_limiter.record_action('like')
                    
                    if self.logger:
                        self.logger.info(f"Liked tweet {self.num_liked}/{self.amount}")
                    
                    # Wait before next action
                    self.rate_limiter.wait('like')
                    
            except StaleElementReferenceException:
                if self.logger and self.debug:
                    self.logger.debug("Tweet element went stale, skipping")
                continue
            except Exception as e:
                if self.logger:
                    self.logger.error(f"Error liking tweet: {e}")
                continue
        
        if self.logger:
            self.logger.info(f"Finished liking. Total liked: {self.num_liked}")
        
        return self.num_liked

    def _perform_like(self, tweet_element):
        """
        Perform the like action on a single tweet.
        
        Args:
            tweet_element: Tweet WebElement to like
            
        Returns:
            True if like was successful, False otherwise
        """
        try:
            # Find the like button within the tweet
            like_button = tweet_element.find_element(
                By.XPATH,
                TWEET_SELECTORS['like_button']
            )
            
            # Create action chain for human-like interaction
            action_chain = Actions(self.browser)
            action_chain.move_to_element(like_button)
            action_chain.wait(0.5)  # Small pause before clicking
            action_chain.click()
            action_chain.perform()
            
            # Small delay to let the action register
            sleep(1)
            
            # Verify the like was successful by checking for unlike button
            try:
                tweet_element.find_element(
                    By.XPATH,
                    TWEET_SELECTORS['unlike_button']
                )
                return True
            except NoSuchElementException:
                # Unlike button not found, like might have failed
                if self.logger and self.debug:
                    self.logger.debug("Could not verify like success")
                return True  # Assume success anyway
                
        except NoSuchElementException:
            if self.logger and self.debug:
                self.logger.debug("Like button not found on tweet")
            return False
        except ElementClickInterceptedException:
            if self.logger and self.debug:
                self.logger.debug("Click intercepted, tweet might be promoted")
            return False
        except StaleElementReferenceException:
            raise  # Re-raise to be handled by caller
        except Exception as e:
            if self.logger:
                self.logger.error(f"Unexpected error performing like: {e}")
            return False

    def get_stats(self):
        """
        Get statistics about the liking session.
        
        Returns:
            Dict with session statistics
        """
        remaining = self.rate_limiter.get_remaining('like')
        return {
            'liked_this_session': self.num_liked,
            'target_amount': self.amount,
            **remaining
        }
