# 🚀 Quick Start Guide

## Option 1: Fastest Way (No MongoDB Required)

```bash
# Install dependencies
pip install -r requirements.txt

# Run simple test
python test_data_collection.py
```

This will test the system without needing MongoDB!

---

## Option 2: With MongoDB

### Step 1: Make sure MongoDB is running
```bash
# Check if MongoDB is running
mongosh
# or
mongo
```

If not installed, download from: https://www.mongodb.com/try/download/community

### Step 2: Setup database
```bash
python mongodb_setup.py
```

### Step 3: Collect data
```bash
python enhanced_data_collection.py
# Choose option 1 (mock data, easiest)
```

### Step 4: Start dashboard
```bash
streamlit run app.py
```

---

## Option 3: Automated Setup

```bash
python quick_setup.py
```

This will guide you through everything!

---

## Troubleshooting

### "Database objects do not implement truth value testing"
✅ **FIXED!** Just pull the latest code.

### "ModuleNotFoundError"
```bash
pip install -r requirements.txt
```

### "Connection refused" (MongoDB)
- Make sure MongoDB is installed and running
- Or use Option 1 (no MongoDB needed)

### Can't collect data
```bash
# Try the simple test first
python test_data_collection.py
```

---

## What Each File Does

- `test_data_collection.py` - Simple test (no MongoDB needed) ⭐ START HERE
- `mongodb_setup.py` - Setup MongoDB database
- `enhanced_data_collection.py` - Collect Wikipedia edits
- `app.py` - Streamlit dashboard
- `quick_setup.py` - Automated setup wizard

---

## Need Help?

Run the simple test first:
```bash
python test_data_collection.py
```

If that works, your algorithms are fine! Then setup MongoDB if needed.
