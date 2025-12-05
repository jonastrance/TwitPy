"""Module for sending direct messages"""
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import (
    NoSuchElementException,
    ElementClickInterceptedException,
    TimeoutException
)
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from .actions import Actions
from .time_util import sleep
from .selectors import DM_SELECTORS, USER_SELECTORS, URLS, get_user_url


class DMUtil:
    """Utility class for sending direct messages"""

    def __init__(self, browser, rate_limiter,
                 delay_send=30, logger=None, debug=False):
        """
        Initialize DMUtil.
        
        Args:
            browser: Selenium WebDriver instance
            rate_limiter: RateLimiter instance for rate limiting
            delay_send: Delay between DMs in seconds
            logger: Optional logger instance
            debug: Enable debug logging
        """
        self.browser = browser
        self.rate_limiter = rate_limiter
        self.delay_send = delay_send
        self.logger = logger
        self.debug = debug
        self.num_sent = 0
        self.sent_to = []  # Track users we've messaged

    def send_dm(self, username, message):
        """
        Send a direct message to a single user.
        
        Args:
            username: Twitter username (without @)
            message: Message text to send
            
        Returns:
            True if message was sent successfully, False otherwise
        """
        username = username.lstrip('@')
        
        if self.logger:
            self.logger.info(f"Sending DM to: {username}")
        
        # Check rate limits
        if not self.rate_limiter.check_and_wait('dm'):
            if self.logger:
                self.logger.warning("DM rate limit reached")
            return False
        
        try:
            success = self._send_dm_via_profile(username, message)
            
            if success:
                self.num_sent += 1
                self.sent_to.append(username)
                self.rate_limiter.record_action('dm')
                
                if self.logger:
                    self.logger.info(f"Successfully sent DM to {username}")
                
                # Wait before next action
                self.rate_limiter.wait('dm')
                return True
            else:
                if self.logger:
                    self.logger.warning(f"Failed to send DM to {username}")
                return False
                
        except Exception as e:
            if self.logger:
                self.logger.error(f"Error sending DM to {username}: {e}")
            return False

    def send_dm_to_list(self, usernames, message):
        """
        Send the same message to multiple users.
        
        Args:
            usernames: List of Twitter usernames
            message: Message text to send to all users
            
        Returns:
            Number of messages successfully sent
        """
        if self.logger:
            self.logger.info(f"Sending DM to {len(usernames)} users")
        
        successful = 0
        
        for username in usernames:
            # Check rate limits before each DM
            if not self.rate_limiter.check_and_wait('dm'):
                if self.logger:
                    self.logger.warning("DM rate limit reached, stopping")
                break
            
            if self.send_dm(username, message):
                successful += 1
        
        if self.logger:
            self.logger.info(f"Sent DMs to {successful}/{len(usernames)} users")
        
        return successful

    def send_dm_to_new_followers(self, message, count=10):
        """
        Send a welcome DM to recent followers.
        
        Args:
            message: Welcome message to send
            count: Maximum number of followers to message
            
        Returns:
            Number of messages successfully sent
        """
        if self.logger:
            self.logger.info(f"Sending welcome DM to up to {count} new followers")
        
        # Get list of recent followers
        followers = self._get_recent_followers(count * 2)  # Get extra in case some fail
        
        if not followers:
            if self.logger:
                self.logger.warning("Could not get followers list")
            return 0
        
        # Filter out users we've already messaged (if tracking is enabled)
        new_followers = [f for f in followers if f not in self.sent_to]
        
        if self.logger:
            self.logger.info(f"Found {len(new_followers)} new followers to message")
        
        return self.send_dm_to_list(new_followers[:count], message)

    def _send_dm_via_profile(self, username, message):
        """
        Send a DM by navigating to user's profile.
        
        Args:
            username: Twitter username
            message: Message to send
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Navigate to user's profile
            self.browser.get(get_user_url(username))
            sleep(3)
            
            # Find and click the message button
            message_button = self._find_message_button()
            if not message_button:
                if self.logger and self.debug:
                    self.logger.debug(f"Could not find message button for {username}")
                return False
            
            # Click the message button
            action_chain = Actions(self.browser)
            action_chain.move_to_element(message_button)
            action_chain.wait(0.5)
            action_chain.click()
            action_chain.perform()
            
            sleep(2)  # Wait for DM dialog to open
            
            # Type and send the message
            return self._compose_and_send(message)
            
        except Exception as e:
            if self.logger:
                self.logger.error(f"Error in _send_dm_via_profile: {e}")
            return False

    def _find_message_button(self):
        """
        Find the message button on a user's profile.
        
        Returns:
            WebElement or None
        """
        # Try primary selector
        try:
            return self.browser.find_element(
                By.XPATH,
                DM_SELECTORS['message_button']
            )
        except NoSuchElementException:
            pass
        
        # Try alternative selectors
        alternative_selectors = [
            "//div[@data-testid='sendDMFromProfile']",
            "//a[contains(@href,'/messages/')]",
            "//div[@aria-label='Message']",
            "//button[@aria-label='Message']",
        ]
        
        for selector in alternative_selectors:
            try:
                return self.browser.find_element(By.XPATH, selector)
            except NoSuchElementException:
                continue
        
        return None

    def _compose_and_send(self, message):
        """
        Compose and send a message in the DM dialog.
        
        Args:
            message: Message text to send
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Find the message input field
            input_field = self._find_dm_input()
            if not input_field:
                if self.logger and self.debug:
                    self.logger.debug("Could not find DM input field")
                return False
            
            # Click to focus the input
            action_chain = Actions(self.browser)
            action_chain.move_to_element(input_field)
            action_chain.click()
            action_chain.perform()
            
            sleep(0.5)
            
            # Type the message with human-like delays
            self._type_message(input_field, message)
            
            sleep(1)
            
            # Find and click the send button
            send_button = self._find_send_button()
            if not send_button:
                if self.logger and self.debug:
                    self.logger.debug("Could not find send button")
                return False
            
            action_chain = Actions(self.browser)
            action_chain.move_to_element(send_button)
            action_chain.wait(0.3)
            action_chain.click()
            action_chain.perform()
            
            sleep(2)  # Wait for message to be sent
            
            return True
            
        except Exception as e:
            if self.logger:
                self.logger.error(f"Error composing/sending message: {e}")
            return False

    def _find_dm_input(self):
        """
        Find the DM input field.
        
        Returns:
            WebElement or None
        """
        selectors = [
            DM_SELECTORS['dm_input'],
            DM_SELECTORS['dm_input_alt'],
            "//div[@data-testid='dmComposerTextInput']//div[@role='textbox']",
            "//div[@role='textbox'][@data-contents='true']",
            "//div[contains(@class,'DraftEditor')]//div[@role='textbox']",
        ]
        
        for selector in selectors:
            try:
                element = self.browser.find_element(By.XPATH, selector)
                if element:
                    return element
            except NoSuchElementException:
                continue
        
        return None

    def _find_send_button(self):
        """
        Find the send button in the DM dialog.
        
        Returns:
            WebElement or None
        """
        selectors = [
            DM_SELECTORS['dm_send_button'],
            DM_SELECTORS['dm_send_button_alt'],
            "//button[@data-testid='dmComposerSendButton']",
            "//div[@data-testid='sendButton']",
            "//button[@aria-label='Send']",
        ]
        
        for selector in selectors:
            try:
                element = self.browser.find_element(By.XPATH, selector)
                if element:
                    return element
            except NoSuchElementException:
                continue
        
        return None

    def _type_message(self, input_field, message):
        """
        Type a message with human-like delays.
        
        Args:
            input_field: Input field WebElement
            message: Message text to type
        """
        # Clear any existing content
        input_field.clear()
        
        # Type character by character with small random delays
        for char in message:
            input_field.send_keys(char)
            sleep(0.05)  # Small delay between characters

    def _get_recent_followers(self, count):
        """
        Get a list of recent followers.
        
        Args:
            count: Maximum number of followers to get
            
        Returns:
            List of usernames
        """
        try:
            # Navigate to followers page
            self.browser.get(URLS['followers'])
            sleep(3)
            
            followers = []
            scroll_count = 0
            max_scrolls = 10
            
            while len(followers) < count and scroll_count < max_scrolls:
                # Find follower elements
                user_cells = self.browser.find_elements(
                    By.XPATH,
                    USER_SELECTORS['user_cell']
                )
                
                for cell in user_cells:
                    try:
                        # Find the username link in the cell
                        links = cell.find_elements(
                            By.XPATH,
                            ".//a[contains(@href,'/') and not(contains(@href,'/status/'))]"
                        )
                        for link in links:
                            href = link.get_attribute('href')
                            if href and '/' in href:
                                username = href.rstrip('/').split('/')[-1]
                                if username and username not in followers:
                                    followers.append(username)
                                    if len(followers) >= count:
                                        break
                    except Exception:
                        continue
                
                if len(followers) >= count:
                    break
                
                # Scroll down
                self.browser.find_element(By.TAG_NAME, "body").send_keys(Keys.PAGE_DOWN)
                sleep(2)
                scroll_count += 1
            
            return followers[:count]
            
        except Exception as e:
            if self.logger:
                self.logger.error(f"Error getting followers: {e}")
            return []

    def get_stats(self):
        """
        Get statistics about the DM session.
        
        Returns:
            Dict with session statistics
        """
        remaining = self.rate_limiter.get_remaining('dm')
        return {
            'sent_this_session': self.num_sent,
            'sent_to': self.sent_to.copy(),
            **remaining
        }
