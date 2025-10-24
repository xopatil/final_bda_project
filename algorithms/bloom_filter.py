import mmh3
import math
from bitarray import bitarray
from typing import Any

class BloomFilter:
    """
    Bloom Filter for fast O(1) lookup of known vandals
    Space-efficient probabilistic data structure
    """
    
    def __init__(self, expected_items: int = 10000, false_positive_rate: float = 0.001):
        """
        Initialize Bloom Filter
        
        Args:
            expected_items: Expected number of items to be added
            false_positive_rate: Desired false positive probability
        """
        self.expected_items = expected_items
        self.false_positive_rate = false_positive_rate
        
        # Calculate optimal bit array size
        self.bit_array_size = self._calculate_bit_array_size()
        
        # Calculate optimal number of hash functions
        self.hash_count = self._calculate_hash_count()
        
        # Initialize bit array
        self.bit_array = bitarray(self.bit_array_size)
        self.bit_array.setall(0)
        
        # Track number of items added
        self.items_added = 0
    
    def _calculate_bit_array_size(self) -> int:
        """Calculate optimal bit array size"""
        return int(-self.expected_items * math.log(self.false_positive_rate) / (math.log(2) ** 2))
    
    def _calculate_hash_count(self) -> int:
        """Calculate optimal number of hash functions"""
        return int(self.bit_array_size * math.log(2) / self.expected_items)
    
    def _get_hash_values(self, item: str) -> list:
        """Generate hash values for an item"""
        hash_values = []
        for i in range(self.hash_count):
            hash_val = mmh3.hash(item, i) % self.bit_array_size
            hash_values.append(hash_val)
        return hash_values
    
    def add(self, item: str) -> None:
        """
        Add an item to the Bloom filter
        
        Args:
            item: Item to add (username for vandal detection)
        """
        hash_values = self._get_hash_values(item)
        for hash_val in hash_values:
            self.bit_array[hash_val] = 1
        self.items_added += 1
    
    def check(self, item: str) -> bool:
        """
        Check if an item might be in the set
        
        Args:
            item: Item to check
            
        Returns:
            True if item might be in set, False if definitely not in set
        """
        hash_values = self._get_hash_values(item)
        for hash_val in hash_values:
            if self.bit_array[hash_val] == 0:
                return False
        return True
    
    def get_current_false_positive_rate(self) -> float:
        """Calculate current false positive rate"""
        if self.items_added == 0:
            return 0.0
        
        fraction_set = self.bit_array.count(1) / self.bit_array_size
        return fraction_set ** self.hash_count
    
    def get_stats(self) -> dict:
        """Get Bloom filter statistics"""
        return {
            "expected_items": self.expected_items,
            "items_added": self.items_added,
            "bit_array_size": self.bit_array_size,
            "hash_count": self.hash_count,
            "bits_set": self.bit_array.count(1),
            "fill_ratio": self.bit_array.count(1) / self.bit_array_size,
            "current_false_positive_rate": self.get_current_false_positive_rate(),
            "target_false_positive_rate": self.false_positive_rate
        }
