"""
Setup script to create the entire project structure and files
Run this script to generate all necessary files automatically
"""

import os

def create_directory(path):
    """Create directory if it doesn't exist"""
    os.makedirs(path, exist_ok=True)
    print(f"✓ Created directory: {path}")

def create_file(filepath, content):
    """Create file with content"""
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"✓ Created file: {filepath}")

def setup_project():
    """Create entire project structure"""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    
    print("🚀 Setting up Wikipedia Analysis System...")
    print(f"📁 Base directory: {base_dir}\n")
    
    # Create directories
    directories = [
        'algorithms',
        'services',
        'data_ingestion',
        'config'
    ]
    
    for directory in directories:
        create_directory(os.path.join(base_dir, directory))
    
    print("\n📝 Creating algorithm files...\n")
    
    # Create algorithms/__init__.py
    algorithms_init = '''"""Core streaming algorithms for Wikipedia analysis system"""
from .bloom_filter import BloomFilter
from .dgim import DGIM
from .flajolet_martin import FlajoletMartin
from .anomaly_detector import ZScoreAnomalyDetector

__all__ = ['BloomFilter', 'DGIM', 'FlajoletMartin', 'ZScoreAnomalyDetector']
'''
    create_file(os.path.join(base_dir, 'algorithms', '__init__.py'), algorithms_init)
    
    print("\n✅ Project structure created successfully!")
    print("\n📋 Next steps:")
    print("1. Install dependencies: pip install -r requirements.txt")
    print("2. Check the 'algorithms' folder for all algorithm files")
    print("3. Run test_algorithms.py to verify everything works")
    print("\nNote: The full algorithm files are too large to auto-generate.")
    print("Please copy them from the provided code blocks above.")

if __name__ == "__main__":
    setup_project()
