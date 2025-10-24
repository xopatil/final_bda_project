"""
Test script for all 4 core algorithms
Run this to verify algorithms are working correctly
"""

from algorithms import BloomFilter, DGIM, FlajoletMartin, ZScoreAnomalyDetector
from datetime import datetime, timedelta
import random

def test_bloom_filter():
    """Test Bloom Filter functionality"""
    print("🔍 Testing Bloom Filter...")
    
    bf = BloomFilter(expected_items=1000, false_positive_rate=0.01)
    
    # Add known vandals
    vandals = ["BadUser123", "VandalBot", "TrollAccount", "SpamUser"]
    for vandal in vandals:
        bf.add(vandal)
    
    # Test known vandals (should all return True)
    print(f"Known vandals detected:")
    for vandal in vandals:
        result = bf.check(vandal)
        print(f"  {vandal}: {'✓' if result else '✗'}")
    
    # Test innocent users (might have false positives)
    innocent_users = ["GoodEditor", "HelpfulUser", "WikiExpert"]
    false_positives = 0
    for user in innocent_users:
        if bf.check(user):
            false_positives += 1
    
    stats = bf.get_stats()
    print(f"Stats: {stats['items_added']} items, {stats['current_false_positive_rate']:.4f} false positive rate")
    print("✅ Bloom Filter test completed\n")

def test_dgim():
    """Test DGIM Algorithm functionality"""
    print("⚔️ Testing DGIM Algorithm...")
    
    dgim = DGIM(window_size_minutes=30)
    base_time = datetime.now()
    
    # Simulate edit war: alternating reverts
    events = []
    for i in range(20):
        timestamp = base_time + timedelta(minutes=i)
        value = 1 if i % 3 == 0 else 0  # Every 3rd edit is a revert
        dgim.add(value, timestamp)
        events.append((value, timestamp))
    
    # Query current revert count
    revert_count = dgim.query()
    
    # Calculate exact count for comparison
    exact_count = dgim.get_exact_count_in_window(events)
    
    stats = dgim.get_stats()
    print(f"DGIM estimated reverts: {revert_count}")
    print(f"Exact reverts: {exact_count}")
    print(f"Error: {abs(revert_count - exact_count)}")
    print(f"Buckets: {stats['bucket_count']}")
    print("✅ DGIM test completed\n")

def test_flajolet_martin():
    """Test Flajolet-Martin Algorithm functionality"""
    print("👥 Testing Flajolet-Martin Algorithm...")
    
    fm = FlajoletMartin(hash_functions=16)
    
    # Simulate unique contributors
    contributors = []
    for i in range(100):
        # Generate some duplicate and some unique usernames
        if i < 50:
            username = f"User{i}"
        else:
            username = f"User{i % 30}"  # Create duplicates
        
        contributors.append(username)
        fm.add(username)
    
    actual_unique = len(set(contributors))
    estimated_unique = fm.estimate()
    median_estimate = fm.estimate_with_median()
    
    stats = fm.get_stats()
    print(f"Actual unique contributors: {actual_unique}")
    print(f"FM estimated: {estimated_unique}")
    print(f"FM median estimate: {median_estimate}")
    print(f"Error rate: {stats['error_rate']:.2%}")
    print("✅ Flajolet-Martin test completed\n")

def test_anomaly_detector():
    """Test Z-Score Anomaly Detector functionality"""
    print("📊 Testing Z-Score Anomaly Detector...")
    
    detector = ZScoreAnomalyDetector(window_size=50, min_samples=10)
    
    # Generate baseline data (normal edit activity)
    base_time = datetime.now()
    normal_activity = []
    for i in range(30):
        timestamp = base_time + timedelta(minutes=i)
        edits = random.randint(5, 15)  # Normal activity: 5-15 edits
        detector.add_data_point(edits, timestamp)
        normal_activity.append((edits, timestamp))
    
    # Test normal value
    normal_result = detector.detect_anomaly(10)
    print(f"Normal activity (10 edits): {normal_result['severity']}")
    
    # Test anomalous values
    anomalous_values = [50, 100, 200]  # Suspicious spikes
    for value in anomalous_values:
        result = detector.detect_anomaly(value)
        print(f"Anomalous activity ({value} edits): {result['severity']} (z-score: {result['z_score']:.2f})")
    
    baseline_stats = detector.get_baseline_stats()
    print(f"Baseline mean: {baseline_stats['mean']:.2f}, std: {baseline_stats['std']:.2f}")
    print("✅ Anomaly Detector test completed\n")

def main():
    """Run all algorithm tests"""
    print("🚀 Testing Wikipedia Analysis System - Core Algorithms\n")
    print("="*60)
    
    test_bloom_filter()
    test_dgim()
    test_flajolet_martin()
    test_anomaly_detector()
    
    print("="*60)
    print("🎉 All algorithm tests completed successfully!")
    print("\nNext steps:")
    print("1. Install dependencies: pip install -r requirements.txt")
    print("2. Run this test: python test_algorithms.py")
    print("3. Continue with Part 2: MongoDB setup")

if __name__ == "__main__":
    main()
