"""
Database configuration and connection management
"""

class DatabaseConfig:
    """MongoDB database configuration"""
    
    # MongoDB connection settings
    MONGODB_URI = "mongodb://localhost:27017/"
    DATABASE_NAME = "wikipedia_analysis"
    
    # Collection names
    COLLECTIONS = {
        'edits': 'edits',
        'users': 'users',
        'pages': 'pages',
        'alerts': 'alerts',
        'vandals': 'vandals',
        'edit_wars': 'edit_wars',
        'statistics': 'statistics'
    }
    
    # Vandalism detection thresholds
    VANDALISM_THRESHOLDS = {
        'AUTO_REVERT': 100,      # Auto-revert score
        'FLAG_FOR_REVIEW': 70,   # Flag for manual review
        'MONITOR': 50            # Monitor activity
    }
    
    # Edit war detection thresholds (reverts in time window)
    EDIT_WAR_THRESHOLDS = {
        'moderate': {'reverts': 3, 'minutes': 15},
        'high': {'reverts': 5, 'minutes': 60},
        'critical': {'reverts': 8, 'minutes': 60}
    }
    
    # Reputation scoring weights
    REPUTATION_WEIGHTS = {
        'volume': 20,        # Total edits (max 20 points)
        'quality': 30,       # Edit quality (max 30 points)
        'breadth': 20,       # Unique pages edited (max 20 points)
        'longevity': 15,     # Account age (max 15 points)
        'specialization': 15 # Topic expertise (max 15 points)
    }
    
    # Reputation tiers
    REPUTATION_TIERS = {
        'NEWCOMER': (0, 19),
        'ACTIVE': (20, 39),
        'REGULAR': (40, 59),
        'ESTABLISHED': (60, 74),
        'TRUSTED': (75, 89),
        'ELITE': (90, 100)
    }
    
    # Anomaly detection settings
    ANOMALY_SETTINGS = {
        'window_size': 100,
        'min_samples': 20,
        'z_score_moderate': 3.0,
        'z_score_high': 5.0,
        'z_score_critical': 10.0
    }
    
    @classmethod
    def get_collection_name(cls, collection_type: str) -> str:
        """Get collection name by type"""
        return cls.COLLECTIONS.get(collection_type, collection_type)
    
    @classmethod
    def get_reputation_tier(cls, score: int) -> str:
        """Get reputation tier based on score"""
        for tier, (min_score, max_score) in cls.REPUTATION_TIERS.items():
            if min_score <= score <= max_score:
                return tier
        return 'NEWCOMER'
