"""
Contributor Reputation Service using Flajolet-Martin Algorithm
5-component scoring system with tier classification
"""

from algorithms.flajolet_martin import FlajoletMartin
from config.database_config import DatabaseConfig
from pymongo import MongoClient
from datetime import datetime, timedelta
from typing import Dict, List
from collections import defaultdict

class ContributorReputation:
    """
    Calculate contributor reputation using multiple factors
    Components:
    - Volume (20 pts): Total number of edits
    - Quality (30 pts): Edit quality (reverts, vandalism)
    - Breadth (20 pts): Unique pages edited (Flajolet-Martin)
    - Longevity (15 pts): Account age
    - Specialization (15 pts): Topic expertise
    """
    
    def __init__(self, db_client: MongoClient = None):
        """Initialize reputation calculator"""
        self.db = db_client[DatabaseConfig.DATABASE_NAME] if db_client else None
        
        # Flajolet-Martin estimators per user (user_id -> FM)
        self.user_breadth = defaultdict(lambda: FlajoletMartin(hash_functions=16))
        
        # User edit tracking
        self.user_edits = defaultdict(lambda: {
            'total_edits': 0,
            'reverted_edits': 0,
            'vandalism_edits': 0,
            'first_edit': None,
            'categories': defaultdict(int)
        })
        
        # Weights
        self.weights = DatabaseConfig.REPUTATION_WEIGHTS
        self.tiers = DatabaseConfig.REPUTATION_TIERS
    
    def add_edit(self, user_id: int, username: str, page_title: str, 
                 category: str = "General", is_reverted: bool = False, 
                 is_vandalism: bool = False, timestamp: datetime = None):
        """
        Record an edit for reputation calculation
        
        Args:
            user_id: User identifier
            username: Username
            page_title: Page being edited
            category: Page category
            is_reverted: Was this edit reverted?
            is_vandalism: Was this flagged as vandalism?
            timestamp: Edit timestamp
        """
        if timestamp is None:
            timestamp = datetime.now()
        
        # Track volume
        self.user_edits[user_id]['total_edits'] += 1
        
        # Track quality
        if is_reverted:
            self.user_edits[user_id]['reverted_edits'] += 1
        if is_vandalism:
            self.user_edits[user_id]['vandalism_edits'] += 1
        
        # Track first edit for longevity
        if self.user_edits[user_id]['first_edit'] is None:
            self.user_edits[user_id]['first_edit'] = timestamp
        
        # Track breadth using Flajolet-Martin
        self.user_breadth[user_id].add(page_title)
        
        # Track specialization
        self.user_edits[user_id]['categories'][category] += 1
    
    def calculate_reputation(self, user_id: int) -> Dict:
        """
        Calculate complete reputation score for a user
        
        Args:
            user_id: User to calculate reputation for
            
        Returns:
            Reputation analysis with score and tier
        """
        user_data = self.user_edits.get(user_id)
        
        if not user_data or user_data['total_edits'] == 0:
            return {
                'user_id': user_id,
                'reputation_score': 0,
                'reputation_tier': 'NEWCOMER',
                'components': {},
                'is_trusted': False
            }
        
        # Calculate each component
        volume_score = self._calculate_volume_score(user_data)
        quality_score = self._calculate_quality_score(user_data)
        breadth_score = self._calculate_breadth_score(user_id)
        longevity_score = self._calculate_longevity_score(user_data)
        specialization_score = self._calculate_specialization_score(user_data)
        
        # Total score
        total_score = (
            volume_score +
            quality_score +
            breadth_score +
            longevity_score +
            specialization_score
        )
        
        # Determine tier
        tier = DatabaseConfig.get_reputation_tier(int(total_score))
        
        # Is trusted?
        is_trusted = total_score >= 75
        
        result = {
            'user_id': user_id,
            'reputation_score': round(total_score, 2),
            'reputation_tier': tier,
            'is_trusted': is_trusted,
            'components': {
                'volume': round(volume_score, 2),
                'quality': round(quality_score, 2),
                'breadth': round(breadth_score, 2),
                'longevity': round(longevity_score, 2),
                'specialization': round(specialization_score, 2)
            },
            'statistics': {
                'total_edits': user_data['total_edits'],
                'reverted_edits': user_data['reverted_edits'],
                'vandalism_edits': user_data['vandalism_edits'],
                'unique_pages_estimate': self.user_breadth[user_id].estimate(),
                'account_age_days': self._get_account_age_days(user_data),
                'top_categories': self._get_top_categories(user_data, top_n=3)
            },
            'timestamp': datetime.now()
        }
        
        # Update database
        if self.db is not None:
            self._update_user_reputation(user_id, result)
        
        return result
    
    def _calculate_volume_score(self, user_data: Dict) -> float:
        """Calculate volume score (max 20 points)"""
        total_edits = user_data['total_edits']
        
        # Logarithmic scale
        if total_edits == 0:
            return 0
        
        # 1 edit = 5 pts, 10 edits = 10 pts, 100 edits = 15 pts, 1000+ = 20 pts
        import math
        score = min(20, 5 * math.log10(total_edits + 1) + 5)
        
        return score
    
    def _calculate_quality_score(self, user_data: Dict) -> float:
        """Calculate quality score (max 30 points)"""
        total_edits = user_data['total_edits']
        reverted = user_data['reverted_edits']
        vandalism = user_data['vandalism_edits']
        
        if total_edits == 0:
            return 0
        
        # Start with full points
        score = 30.0
        
        # Penalize reverted edits
        revert_rate = reverted / total_edits
        score -= revert_rate * 15  # Lose up to 15 points
        
        # Heavily penalize vandalism
        vandalism_rate = vandalism / total_edits
        score -= vandalism_rate * 20  # Lose up to 20 points
        
        return max(0, score)
    
    def _calculate_breadth_score(self, user_id: int) -> float:
        """Calculate breadth score using Flajolet-Martin (max 20 points)"""
        fm = self.user_breadth.get(user_id)
        
        if not fm:
            return 0
        
        unique_pages = fm.estimate()
        
        # Logarithmic scale
        # 1 page = 5 pts, 10 pages = 12 pts, 50 pages = 17 pts, 100+ = 20 pts
        import math
        score = min(20, 5 * math.log10(unique_pages + 1) + 2)
        
        return score
    
    def _calculate_longevity_score(self, user_data: Dict) -> float:
        """Calculate longevity score (max 15 points)"""
        first_edit = user_data.get('first_edit')
        
        if not first_edit:
            return 0
        
        age_days = (datetime.now() - first_edit).days
        
        # Linear scale
        # 1 month = 5 pts, 6 months = 10 pts, 1 year+ = 15 pts
        score = min(15, (age_days / 365) * 15)
        
        return score
    
    def _calculate_specialization_score(self, user_data: Dict) -> float:
        """Calculate specialization score (max 15 points)"""
        categories = user_data['categories']
        
        if not categories:
            return 0
        
        total_edits = sum(categories.values())
        
        if total_edits == 0:
            return 0
        
        # Calculate concentration (Herfindahl index)
        concentration = sum((count / total_edits) ** 2 for count in categories.values())
        
        # Higher concentration = more specialized
        # Also reward having edits in multiple categories
        category_count = len(categories)
        
        specialization = concentration * 10  # Up to 10 points for concentration
        diversity = min(5, category_count)   # Up to 5 points for diversity
        
        return specialization + diversity
    
    def _get_account_age_days(self, user_data: Dict) -> int:
        """Get account age in days"""
        first_edit = user_data.get('first_edit')
        if not first_edit:
            return 0
        return (datetime.now() - first_edit).days
    
    def _get_top_categories(self, user_data: Dict, top_n: int = 3) -> List[tuple]:
        """Get top N categories by edit count"""
        categories = user_data['categories']
        sorted_cats = sorted(categories.items(), key=lambda x: x[1], reverse=True)
        return sorted_cats[:top_n]
    
    def _update_user_reputation(self, user_id: int, reputation_data: Dict):
        """Update user reputation in database"""
        try:
            self.db.users.update_one(
                {"user_id": user_id},
                {
                    "$set": {
                        "reputation_score": reputation_data['reputation_score'],
                        "reputation_tier": reputation_data['reputation_tier'],
                        "is_trusted": reputation_data['is_trusted'],
                        "total_edits": reputation_data['statistics']['total_edits'],
                        "last_updated": datetime.now()
                    }
                },
                upsert=True
            )
        except Exception as e:
            print(f"❌ Failed to update user reputation: {e}")
    
    def get_leaderboard(self, limit: int = 10) -> List[Dict]:
        """Get top contributors by reputation"""
        leaderboard = []
        
        for user_id in self.user_edits.keys():
            reputation = self.calculate_reputation(user_id)
            leaderboard.append(reputation)
        
        # Sort by reputation score
        leaderboard.sort(key=lambda x: x['reputation_score'], reverse=True)
        
        return leaderboard[:limit]
    
    def get_statistics(self) -> Dict:
        """Get reputation system statistics"""
        total_users = len(self.user_edits)
        
        # Calculate tier distribution
        tier_distribution = defaultdict(int)
        for user_id in self.user_edits.keys():
            reputation = self.calculate_reputation(user_id)
            tier_distribution[reputation['reputation_tier']] += 1
        
        stats = {
            "total_users": total_users,
            "tier_distribution": dict(tier_distribution),
            "weights": self.weights,
            "tiers": self.tiers
        }
        
        if self.db is not None:
            stats["trusted_users"] = self.db.users.count_documents({"is_trusted": True})
        
        return stats
