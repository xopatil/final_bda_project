"""
Quick setup script to initialize the entire Wikipedia Analysis System
"""

import subprocess
import sys
import os

def run_command(command, description):
    """Run a command and print status"""
    print(f"\n{'='*60}")
    print(f"🔄 {description}")
    print(f"{'='*60}")
    
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(result.stdout)
        print(f"✅ {description} completed successfully!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed!")
        print(e.stderr)
        if e.stdout:
            print(e.stdout)
        return False

def main():
    """Main setup function"""
    print("""
╔════════════════════════════════════════════════════════════╗
║                                                            ║
║     Wikipedia Analysis System - Quick Setup               ║
║     Big Data Streaming Algorithms Project                 ║
║                                                            ║
╚════════════════════════════════════════════════════════════╝
    """)
    
    # Step 1: Install dependencies
    print("\n📦 Step 1: Installing Python dependencies...")
    if not run_command(f"{sys.executable} -m pip install -r requirements.txt", 
                      "Installing dependencies"):
        print("\n⚠️  Please install dependencies manually: pip install -r requirements.txt")
        response = input("Continue anyway? (y/n): ").strip().lower()
        if response != 'y':
            return False
    
    # Step 2: Test algorithms (without MongoDB)
    print("\n🧪 Step 2: Testing core algorithms...")
    if os.path.exists("test_algorithms.py"):
        run_command(f"{sys.executable} test_algorithms.py", "Testing algorithms")
    
    # Step 3: Test without database first
    print("\n🧪 Step 3: Testing system without database...")
    if os.path.exists("test_data_collection.py"):
        run_command(f"{sys.executable} test_data_collection.py", "Testing without MongoDB")
    
    # Step 4: Setup MongoDB (optional)
    print("\n🗄️  Step 4: Setting up MongoDB (optional)...")
    print("⚠️  Note: Requires MongoDB to be installed and running")
    response = input("Do you want to setup MongoDB now? (y/n): ").strip().lower()
    
    if response == 'y':
        if os.path.exists("mongodb_setup.py"):
            if not run_command(f"{sys.executable} mongodb_setup.py", "Setting up MongoDB"):
                print("\n⚠️  MongoDB setup failed. You can still use the system without database.")
                print("    Data will be processed in-memory only.")
    else:
        print("⚠️  Skipping MongoDB setup. System will work in-memory mode.")
    
    # Step 5: Final message
    print("""
    
╔════════════════════════════════════════════════════════════╗
║                                                            ║
║     ✅ Setup Complete!                                     ║
║                                                            ║
║     Next Steps:                                            ║
║     1. Start the Streamlit dashboard:                     ║
║        streamlit run app.py                               ║
║                                                            ║
║     2. Or test data collection:                           ║
║        python enhanced_data_collection.py                 ║
║                                                            ║
║     3. Or run simple test:                                ║
║        python test_data_collection.py                     ║
║                                                            ║
╚════════════════════════════════════════════════════════════╝
    """)
    
    # Ask if user wants to start the app
    response = input("\n🚀 Would you like to start the Streamlit app now? (y/n): ").strip().lower()
    
    if response == 'y':
        print("\n🚀 Starting Streamlit app...")
        print("    (Press Ctrl+C to stop)\n")
        try:
            os.system("streamlit run app.py")
        except KeyboardInterrupt:
            print("\n⏹️  App stopped by user")
    
    return True

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⏹️  Setup interrupted by user")
    except Exception as e:
        print(f"\n❌ Setup failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
