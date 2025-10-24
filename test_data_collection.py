"""
Simple test script for data collection
Tests the system without MongoDB connection
"""

from data_ingestion.wikipedia_client import WikipediaClient
from data_ingestion.stream_processor import StreamProcessor

def test_without_database():
    """Test data collection without MongoDB"""
    print("🧪 Testing Wikipedia Analysis System (No Database)")
    print("="*60)
    
    # Initialize without database
    wiki_client = WikipediaClient()
    stream_processor = StreamProcessor(db_client=None)
    
    print("\n📝 Generating 10 mock edits...")
    
    edits = [wiki_client.generate_mock_edit() for _ in range(10)]
    
    print(f"✅ Generated {len(edits)} edits\n")
    
    print("⚙️  Processing edits...\n")
    
    for i, edit in enumerate(edits, 1):
        print(f"--- Edit {i}/{len(edits)} ---")
        print(f"User: {edit['user']['name']}")
        print(f"Page: {edit['page_title']}")
        print(f"Bytes changed: {edit['bytes_changed']}")
        
        try:
            result = stream_processor.process_edit(edit)
            
            vandalism = result['analyses']['vandalism']
            print(f"Vandalism Score: {vandalism['vandalism_score']}/100")
            print(f"Risk Level: {vandalism['severity']}")
            
            if vandalism['is_vandalism']:
                print(f"⚠️  VANDALISM DETECTED!")
                print(f"Factors: {', '.join(vandalism['risk_factors'][:2])}")
            
        except Exception as e:
            print(f"❌ Error: {e}")
        
        print()
    
    print("="*60)
    stats = stream_processor.get_statistics()
    print("📊 FINAL STATISTICS")
    print("="*60)
    print(f"Total Processed: {stats['total_edits_processed']}")
    print(f"Vandalism Detected: {stats['vandalism_detected']}")
    print(f"Edit Wars: {stats['edit_wars_detected']}")
    print(f"Anomalies: {stats['anomalies_detected']}")
    print(f"Processing Rate: {stats['edits_per_second']:.2f} edits/sec")
    print("="*60)
    print("\n✅ Test completed successfully!")
    print("\nNow try with MongoDB:")
    print("1. Run: python mongodb_setup.py")
    print("2. Run: python enhanced_data_collection.py")

if __name__ == "__main__":
    test_without_database()
