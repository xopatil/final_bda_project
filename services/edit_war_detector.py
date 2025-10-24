"""
Edit War Detection Service using DGIM Algorithm
Detects conflicts by counting reverts in sliding time windows
"""

from algorithms.dgim import DGIM
from config.database_config import DatabaseConfig
from pymongo import MongoClient
from datetime import datetime, timedelta
from typing import Dict, List
from collections import defaultdict

class EditWarDetector:
    """
    Detect edit wars using DGIM algorithm
    Tracks reverts per page in sliding time windows
    """
    
    def __init__(self, db_client: MongoClient = None):
        """Initialize edit war detector"""
        self.db = db_client[DatabaseConfig.DATABASE_NAME] if db_client else None
        
        # DGIM instances per page (page_id -> DGIM)
        self.page_dgim = defaultdict(lambda: DGIM(window_size_minutes=60))
        
        # Thresholds
        self.thresholds = DatabaseConfig.EDIT_WAR_THRESHOLDS
    
    def add_edit(self, page_id: int, is_revert: bool, timestamp: datetime = None):
        """
        Add an edit to the tracker
        
        Args:
            page_id: Page identifier
            is_revert: Whether this edit is a revert
            timestamp: Time of edit
        """
        if timestamp is None:
            timestamp = datetime.now()
        
        # Add to DGIM (1 for revert, 0 for normal edit)
        value = 1 if is_revert else 0
        self.page_dgim[page_id].add(value, timestamp)
    
    def check_edit_war(self, page_id: int) -> Dict:
        """
        Check if a page is experiencing an edit war
        
        Args:
            page_id: Page to check
            
        Returns:
            Edit war analysis
        """
        dgim = self.page_dgim.get(page_id)
        
        if not dgim:
            return {
                "is_edit_war": False,
                "severity": "NONE",
                "revert_count": 0,
                "recommendation": "No activity"
            }
        
        # Get revert count from DGIM
        revert_count = dgim.query()
        
        # Determine severity
        severity = "NONE"
        recommendation = "Monitor"
        is_edit_war = False
        
        if revert_count >= self.thresholds['critical']['reverts']:
            severity = "CRITICAL"
            recommendation = "Lock page immediately"
            is_edit_war = True
        elif revert_count >= self.thresholds['high']['reverts']:
            severity = "HIGH"
            recommendation = "Warn users and consider page protection"
            is_edit_war = True
        elif revert_count >= self.thresholds['moderate']['reverts']:
            severity = "MODERATE"
            recommendation = "Send warnings to involved users"
            is_edit_war = True
        
        result = {
            "is_edit_war": is_edit_war,
            "severity": severity,
            "revert_count": revert_count,
            "recommendation": recommendation,
            "dgim_stats": dgim.get_stats(),
            "timestamp": datetime.now()
        }
        
        # Create alert if edit war detected
        if self.db is not None and is_edit_war:
            self._create_edit_war_alert(page_id, result)
        
        return result
    
    def _create_edit_war_alert(self, page_id: int, analysis: Dict):
        """Create edit war alert in database"""
        # Get page info
        page_info = None
        if self.db is not None:
            page_info = self.db.pages.find_one({"page_id": page_id})
        
        alert = {
            "alert_type": "EDIT_WAR",
            "severity": analysis['severity'],
            "page_id": page_id,
            "page_title": page_info.get('title') if page_info else f"Page {page_id}",
            "timestamp": datetime.now(),
            "details": {
                "revert_count": analysis['revert_count'],
                "recommendation": analysis['recommendation'],
                "dgim_buckets": analysis['dgim_stats']['bucket_count'],
                "window_size_minutes": analysis['dgim_stats']['window_size_minutes']
            },
            "status": "OPEN"
        }
        
        try:
            self.db.alerts.insert_one(alert)
            
            # Update page status
            self.db.pages.update_one(
                {"page_id": page_id},
                {"$set": {"current_status": "edit_war"}}
            )
        except Exception as e:
            print(f"❌ Failed to create edit war alert: {e}")
    
    def get_active_edit_wars(self) -> List[Dict]:
        """Get all pages currently experiencing edit wars"""
        active_wars = []
        
        for page_id, dgim in self.page_dgim.items():
            analysis = self.check_edit_war(page_id)
            if analysis['is_edit_war']:
                analysis['page_id'] = page_id
                active_wars.append(analysis)
        
        # Sort by severity
        severity_order = {'CRITICAL': 3, 'HIGH': 2, 'MODERATE': 1, 'NONE': 0}
        active_wars.sort(key=lambda x: severity_order.get(x['severity'], 0), reverse=True)
        
        return active_wars
    
    def get_page_history(self, page_id: int) -> Dict:
        """Get edit history for a page"""
        dgim = self.page_dgim.get(page_id)
        
        if not dgim:
            return {"error": "No data for this page"}
        
        return {
            "page_id": page_id,
            "current_revert_count": dgim.query(),
            "dgim_stats": dgim.get_stats(),
            "is_edit_war": self.check_edit_war(page_id)['is_edit_war']
        }
    
    def reset_page(self, page_id: int):
        """Reset tracking for a page"""
        if page_id in self.page_dgim:
            del self.page_dgim[page_id]
            
            if self.db is not None:
                self.db.pages.update_one(
                    {"page_id": page_id},
                    {"$set": {"current_status": "stable"}}
                )
    
    def get_statistics(self) -> Dict:
        """Get edit war detection statistics"""
        total_pages = len(self.page_dgim)
        active_wars = self.get_active_edit_wars()
        
        stats = {
            "total_pages_tracked": total_pages,
            "active_edit_wars": len(active_wars),
            "critical_wars": sum(1 for w in active_wars if w['severity'] == 'CRITICAL'),
            "high_wars": sum(1 for w in active_wars if w['severity'] == 'HIGH'),
            "moderate_wars": sum(1 for w in active_wars if w['severity'] == 'MODERATE'),
            "thresholds": self.thresholds
        }
        
        if self.db is not None:
            stats["total_alerts"] = self.db.alerts.count_documents({"alert_type": "EDIT_WAR"})
            stats["open_alerts"] = self.db.alerts.count_documents({
                "alert_type": "EDIT_WAR",
                "status": "OPEN"
            })
        
        return stats
