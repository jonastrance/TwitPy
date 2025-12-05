"""Centralized XPath selectors for Twitter's DOM elements"""

# Tweet-related selectors
TWEET_SELECTORS = {
    # Main tweet container
    'tweet_article': "//article[@data-testid='tweet']",
    
    # Like button states
    'like_button': ".//button[@data-testid='like']",
    'unlike_button': ".//button[@data-testid='unlike']",
    
    # Retweet button states
    'retweet_button': ".//button[@data-testid='retweet']",
    'unretweet_button': ".//button[@data-testid='unretweet']",
    
    # Retweet confirmation menu
    'retweet_confirm': "//div[@data-testid='retweetConfirm']",
    'quote_tweet_option': "//a[@href='/compose/tweet']",
    
    # Tweet text content
    'tweet_text': ".//div[@data-testid='tweetText']",
    
    # Tweet author
    'tweet_author': ".//div[@data-testid='User-Name']//a",
}

# User-related selectors
USER_SELECTORS = {
    # User cell in lists (followers, following, recommendations)
    'user_cell': "//div[@data-testid='UserCell']",
    
    # Follow button states
    'follow_button': ".//span[contains(text(),'Follow')]",
    'following_button': ".//span[contains(text(),'Following')]",
    
    # Unfollow confirmation
    'unfollow_confirm': "//div[@data-testid='confirmationSheetConfirm']//span[contains(text(),'Unfollow')]",
    
    # Profile elements
    'profile_header': "//div[@data-testid='UserProfileHeader_Items']",
    'followers_link': "//a[contains(@href,'/followers')]",
    'following_link': "//a[contains(@href,'/following')]",
}

# DM-related selectors
DM_SELECTORS = {
    # Message button on profile
    'message_button': "//div[@data-testid='sendDMFromProfile']",
    'message_button_alt': "//a[@href='/messages/compose']",
    
    # DM compose area
    'dm_input': "//div[@data-testid='dmComposerTextInput']",
    'dm_input_alt': "//div[@role='textbox'][@data-testid='dmComposerTextInput']",
    
    # Send button
    'dm_send_button': "//button[@data-testid='dmComposerSendButton']",
    'dm_send_button_alt': "//div[@data-testid='sendButton']",
    
    # DM conversation list
    'dm_conversation': "//div[@data-testid='conversation']",
    
    # New message search
    'dm_search_input': "//input[@data-testid='searchPeople']",
    'dm_search_result': "//div[@data-testid='TypeaheadUser']",
}

# Search-related selectors
SEARCH_SELECTORS = {
    # Search input
    'search_input': "//input[@data-testid='SearchBox_Search_Input']",
    
    # Search tabs
    'tab_latest': "//a[contains(@href,'f=live')]",
    'tab_people': "//a[contains(@href,'f=user')]",
    'tab_photos': "//a[contains(@href,'f=image')]",
    'tab_videos': "//a[contains(@href,'f=video')]",
}

# Navigation selectors
NAV_SELECTORS = {
    # Main navigation
    'home_link': "//a[@data-testid='AppTabBar_Home_Link']",
    'explore_link': "//a[@data-testid='AppTabBar_Explore_Link']",
    'notifications_link': "//a[@data-testid='AppTabBar_Notifications_Link']",
    'messages_link': "//a[@data-testid='AppTabBar_DirectMessage_Link']",
    'profile_link': "//a[@data-testid='AppTabBar_Profile_Link']",
}

# Common page elements
COMMON_SELECTORS = {
    # Scroll container
    'timeline': "//div[@data-testid='primaryColumn']",
    
    # Loading indicator
    'loading_spinner': "//div[@role='progressbar']",
    
    # Error states
    'error_message': "//div[@data-testid='error-detail']",
    'retry_button': "//div[@role='button'][contains(text(),'Retry')]",
}

# Twitter URLs
URLS = {
    'home': 'https://twitter.com/home',
    'explore': 'https://twitter.com/explore',
    'search': 'https://twitter.com/search',
    'messages': 'https://twitter.com/messages',
    'connect': 'https://twitter.com/i/connect_people',
    'notifications': 'https://twitter.com/notifications',
    'following': 'https://twitter.com/following',
    'followers': 'https://twitter.com/followers',
}


def get_search_url(query, search_type='top'):
    """
    Build a Twitter search URL.
    
    Args:
        query: Search query (hashtag or keyword)
        search_type: One of 'top', 'latest', 'people', 'photos', 'videos'
        
    Returns:
        Full search URL
    """
    import urllib.parse
    encoded_query = urllib.parse.quote(query)
    base_url = f"https://twitter.com/search?q={encoded_query}"
    
    type_params = {
        'top': '',
        'latest': '&f=live',
        'people': '&f=user',
        'photos': '&f=image',
        'videos': '&f=video',
    }
    
    return base_url + type_params.get(search_type, '')


def get_user_url(username):
    """Build a Twitter user profile URL"""
    return f"https://twitter.com/{username}"


def get_user_timeline_url(username):
    """Build a Twitter user timeline URL"""
    return f"https://twitter.com/{username}"


def get_messages_compose_url(username=None):
    """
    Build a Twitter DM compose URL.
    
    Args:
        username: Optional username to pre-fill recipient
        
    Returns:
        DM compose URL
    """
    if username:
        return f"https://twitter.com/messages/compose?recipient_id={username}"
    return "https://twitter.com/messages/compose"
