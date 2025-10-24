"""
Wikipedia API Client for fetching real-time edit data
Uses MediaWiki Recent Changes API
"""

import requests
import time
from datetime import datetime
from typing import Dict, List, Optional, Generator
import random

class WikipediaClient:
    """
    Client for Wikipedia MediaWiki API
    Fetches recent changes and edit data
    """
    
    def __init__(self, language: str = 'en'):
        """
        Initialize Wikipedia API client
        
        Args:
            language: Wikipedia language code (default: 'en')
        """
        self.language = language
        self.base_url = f"https://{language}.wikipedia.org/w/api.php"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'WikipediaAnalysisSystem/1.0 (Educational Project)'
        })
    
    def fetch_recent_changes(self, limit: int = 50, 
                            rctype: str = 'edit|new',
                            namespace: int = 0) -> List[Dict]:
        """
        Fetch recent changes from Wikipedia
        
        Args:
            limit: Number of changes to fetch (max 500)
            rctype: Types of changes (edit, new, log)
            namespace: Namespace (0 = articles, 1 = talk, etc.)
            
        Returns:
            List of recent changes
        """
        params = {
            'action': 'query',
            'list': 'recentchanges',
            'rcprop': 'title|ids|sizes|flags|user|userid|timestamp|comment|tags',
            'rclimit': min(limit, 500),
            'rctype': rctype,
            'rcnamespace': namespace,
            'format': 'json'
        }
        
        try:
            response = self.session.get(self.base_url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            return data.get('query', {}).get('recentchanges', [])
        
        except requests.exceptions.RequestException as e:
            print(f"❌ API request failed: {e}")
            return []
    
    def fetch_page_info(self, page_id: int) -> Optional[Dict]:
        """
        Fetch information about a specific page
        
        Args:
            page_id: Wikipedia page ID
            
        Returns:
            Page information or None
        """
        params = {
            'action': 'query',
            'pageids': page_id,
            'prop': 'info|categories',
            'inprop': 'protection',
            'format': 'json'
        }
        
        try:
            response = self.session.get(self.base_url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            pages = data.get('query', {}).get('pages', {})
            return pages.get(str(page_id))
        
        except requests.exceptions.RequestException as e:
            print(f"❌ Failed to fetch page info: {e}")
            return None
    
    def fetch_user_info(self, username: str) -> Optional[Dict]:
        """
        Fetch information about a user
        
        Args:
            username: Wikipedia username
            
        Returns:
            User information or None
        """
        params = {
            'action': 'query',
            'list': 'users',
            'ususers': username,
            'usprop': 'editcount|registration|groups',
            'format': 'json'
        }
        
        try:
            response = self.session.get(self.base_url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            users = data.get('query', {}).get('users', [])
            return users[0] if users else None
        
        except requests.exceptions.RequestException as e:
            print(f"❌ Failed to fetch user info: {e}")
            return None
    
    def stream_recent_changes(self, interval: int = 5) -> Generator[List[Dict], None, None]:
        """
        Stream recent changes continuously
        
        Args:
            interval: Polling interval in seconds
            
        Yields:
            Batches of recent changes
        """
        last_timestamp = None
        
        while True:
            try:
                changes = self.fetch_recent_changes(limit=50)
                
                # Filter out changes we've already seen
                if last_timestamp:
                    changes = [c for c in changes 
                              if c.get('timestamp', '') > last_timestamp]
                
                if changes:
                    last_timestamp = max(c.get('timestamp', '') for c in changes)
                    yield changes
                
                time.sleep(interval)
            
            except KeyboardInterrupt:
                print("\n⏹️  Stopping stream...")
                break
            except Exception as e:
                print(f"❌ Stream error: {e}")
                time.sleep(interval)
    
    def parse_edit_data(self, raw_change: Dict) -> Dict:
        """
        Parse raw API change into standardized edit data
        
        Args:
            raw_change: Raw change from API
            
        Returns:
            Standardized edit data
        """
        # Determine edit type
        edit_type = 'major'
        if raw_change.get('minor'):
            edit_type = 'minor'
        if 'mw-revert' in raw_change.get('tags', []):
            edit_type = 'revert'
        
        # Calculate bytes changed
        old_len = raw_change.get('oldlen', 0)
        new_len = raw_change.get('newlen', 0)
        bytes_changed = new_len - old_len
        
        # Parse user data
        user_data = {
            'name': raw_change.get('user', 'Unknown'),
            'id': raw_change.get('userid', 0),
            'is_anonymous': raw_change.get('anon', False),
            'is_bot': raw_change.get('bot', False)
        }
        
        # Parse timestamp
        timestamp_str = raw_change.get('timestamp', '')
        try:
            timestamp = datetime.strptime(timestamp_str, '%Y-%m-%dT%H:%M:%SZ')
        except:
            timestamp = datetime.now()
        
        return {
            'edit_id': raw_change.get('rcid', 0),
            'page_id': raw_change.get('pageid', 0),
            'page_title': raw_change.get('title', 'Unknown'),
            'user': user_data,
            'timestamp': timestamp,
            'edit_type': edit_type,
            'bytes_changed': bytes_changed,
            'comment': raw_change.get('comment', ''),
            'reverted': edit_type == 'revert',
            'tags': raw_change.get('tags', []),
            'namespace': raw_change.get('ns', 0)
        }
    
    def generate_mock_edit(self) -> Dict:
        """
        Generate mock edit data for testing
        
        Returns:
            Mock edit data
        """
        page_titles = [
            "Python (programming language)",
            "Artificial intelligence",
            "Climate change",
            "Machine learning",
            "Wikipedia",
            "Quantum computing",
            "Blockchain",
            "Neural network"
        ]
        
        usernames = [
            "WikiExpert", "NewEditor", "BotAccount", "192.168.1.1",
            "ContributorPro", "EditMaster", "BadUser123", "HelpfulUser"
        ]
        
        comments = [
            "Fixed typo",
            "Added citation",
            "Updated information",
            "Reverted vandalism",
            "Spam link removal",
            "Grammar correction",
            "",
            "Blanking page"
        ]
        
        edit_types = ['major', 'major', 'major', 'minor', 'revert']
        
        user = random.choice(usernames)
        is_ip = user.replace('.', '').isdigit()
        
        return {
            'edit_id': random.randint(100000, 999999),
            'page_id': random.randint(1000, 9999),
            'page_title': random.choice(page_titles),
            'user': {
                'name': user,
                'id': 0 if is_ip else random.randint(1000, 99999),
                'is_anonymous': is_ip,
                'is_bot': 'Bot' in user
            },
            'timestamp': datetime.now(),
            'edit_type': random.choice(edit_types),
            'bytes_changed': random.randint(-500, 500),
            'comment': random.choice(comments),
            'reverted': random.choice([False, False, False, True]),
            'tags': [],
            'namespace': 0
        }
    
    def generate_mock_stream(self, count: int = 100, 
                            interval: float = 0.1) -> Generator[Dict, None, None]:
        """
        Generate mock edit stream for testing
        
        Args:
            count: Number of edits to generate
            interval: Delay between edits
            
        Yields:
            Mock edit data
        """
        for _ in range(count):
            yield self.generate_mock_edit()
            time.sleep(interval)
