"""
MongoDB database setup and initialization
Creates collections, indexes, and sample data
"""

from pymongo import MongoClient, ASCENDING, DESCENDING
from datetime import datetime, timedelta
from config.database_config import DatabaseConfig
import random

class MongoDBSetup:
    """Setup and initialize MongoDB database"""
    
    def __init__(self, uri: str = None):
        """Initialize MongoDB connection"""
        self.uri = uri or DatabaseConfig.MONGODB_URI
        self.db_name = DatabaseConfig.DATABASE_NAME
        self.client = None
        self.db = None
    
    def connect(self):
        """Connect to MongoDB"""
        try:
            self.client = MongoClient(self.uri)
            self.db = self.client[self.db_name]
            # Test connection
            self.client.server_info()
            print(f"✅ Connected to MongoDB: {self.db_name}")
            return True
        except Exception as e:
            print(f"❌ Failed to connect to MongoDB: {e}")
            return False
    
    def create_collections(self):
        """Create all required collections"""
        print("\n📦 Creating collections...")
        
        collections = DatabaseConfig.COLLECTIONS.values()
        existing = self.db.list_collection_names()
        
        for collection in collections:
            if collection not in existing:
                self.db.create_collection(collection)
                print(f"  ✓ Created collection: {collection}")
            else:
                print(f"  ⚠ Collection already exists: {collection}")
    
    def create_indexes(self):
        """Create indexes for optimal query performance"""
        print("\n🔍 Creating indexes...")
        
        # Edits collection indexes
        self.db.edits.create_index([("timestamp", DESCENDING)])
        self.db.edits.create_index([("page_id", ASCENDING)])
        self.db.edits.create_index([("user.name", ASCENDING)])
        self.db.edits.create_index([("edit_type", ASCENDING)])
        self.db.edits.create_index([("vandalism_score", DESCENDING)])
        print("  ✓ Created indexes for 'edits'")
        
        # Users collection indexes
        self.db.users.create_index([("user_id", ASCENDING)], unique=True)
        self.db.users.create_index([("username", ASCENDING)], unique=True)
        self.db.users.create_index([("reputation_score", DESCENDING)])
        self.db.users.create_index([("is_vandal", ASCENDING)])
        print("  ✓ Created indexes for 'users'")
        
        # Pages collection indexes
        self.db.pages.create_index([("page_id", ASCENDING)], unique=True)
        self.db.pages.create_index([("title", ASCENDING)])
        self.db.pages.create_index([("current_status", ASCENDING)])
        print("  ✓ Created indexes for 'pages'")
        
        # Alerts collection indexes
        self.db.alerts.create_index([("timestamp", DESCENDING)])
        self.db.alerts.create_index([("alert_type", ASCENDING)])
        self.db.alerts.create_index([("severity", ASCENDING)])
        self.db.alerts.create_index([("status", ASCENDING)])
        print("  ✓ Created indexes for 'alerts'")
        
        # Vandals collection indexes
        self.db.vandals.create_index([("username", ASCENDING)], unique=True)
        print("  ✓ Created indexes for 'vandals'")
        
        # Edit wars collection indexes
        self.db.edit_wars.create_index([("page_id", ASCENDING)])
        self.db.edit_wars.create_index([("start_time", DESCENDING)])
        print("  ✓ Created indexes for 'edit_wars'")
        
        # Statistics collection indexes
        self.db.statistics.create_index([("timestamp", DESCENDING)])
        self.db.statistics.create_index([("metric_type", ASCENDING)])
        print("  ✓ Created indexes for 'statistics'")
    
    def insert_sample_data(self):
        """Insert sample data for testing"""
        print("\n📝 Inserting sample data...")
        
        # Sample vandals
        vandals = [
            {"username": "BadUser123", "added_date": datetime.now(), "reason": "Mass deletion"},
            {"username": "VandalBot", "added_date": datetime.now(), "reason": "Spam links"},
            {"username": "TrollAccount", "added_date": datetime.now(), "reason": "Offensive content"}
        ]
        
        try:
            self.db.vandals.insert_many(vandals)
            print(f"  ✓ Inserted {len(vandals)} known vandals")
        except Exception as e:
            print(f"  ⚠ Vandals may already exist: {e}")
        
        # Sample pages
        pages = [
            {
                "page_id": 1001,
                "title": "Python (programming language)",
                "category": "Technology",
                "total_edits": 0,
                "baseline_stats": {"mean_edits_per_day": 10.5, "std_dev": 3.2},
                "current_status": "stable",
                "protection_level": "none"
            },
            {
                "page_id": 1002,
                "title": "Climate change",
                "category": "Science",
                "total_edits": 0,
                "baseline_stats": {"mean_edits_per_day": 25.3, "std_dev": 8.1},
                "current_status": "stable",
                "protection_level": "semi-protected"
            },
            {
                "page_id": 1003,
                "title": "Artificial intelligence",
                "category": "Technology",
                "total_edits": 0,
                "baseline_stats": {"mean_edits_per_day": 15.7, "std_dev": 5.4},
                "current_status": "trending",
                "protection_level": "none"
            }
        ]
        
        try:
            self.db.pages.insert_many(pages)
            print(f"  ✓ Inserted {len(pages)} sample pages")
        except Exception as e:
            print(f"  ⚠ Pages may already exist: {e}")
        
        # Sample users
        users = [
            {
                "user_id": 5001,
                "username": "WikiExpert",
                "total_edits": 1500,
                "reputation_score": 85,
                "reputation_tier": "TRUSTED",
                "is_trusted": True,
                "is_vandal": False,
                "specialization": {"Technology": 800, "Science": 700},
                "last_edit": datetime.now()
            },
            {
                "user_id": 5002,
                "username": "NewEditor",
                "total_edits": 15,
                "reputation_score": 18,
                "reputation_tier": "NEWCOMER",
                "is_trusted": False,
                "is_vandal": False,
                "specialization": {"General": 15},
                "last_edit": datetime.now()
            }
        ]
        
        try:
            self.db.users.insert_many(users)
            print(f"  ✓ Inserted {len(users)} sample users")
        except Exception as e:
            print(f"  ⚠ Users may already exist: {e}")
    
    def setup_database(self):
        """Complete database setup"""
        print("🚀 Starting MongoDB setup for Wikipedia Analysis System\n")
        
        if not self.connect():
            return False
        
        self.create_collections()
        self.create_indexes()
        self.insert_sample_data()
        
        print("\n✅ Database setup completed successfully!")
        print(f"\nDatabase: {self.db_name}")
        print(f"Collections: {len(DatabaseConfig.COLLECTIONS)}")
        print("\nYou can now run the application!")
        
        return True
    
    def reset_database(self):
        """Reset database (WARNING: Deletes all data)"""
        print("⚠️  WARNING: This will delete all data!")
        confirm = input("Type 'yes' to confirm: ")
        
        if confirm.lower() == 'yes':
            self.client.drop_database(self.db_name)
            print("✅ Database reset complete")
            return True
        else:
            print("❌ Database reset cancelled")
            return False
    
    def get_stats(self):
        """Get database statistics"""
        if self.db is None:
            print("Not connected to database")
            return
        
        print("\n📊 Database Statistics:")
        for collection_name in DatabaseConfig.COLLECTIONS.values():
            count = self.db[collection_name].count_documents({})
            print(f"  {collection_name}: {count} documents")
    
    def close(self):
        """Close MongoDB connection"""
        if self.client is not None:
            self.client.close()
            print("\n👋 Database connection closed")

def main():
    """Main setup function"""
    setup = MongoDBSetup()
    
    try:
        setup.setup_database()
        setup.get_stats()
    except Exception as e:
        print(f"❌ Setup failed: {e}")
        import traceback
        traceback.print_exc()
    finally:
        setup.close()

if __name__ == "__main__":
    main()
