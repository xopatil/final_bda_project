import mmh3
import math
from typing import Set

class FlajoletMartin:
    """
    Flajolet-Martin algorithm for estimating unique elements
    Used for calculating contributor breadth without storing all usernames
    Space: O(1), Time: O(1) per element
    """
    
    def __init__(self, hash_functions: int = 32):
        """
        Initialize Flajolet-Martin estimator
        
        Args:
            hash_functions: Number of independent hash functions to use
        """
        self.hash_functions = hash_functions
        self.max_zeros = [0] * hash_functions
        self.elements_seen = set()  # For comparison purposes only
    
    def _count_trailing_zeros(self, binary_str: str) -> int:
        """Count trailing zeros in binary representation"""
        count = 0
        for i in range(len(binary_str) - 1, -1, -1):
            if binary_str[i] == '0':
                count += 1
            else:
                break
        return count
    
    def add(self, element: str) -> None:
        """
        Add an element to the estimator
        
        Args:
            element: Element to add (e.g., username)
        """
        # Add to actual set for comparison
        self.elements_seen.add(element)
        
        # Apply each hash function
        for i in range(self.hash_functions):
            # Generate hash with different seeds
            hash_val = mmh3.hash(element, i)
            
            # Convert to binary and count trailing zeros
            binary_repr = bin(hash_val & 0xFFFFFFFF)[2:]  # Remove '0b' prefix
            trailing_zeros = self._count_trailing_zeros(binary_repr)
            
            # Update maximum trailing zeros for this hash function
            self.max_zeros[i] = max(self.max_zeros[i], trailing_zeros)
    
    def estimate(self) -> int:
        """
        Estimate the number of unique elements
        
        Returns:
            Estimated count of unique elements
        """
        if all(mz == 0 for mz in self.max_zeros):
            return 0
        
        # Basic Flajolet-Martin: 2^(average of max trailing zeros)
        average_max_zeros = sum(self.max_zeros) / len(self.max_zeros)
        basic_estimate = 2 ** average_max_zeros
        
        # Apply correction factor (φ ≈ 0.77351)
        phi = 0.77351
        corrected_estimate = basic_estimate / phi
        
        return int(corrected_estimate)
    
    def estimate_with_median(self) -> int:
        """
        Alternative estimation using median instead of mean
        More robust to outliers
        """
        if all(mz == 0 for mz in self.max_zeros):
            return 0
        
        # Sort max zeros and take median
        sorted_zeros = sorted(self.max_zeros)
        n = len(sorted_zeros)
        
        if n % 2 == 0:
            median = (sorted_zeros[n//2 - 1] + sorted_zeros[n//2]) / 2
        else:
            median = sorted_zeros[n//2]
        
        # Apply correction factor
        phi = 0.77351
        estimate = (2 ** median) / phi
        
        return int(estimate)
    
    def get_actual_count(self) -> int:
        """Get actual unique count for comparison"""
        return len(self.elements_seen)
    
    def get_error_rate(self) -> float:
        """Calculate error rate compared to actual count"""
        actual = self.get_actual_count()
        estimated = self.estimate()
        
        if actual == 0:
            return 0.0
        
        return abs(estimated - actual) / actual
    
    def get_stats(self) -> dict:
        """Get algorithm statistics"""
        actual_count = self.get_actual_count()
        estimated_count = self.estimate()
        median_estimate = self.estimate_with_median()
        
        return {
            "hash_functions": self.hash_functions,
            "max_zeros": self.max_zeros,
            "average_max_zeros": sum(self.max_zeros) / len(self.max_zeros),
            "actual_unique_count": actual_count,
            "estimated_count": estimated_count,
            "median_estimate": median_estimate,
            "error_rate": self.get_error_rate(),
            "relative_error": abs(estimated_count - actual_count) / max(actual_count, 1)
        }
    
    def reset(self) -> None:
        """Reset the estimator"""
        self.max_zeros = [0] * self.hash_functions
        self.elements_seen.clear()
