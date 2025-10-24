"""
Enhanced data collection script with real-time processing
"""

from pymongo import MongoClient
from data_ingestion.wikipedia_client import WikipediaClient
from data_ingestion.stream_processor import StreamProcessor
from config.database_config import DatabaseConfig
import time
from datetime import datetime

class DataCollector:
    """Collect and process Wikipedia edits"""
    
    def __init__(self, use_mock: bool = True):
        """
        Initialize data collector
        
        Args:
            use_mock: Use mock data instead of real Wikipedia API
        """
        self.use_mock = use_mock
        
        # Connect to MongoDB
        self.db_client = None
        try:
            self.db_client = MongoClient(DatabaseConfig.MONGODB_URI, serverSelectionTimeoutMS=5000)
            self.db_client.server_info()  # Test connection
            print("✅ Connected to MongoDB")
        except Exception as e:
            print(f"⚠️  MongoDB connection failed: {e}")
            print("⚠️  Continuing without database (in-memory only)")
            self.db_client = None
        
        # Initialize components
        self.wiki_client = WikipediaClient()
        self.stream_processor = StreamProcessor(self.db_client)
        
        print(f"✅ Data Collector initialized ({'MOCK' if use_mock else 'LIVE'} mode)")
    
    def collect_batch(self, count: int = 100):
        """
        Collect and process a batch of edits
        
        Args:
            count: Number of edits to collect
        """
        print(f"\n🔄 Collecting {count} edits...")
        
        if self.use_mock:
            # Generate mock edits
            edits = [self.wiki_client.generate_mock_edit() for _ in range(count)]
        else:
            # Fetch real edits
            raw_changes = self.wiki_client.fetch_recent_changes(limit=count)
            edits = [self.wiki_client.parse_edit_data(change) for change in raw_changes]
        
        print(f"✅ Collected {len(edits)} edits")
        
        # Process edits
        print("⚙️  Processing edits...")
        results = self.stream_processor.process_batch(edits)
        
        # Display summary
        self._display_summary(results)
        
        return results
    
    def collect_stream(self, duration_seconds: int = 60):
        """
        Collect and process edits in real-time
        
        Args:
            duration_seconds: How long to run the stream
        """
        print(f"\n🔴 Starting live stream for {duration_seconds} seconds...")
        print("Press Ctrl+C to stop early\n")
        
        start_time = time.time()
        
        try:
            if self.use_mock:
                # Mock stream
                for edit in self.wiki_client.generate_mock_stream(count=1000, interval=0.5):
                    self.stream_processor.process_edit(edit)
                    
                    # Display progress
                    if self.stream_processor.stats['total_edits_processed'] % 10 == 0:
                        self._display_progress()
                    
                    # Check duration
                    if time.time() - start_time >= duration_seconds:
                        break
            else:
                # Real stream
                for batch in self.wiki_client.stream_recent_changes(interval=5):
                    for raw_change in batch:
                        edit = self.wiki_client.parse_edit_data(raw_change)
                        self.stream_processor.process_edit(edit)
                    
                    self._display_progress()
                    
                    if time.time() - start_time >= duration_seconds:
                        break
        
        except KeyboardInterrupt:
            print("\n⏹️  Stream stopped by user")
        
        print("\n✅ Stream collection completed")
        self._display_final_stats()
    
    def _display_summary(self, results: list):
        """Display summary of processed batch"""
        vandalism_count = sum(1 for r in results if r['analyses']['vandalism']['is_vandalism'])
        edit_wars = sum(1 for r in results if r['analyses']['edit_war']['is_edit_war'])
        anomalies = sum(1 for r in results if r['analyses']['anomaly']['is_anomaly'])
        
        print("\n" + "="*60)
        print("📊 BATCH PROCESSING SUMMARY")
        print("="*60)
        print(f"Total Edits Processed: {len(results)}")
        print(f"Vandalism Detected: {vandalism_count} ({vandalism_count/len(results)*100:.1f}%)")
        print(f"Edit Wars Detected: {edit_wars}")
        print(f"Anomalies Detected: {anomalies}")
        print("="*60)
    
    def _display_progress(self):
        """Display current processing progress"""
        stats = self.stream_processor.stats
        print(f"📈 Processed: {stats['total_edits_processed']} | "
              f"Vandalism: {stats['vandalism_detected']} | "
              f"Edit Wars: {stats['edit_wars_detected']} | "
              f"Anomalies: {stats['anomalies_detected']}")
    
    def _display_final_stats(self):
        """Display final statistics"""
        stats = self.stream_processor.get_statistics()
        
        print("\n" + "="*60)
        print("📊 FINAL STATISTICS")
        print("="*60)
        print(f"Total Edits Processed: {stats['total_edits_processed']}")
        print(f"Runtime: {stats['runtime_seconds']:.1f} seconds")
        print(f"Processing Rate: {stats['edits_per_second']:.2f} edits/sec")
        print(f"\nDetection Rates:")
        print(f"  Vandalism: {stats['vandalism_rate']*100:.1f}%")
        print(f"  Edit Wars: {stats['edit_war_rate']*100:.1f}%")
        print(f"  Anomalies: {stats['anomaly_rate']*100:.1f}%")
        print("="*60)
    
    def close(self):
        """Close connections"""
        if self.db_client is not None:
            self.db_client.close()
            print("👋 Database connection closed")

def main():
    """Main data collection function"""
    print("🚀 Wikipedia Analysis System - Data Collection")
    print("="*60)
    
    # Choose mode
    print("\nSelect mode:")
    print("1. Batch collection (mock data)")
    print("2. Stream collection (mock data)")
    print("3. Batch collection (LIVE Wikipedia)")
    print("4. Stream collection (LIVE Wikipedia)")
    
    choice = input("\nEnter choice (1-4) [default: 1]: ").strip() or "1"
    
    use_mock = choice in ['1', '2']
    is_stream = choice in ['2', '4']
    
    collector = DataCollector(use_mock=use_mock)
    
    try:
        if is_stream:
            duration = int(input("Enter duration in seconds (default 60): ") or "60")
            collector.collect_stream(duration_seconds=duration)
        else:
            count = int(input("Enter number of edits to collect (default 100): ") or "100")
            collector.collect_batch(count=count)
    
    except KeyboardInterrupt:
        print("\n\n⏹️  Stopped by user")
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        collector.close()

if __name__ == "__main__":
    main()
