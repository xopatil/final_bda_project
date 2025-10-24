import math
from typing import List, Tuple, Dict, Optional
from datetime import datetime, timedelta
from collections import deque
import statistics

class ZScoreAnomalyDetector:
    """
    Z-Score based anomaly detection for edit activity
    Detects unusual spikes in edit patterns using statistical analysis
    Formula: z = (x - μ) / σ
    """
    
    def __init__(self, window_size: int = 100, min_samples: int = 20):
        """
        Initialize anomaly detector
        
        Args:
            window_size: Size of sliding window for baseline calculation
            min_samples: Minimum samples needed before detection starts
        """
        self.window_size = window_size
        self.min_samples = min_samples
        self.data_points = deque(maxlen=window_size)
        self.timestamps = deque(maxlen=window_size)
        
        # Thresholds for anomaly severity
        self.thresholds = {
            'moderate': 3.0,    # |z| > 3
            'high': 5.0,        # |z| > 5  
            'critical': 10.0    # |z| > 10
        }
        
        # Statistics cache
        self._mean_cache = None
        self._std_cache = None
        self._cache_valid = False
    
    def _calculate_statistics(self) -> Tuple[float, float]:
        """Calculate mean and standard deviation of current window"""
        if self._cache_valid and self._mean_cache is not None:
            return self._mean_cache, self._std_cache
        
        if len(self.data_points) < 2:
            return 0.0, 1.0
        
        mean = statistics.mean(self.data_points)
        
        # Use sample standard deviation (n-1)
        if len(self.data_points) > 1:
            std = statistics.stdev(self.data_points)
        else:
            std = 1.0
        
        # Avoid division by zero
        if std == 0:
            std = 1.0
        
        # Cache results
        self._mean_cache = mean
        self._std_cache = std
        self._cache_valid = True
        
        return mean, std
    
    def add_data_point(self, value: float, timestamp: datetime = None) -> None:
        """
        Add a new data point to the window
        
        Args:
            value: Edit count or activity metric
            timestamp: Time of measurement
        """
        if timestamp is None:
            timestamp = datetime.now()
        
        self.data_points.append(value)
        self.timestamps.append(timestamp)
        
        # Invalidate cache
        self._cache_valid = False
    
    def calculate_z_score(self, value: float) -> float:
        """
        Calculate z-score for a given value
        
        Args:
            value: Value to calculate z-score for
            
        Returns:
            Z-score of the value
        """
        if len(self.data_points) < self.min_samples:
            return 0.0
        
        mean, std = self._calculate_statistics()
        z_score = (value - mean) / std
        
        return z_score
    
    def detect_anomaly(self, value: float, timestamp: datetime = None) -> Dict:
        """
        Detect if a value is anomalous
        
        Args:
            value: Value to check for anomaly
            timestamp: Time of measurement
            
        Returns:
            Dictionary with anomaly detection results
        """
        z_score = self.calculate_z_score(value)
        abs_z_score = abs(z_score)
        
        # Determine severity
        severity = 'normal'
        if abs_z_score > self.thresholds['critical']:
            severity = 'critical'
        elif abs_z_score > self.thresholds['high']:
            severity = 'high'
        elif abs_z_score > self.thresholds['moderate']:
            severity = 'moderate'
        
        is_anomaly = severity != 'normal'
        
        # Calculate additional metrics
        mean, std = self._calculate_statistics()
        
        result = {
            'value': value,
            'z_score': z_score,
            'abs_z_score': abs_z_score,
            'is_anomaly': is_anomaly,
            'severity': severity,
            'timestamp': timestamp or datetime.now(),
            'baseline_mean': mean,
            'baseline_std': std,
            'samples_count': len(self.data_points),
            'threshold_moderate': self.thresholds['moderate'],
            'threshold_high': self.thresholds['high'],
            'threshold_critical': self.thresholds['critical']
        }
        
        # Add this point to the baseline (for future calculations)
        self.add_data_point(value, timestamp)
        
        return result
    
    def batch_detect(self, values: List[Tuple[float, datetime]]) -> List[Dict]:
        """
        Detect anomalies in a batch of values
        
        Args:
            values: List of (value, timestamp) tuples
            
        Returns:
            List of anomaly detection results
        """
        results = []
        
        for value, timestamp in values:
            result = self.detect_anomaly(value, timestamp)
            results.append(result)
        
        return results
    
    def get_baseline_stats(self) -> Dict:
        """Get current baseline statistics"""
        if len(self.data_points) < self.min_samples:
            return {
                'insufficient_data': True,
                'samples_needed': self.min_samples - len(self.data_points)
            }
        
        mean, std = self._calculate_statistics()
        
        return {
            'mean': mean,
            'std': std,
            'sample_count': len(self.data_points),
            'window_size': self.window_size,
            'min_value': min(self.data_points),
            'max_value': max(self.data_points),
            'median': statistics.median(self.data_points),
            'variance': std ** 2,
            'coefficient_of_variation': std / mean if mean != 0 else float('inf')
        }
    
    def update_thresholds(self, moderate: float = None, high: float = None, 
                         critical: float = None) -> None:
        """
        Update anomaly detection thresholds
        
        Args:
            moderate: New moderate threshold
            high: New high threshold  
            critical: New critical threshold
        """
        if moderate is not None:
            self.thresholds['moderate'] = moderate
        if high is not None:
            self.thresholds['high'] = high
        if critical is not None:
            self.thresholds['critical'] = critical
    
    def reset(self) -> None:
        """Reset the detector"""
        self.data_points.clear()
        self.timestamps.clear()
        self._cache_valid = False
        self._mean_cache = None
        self._std_cache = None
    
    def get_recent_anomalies(self, lookback_minutes: int = 60) -> List[Dict]:
        """
        Get recent anomalies within specified time window
        
        Args:
            lookback_minutes: How far back to look for anomalies
            
        Returns:
            List of recent anomalies
        """
        if not self.timestamps:
            return []
        
        cutoff_time = datetime.now() - timedelta(minutes=lookback_minutes)
        recent_anomalies = []
        
        for i, timestamp in enumerate(self.timestamps):
            if timestamp >= cutoff_time:
                value = self.data_points[i]
                z_score = self.calculate_z_score(value)
                abs_z_score = abs(z_score)
                
                if abs_z_score > self.thresholds['moderate']:
                    severity = 'critical' if abs_z_score > self.thresholds['critical'] else \
                              'high' if abs_z_score > self.thresholds['high'] else 'moderate'
                    
                    recent_anomalies.append({
                        'value': value,
                        'z_score': z_score,
                        'severity': severity,
                        'timestamp': timestamp
                    })
        
        return recent_anomalies
