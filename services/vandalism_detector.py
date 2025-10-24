"""
Vandalism Detection Service using Bloom Filter
Multi-factor risk scoring system
"""

from algorithms.bloom_filter import BloomFilter
from config.database_config import DatabaseConfig
from pymongo import MongoClient
from datetime import datetime
from typing import Dict, Optional

class VandalismDetector:
    """
    Detect vandalism using Bloom Filter and multi-factor risk scoring
    Risk Factors:
    - Known vandal (+40 points)
    - Anonymous user (+30 points)
    - Large deletion (+25 points)
    - Suspicious keywords (+20 points)
    - New account (+15 points)
    - High edit frequency (+10 points)
    """
    
    def __init__(self, db_client: MongoClient = None):
        """Initialize vandalism detector"""
        self.db = db_client[DatabaseConfig.DATABASE_NAME] if db_client else None
        
        # Initialize Bloom Filter for known vandals
        self.bloom_filter = BloomFilter(expected_items=10000, false_positive_rate=0.001)
        
        # Load known vandals from database
        self._load_known_vandals()
        
        # Suspicious keywords
        self.suspicious_keywords = [
            'spam', 'viagra', 'casino', 'porn', 'hack', 'delete', 'remove',
            'vandal', 'troll', 'idiot', 'stupid', 'sucks', 'http://', 'www.'
        ]
        
        # Thresholds
        self.thresholds = DatabaseConfig.VANDALISM_THRESHOLDS
    
    def _load_known_vandals(self):
        """Load known vandals into Bloom Filter"""
        if self.db is None:
            return
        
        vandals = self.db.vandals.find({})
        count = 0
        
        for vandal in vandals:
            self.bloom_filter.add(vandal['username'])
            count += 1
        
        print(f"✅ Loaded {count} known vandals into Bloom Filter")
    
    def add_vandal(self, username: str, reason: str = ""):
        """Add a vandal to the blacklist"""
        # Skip if username is None or empty
        if not username or username is None:
            print(f"⚠️ Cannot add vandal: Invalid username")
            return
            
        self.bloom_filter.add(username)
        
        if self.db is not None:
            try:
                self.db.vandals.insert_one({
                    "username": username,
                    "added_date": datetime.now(),
                    "reason": reason
                })
                print(f"✅ Added vandal: {username}")
            except Exception as e:
                print(f"⚠️ Vandal may already exist: {username}")
    
    def is_known_vandal(self, username: str) -> bool:
        """Check if user is a known vandal (using Bloom Filter)"""
        return self.bloom_filter.check(username)
    
    def calculate_risk_score(self, edit_data: Dict) -> Dict:
        """
        Calculate vandalism risk score for an edit
        
        Args:
            edit_data: Dictionary containing edit information
            
        Returns:
            Dictionary with risk score and analysis
        """
        score = 0
        risk_factors = []
        
        username = edit_data.get('user', {}).get('name', '')
        is_anonymous = edit_data.get('user', {}).get('is_anonymous', False)
        is_bot = edit_data.get('user', {}).get('is_bot', False)
        bytes_changed = edit_data.get('bytes_changed', 0)
        comment = edit_data.get('comment', '').lower()
        user_id = edit_data.get('user', {}).get('id', 0)
        
        # Factor 1: Known vandal (+40 points)
        if self.is_known_vandal(username):
            score += 40
            risk_factors.append("Known vandal (Bloom Filter)")
        
        # Factor 2: Anonymous user (+30 points)
        if is_anonymous:
            score += 30
            risk_factors.append("Anonymous IP address")
        
        # Factor 3: Large deletion (+25 points)
        if bytes_changed < -500:
            score += 25
            risk_factors.append(f"Large deletion ({bytes_changed} bytes)")
        elif bytes_changed < -200:
            score += 15
            risk_factors.append(f"Moderate deletion ({bytes_changed} bytes)")
        
        # Factor 4: Suspicious keywords (+20 points)
        suspicious_found = [kw for kw in self.suspicious_keywords if kw in comment]
        if suspicious_found:
            score += 20
            risk_factors.append(f"Suspicious keywords: {', '.join(suspicious_found[:3])}")
        
        # Factor 5: New account (+15 points)
        if user_id < 1000 and not is_bot:  # Low user ID suggests new account
            score += 15
            risk_factors.append("New user account")
        
        # Factor 6: Empty or very short comment (+10 points)
        if len(comment) < 5 and not is_bot:
            score += 10
            risk_factors.append("No edit summary provided")
        
        # Factor 7: Reverted edit type (+30 points)
        if edit_data.get('edit_type') == 'revert':
            score += 30
            risk_factors.append("Edit was reverted")
        
        # Determine action
        action = self._determine_action(score)
        
        return {
            'vandalism_score': min(score, 100),  # Cap at 100
            'risk_factors': risk_factors,
            'action': action,
            'is_vandalism': score >= self.thresholds['MONITOR'],
            'severity': self._get_severity(score),
            'timestamp': datetime.now()
        }
    
    def _determine_action(self, score: int) -> str:
        """Determine recommended action based on score"""
        if score >= self.thresholds['AUTO_REVERT']:
            return "AUTO_REVERT"
        elif score >= self.thresholds['FLAG_FOR_REVIEW']:
            return "FLAG_FOR_REVIEW"
        elif score >= self.thresholds['MONITOR']:
            return "MONITOR"
        else:
            return "ALLOW"
    
    def _get_severity(self, score: int) -> str:
        """Get severity level based on score"""
        if score >= self.thresholds['AUTO_REVERT']:
            return "CRITICAL"
        elif score >= self.thresholds['FLAG_FOR_REVIEW']:
            return "HIGH"
        elif score >= self.thresholds['MONITOR']:
            return "MODERATE"
        else:
            return "LOW"
    
    def analyze_edit(self, edit_data: Dict) -> Dict:
        """
        Analyze an edit for vandalism
        
        Args:
            edit_data: Edit information
            
        Returns:
            Complete analysis with recommendations
        """
        analysis = self.calculate_risk_score(edit_data)
        
        # Store in database if vandalism detected
        if self.db is not None and analysis['is_vandalism']:
            self._create_alert(edit_data, analysis)
        
        return analysis
    
    def _create_alert(self, edit_data: Dict, analysis: Dict):
        """Create vandalism alert in database"""
        username = edit_data.get('user', {}).get('name')
        
        # Skip if username is None
        if username is None:
            username = edit_data.get('user', {}).get('id', 'anonymous')
        
        alert = {
            "alert_type": "VANDALISM",
            "severity": analysis['severity'],
            "page_id": edit_data.get('page_id'),
            "page_title": edit_data.get('page_title'),
            "user": username,
            "timestamp": datetime.now(),
            "details": {
                "vandalism_score": analysis['vandalism_score'],
                "risk_factors": analysis['risk_factors'],
                "recommended_action": analysis['action'],
                "edit_comment": edit_data.get('comment', ''),
                "bytes_changed": edit_data.get('bytes_changed', 0)
            },
            "status": "OPEN"
        }
        
        try:
            self.db.alerts.insert_one(alert)
        except Exception as e:
            print(f"❌ Failed to create alert: {e}")
    
    def get_statistics(self) -> Dict:
        """Get vandalism detection statistics"""
        bloom_stats = self.bloom_filter.get_stats()
        
        stats = {
            "bloom_filter": bloom_stats,
            "thresholds": self.thresholds,
            "total_known_vandals": bloom_stats['items_added']
        }
        
        if self.db is not None:
            stats["total_alerts"] = self.db.alerts.count_documents({"alert_type": "VANDALISM"})
            stats["open_alerts"] = self.db.alerts.count_documents({
                "alert_type": "VANDALISM",
                "status": "OPEN"
            })
        
        return stats
