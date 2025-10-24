import math
from datetime import datetime, timedelta
from typing import List, Tuple
from collections import deque

class DGIMBucket:
    """Represents a bucket in DGIM algorithm"""
    
    def __init__(self, size: int, timestamp: datetime):
        self.size = size
        self.timestamp = timestamp
    
    def __repr__(self):
        return f"Bucket(size={self.size}, time={self.timestamp})"

class DGIM:
    """
    DGIM Algorithm for counting 1s in sliding window
    Used for detecting edit wars by counting reverts in time windows
    Space: O(log² W), Time: O(log W) per update
    """
    
    def __init__(self, window_size_minutes: int = 60):
        """
        Initialize DGIM algorithm
        
        Args:
            window_size_minutes: Size of sliding window in minutes
        """
        self.window_size = timedelta(minutes=window_size_minutes)
        self.buckets: List[DGIMBucket] = []
        self.current_time = datetime.now()
    
    def _remove_expired_buckets(self, current_time: datetime) -> None:
        """Remove buckets outside the sliding window"""
        cutoff_time = current_time - self.window_size
        
        # Remove buckets older than window
        while self.buckets and self.buckets[0].timestamp < cutoff_time:
            self.buckets.pop(0)
    
    def _merge_buckets(self) -> None:
        """Merge buckets to maintain DGIM invariant"""
        # Group buckets by size
        size_groups = {}
        for i, bucket in enumerate(self.buckets):
            size = bucket.size
            if size not in size_groups:
                size_groups[size] = []
            size_groups[size].append((i, bucket))
        
        # Check if any size has more than 2 buckets
        buckets_to_remove = []
        buckets_to_add = []
        
        for size, bucket_list in size_groups.items():
            if len(bucket_list) > 2:
                # Sort by timestamp (oldest first)
                bucket_list.sort(key=lambda x: x[1].timestamp)
                
                # Merge oldest two buckets
                oldest_idx, oldest_bucket = bucket_list[0]
                second_oldest_idx, second_oldest_bucket = bucket_list[1]
                
                # Create new bucket with double size and newer timestamp
                new_bucket = DGIMBucket(
                    size * 2, 
                    second_oldest_bucket.timestamp
                )
                
                buckets_to_remove.extend([oldest_idx, second_oldest_idx])
                buckets_to_add.append(new_bucket)
        
        # Remove old buckets (in reverse order to maintain indices)
        for idx in sorted(buckets_to_remove, reverse=True):
            self.buckets.pop(idx)
        
        # Add new merged buckets
        self.buckets.extend(buckets_to_add)
        
        # Sort buckets by timestamp
        self.buckets.sort(key=lambda b: b.timestamp)
    
    def add(self, value: int, timestamp: datetime = None) -> None:
        """
        Add a value to the stream
        
        Args:
            value: 1 for revert, 0 for normal edit
            timestamp: Time of the event (default: current time)
        """
        if timestamp is None:
            timestamp = datetime.now()
        
        self.current_time = timestamp
        
        # Remove expired buckets
        self._remove_expired_buckets(timestamp)
        
        # Only process 1s (reverts)
        if value == 1:
            # Add new bucket of size 1
            new_bucket = DGIMBucket(1, timestamp)
            self.buckets.append(new_bucket)
            
            # Merge buckets if necessary
            self._merge_buckets()
    
    def query(self, query_time: datetime = None) -> int:
        """
        Query the count of 1s in the current window
        
        Args:
            query_time: Time for the query (default: current time)
            
        Returns:
            Estimated count of 1s in the sliding window
        """
        if query_time is None:
            query_time = self.current_time
        
        # Remove expired buckets
        self._remove_expired_buckets(query_time)
        
        if not self.buckets:
            return 0
        
        # Sum all complete buckets
        total = 0
        for bucket in self.buckets[:-1]:  # All except the last
            total += bucket.size
        
        # For the last bucket, add half its size (DGIM approximation)
        if self.buckets:
            total += self.buckets[-1].size // 2
        
        return total
    
    def get_exact_count_in_window(self, events: List[Tuple[int, datetime]], 
                                  query_time: datetime = None) -> int:
        """
        Calculate exact count for comparison (for testing)
        
        Args:
            events: List of (value, timestamp) tuples
            query_time: Time for the query
            
        Returns:
            Exact count of 1s in the window
        """
        if query_time is None:
            query_time = self.current_time
        
        cutoff_time = query_time - self.window_size
        
        count = 0
        for value, timestamp in events:
            if cutoff_time <= timestamp <= query_time and value == 1:
                count += 1
        
        return count
    
    def get_stats(self) -> dict:
        """Get DGIM algorithm statistics"""
        bucket_sizes = [b.size for b in self.buckets]
        return {
            "window_size_minutes": self.window_size.total_seconds() / 60,
            "bucket_count": len(self.buckets),
            "bucket_sizes": bucket_sizes,
            "total_buckets_size": sum(bucket_sizes),
            "estimated_count": self.query(),
            "oldest_bucket_time": self.buckets[0].timestamp if self.buckets else None,
            "newest_bucket_time": self.buckets[-1].timestamp if self.buckets else None
        }
