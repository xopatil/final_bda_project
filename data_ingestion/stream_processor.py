"""
Stream Processor for real-time Wikipedia edit analysis
Coordinates all detection services
"""

from pymongo import MongoClient
from datetime import datetime
from typing import Dict, Optional
from config.database_config import DatabaseConfig
from services.vandalism_detector import VandalismDetector
from services.edit_war_detector import EditWarDetector
from services.contributor_reputation import ContributorReputation
from algorithms.anomaly_detector import ZScoreAnomalyDetector
from collections import defaultdict

class StreamProcessor:
    """
    Real-time stream processor for Wikipedia edits
    Integrates all 4 algorithms and detection services
    """
    
    def __init__(self, db_client: MongoClient = None):
        """Initialize stream processor with all services"""
        self.db_client = db_client
        self.db = db_client[DatabaseConfig.DATABASE_NAME] if db_client is not None else None
        
        # Initialize all detection services
        self.vandalism_detector = VandalismDetector(db_client)
        self.edit_war_detector = EditWarDetector(db_client)
        self.reputation_system = ContributorReputation(db_client)
        
        # Initialize anomaly detectors per page
        self.anomaly_detectors = defaultdict(
            lambda: ZScoreAnomalyDetector(
                window_size=DatabaseConfig.ANOMALY_SETTINGS['window_size'],
                min_samples=DatabaseConfig.ANOMALY_SETTINGS['min_samples']
            )
        )
        
        # Statistics
        self.stats = {
            'total_edits_processed': 0,
            'vandalism_detected': 0,
            'edit_wars_detected': 0,
            'anomalies_detected': 0,
            'start_time': datetime.now()
        }
        
        print("✅ Stream Processor initialized with all services")
    
    def process_edit(self, edit_data: Dict) -> Dict:
        """
        Process a single edit through all detection systems
        
        Args:
            edit_data: Standardized edit data
            
        Returns:
            Complete analysis results
        """
        results = {
            'edit_id': edit_data.get('edit_id'),
            'page_title': edit_data.get('page_title'),
            'user': edit_data.get('user', {}).get('name'),
            'timestamp': edit_data.get('timestamp'),
            'analyses': {}
        }
        
        # 1. Vandalism Detection (Bloom Filter)
        vandalism_analysis = self.vandalism_detector.analyze_edit(edit_data)
        results['analyses']['vandalism'] = vandalism_analysis
        
        if vandalism_analysis['is_vandalism']:
            self.stats['vandalism_detected'] += 1
        
        # 2. Edit War Detection (DGIM)
        page_id = edit_data.get('page_id', 0)
        is_revert = edit_data.get('reverted', False) or edit_data.get('edit_type') == 'revert'
        
        self.edit_war_detector.add_edit(
            page_id, 
            is_revert, 
            edit_data.get('timestamp')
        )
        
        edit_war_analysis = self.edit_war_detector.check_edit_war(page_id)
        results['analyses']['edit_war'] = edit_war_analysis
        
        if edit_war_analysis['is_edit_war']:
            self.stats['edit_wars_detected'] += 1
        
        # 3. Contributor Reputation (Flajolet-Martin)
        user_id = edit_data.get('user', {}).get('id', 0)
        username = edit_data.get('user', {}).get('name', 'Unknown')
        page_title = edit_data.get('page_title', 'Unknown')
        
        self.reputation_system.add_edit(
            user_id=user_id,
            username=username,
            page_title=page_title,
            category=self._guess_category(page_title),
            is_reverted=is_revert,
            is_vandalism=vandalism_analysis['is_vandalism'],
            timestamp=edit_data.get('timestamp')
        )
        
        reputation_analysis = self.reputation_system.calculate_reputation(user_id)
        results['analyses']['reputation'] = reputation_analysis
        
        # 4. Anomaly Detection (Z-Score)
        # Track edits per page for anomaly detection
        anomaly_detector = self.anomaly_detectors[page_id]
        
        # For simplicity, we'll detect based on edit frequency
        # In production, you'd track actual metrics
        anomaly_analysis = anomaly_detector.detect_anomaly(
            value=1.0,  # Each edit counts as 1
            timestamp=edit_data.get('timestamp')
        )
        
        results['analyses']['anomaly'] = anomaly_analysis
        
        if anomaly_analysis['is_anomaly']:
            self.stats['anomalies_detected'] += 1
            self._create_anomaly_alert(page_id, page_title, anomaly_analysis)
        
        # Store edit in database
        if self.db is not None:
            self._store_edit(edit_data, results)
        
        # Update statistics
        self.stats['total_edits_processed'] += 1
        
        return results
    
    def _guess_category(self, page_title: str) -> str:
        """Guess page category from title"""
        title_lower = page_title.lower()
        
        if any(word in title_lower for word in ['python', 'programming', 'computer', 'software', 'algorithm']):
            return 'Technology'
        elif any(word in title_lower for word in ['climate', 'environment', 'biology', 'physics', 'chemistry']):
            return 'Science'
        elif any(word in title_lower for word in ['war', 'president', 'government', 'politics', 'election']):
            return 'Politics'
        elif any(word in title_lower for word in ['actor', 'film', 'music', 'art', 'culture']):
            return 'Arts'
        else:
            return 'General'
    
    def _create_anomaly_alert(self, page_id: int, page_title: str, anomaly_analysis: Dict):
        """Create anomaly alert in database"""
        if self.db is None:
            return
        
        alert = {
            "alert_type": "ANOMALY",
            "severity": anomaly_analysis['severity'].upper(),
            "page_id": page_id,
            "page_title": page_title,
            "timestamp": datetime.now(),
            "details": {
                "z_score": anomaly_analysis['z_score'],
                "value": anomaly_analysis['value'],
                "baseline_mean": anomaly_analysis['baseline_mean'],
                "baseline_std": anomaly_analysis['baseline_std']
            },
            "status": "OPEN"
        }
        
        try:
            self.db.alerts.insert_one(alert)
        except Exception as e:
            print(f"❌ Failed to create anomaly alert: {e}")
    
    def _store_edit(self, edit_data: Dict, analysis_results: Dict):
        """Store edit and analysis in database"""
        try:
            # Prepare edit document
            edit_doc = {
                **edit_data,
                'vandalism_score': analysis_results['analyses']['vandalism'].get('vandalism_score', 0),
                'is_vandalism': analysis_results['analyses']['vandalism'].get('is_vandalism', False),
                'edit_war_detected': analysis_results['analyses']['edit_war'].get('is_edit_war', False),
                'anomaly_detected': analysis_results['analyses']['anomaly'].get('is_anomaly', False),
                'processed_at': datetime.now()
            }
            
            self.db.edits.insert_one(edit_doc)
            
            # Update page statistics
            self.db.pages.update_one(
                {"page_id": edit_data['page_id']},
                {
                    "$inc": {"total_edits": 1},
                    "$set": {"title": edit_data['page_title']}
                },
                upsert=True
            )
            
        except Exception as e:
            print(f"❌ Failed to store edit: {e}")
    
    def get_statistics(self) -> Dict:
        """Get comprehensive processing statistics"""
        runtime = (datetime.now() - self.stats['start_time']).total_seconds()
        
        stats = {
            **self.stats,
            'runtime_seconds': runtime,
            'edits_per_second': self.stats['total_edits_processed'] / max(runtime, 1),
            'vandalism_rate': self.stats['vandalism_detected'] / max(self.stats['total_edits_processed'], 1),
            'edit_war_rate': self.stats['edit_wars_detected'] / max(self.stats['total_edits_processed'], 1),
            'anomaly_rate': self.stats['anomalies_detected'] / max(self.stats['total_edits_processed'], 1),
            'service_stats': {
                'vandalism_detector': self.vandalism_detector.get_statistics(),
                'edit_war_detector': self.edit_war_detector.get_statistics(),
                'reputation_system': self.reputation_system.get_statistics()
            }
        }
        
        return stats
    
    def process_batch(self, edits: list) -> list:
        """
        Process a batch of edits
        
        Args:
            edits: List of edit data
            
        Returns:
            List of analysis results
        """
        results = []
        
        for edit in edits:
            try:
                result = self.process_edit(edit)
                results.append(result)
            except Exception as e:
                print(f"❌ Error processing edit {edit.get('edit_id')}: {e}")
        
        return results
    
    def reset_statistics(self):
        """Reset processing statistics"""
        self.stats = {
            'total_edits_processed': 0,
            'vandalism_detected': 0,
            'edit_wars_detected': 0,
            'anomalies_detected': 0,
            'start_time': datetime.now()
        }
