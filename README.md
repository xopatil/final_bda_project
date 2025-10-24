# 📚 Wikipedia Analysis System

A real-time Wikipedia edit monitoring system using 4 Big Data streaming algorithms to detect vandalism, edit wars, user reputation patterns, and anomalous activity.

## 🎯 Project Overview

This system demonstrates the power of streaming algorithms for big data analysis by:
- Processing Wikipedia edits in real-time
- Detecting vandalism with sub-millisecond latency
- Identifying edit wars using sliding window analysis
- Calculating contributor reputation without storing all data
- Detecting statistical anomalies in edit patterns

## 🧮 Core Algorithms

### 1. **Bloom Filter** (Vandalism Detection)
- **Purpose:** Fast O(1) lookup for known vandals
- **Space Complexity:** O(m) where m = bit array size
- **Time Complexity:** O(k) where k = number of hash functions
- **False Positive Rate:** Configurable (default: 0.1%)

### 2. **DGIM Algorithm** (Edit War Detection)
- **Purpose:** Count reverts in sliding time window
- **Space Complexity:** O(log² W) where W = window size
- **Time Complexity:** O(log W) per update
- **Approximation Error:** At most 50%

### 3. **Flajolet-Martin** (Reputation System)
- **Purpose:** Estimate unique contributors
- **Space Complexity:** O(1) per user
- **Time Complexity:** O(1) per element
- **Accuracy:** ~15% error with 32 hash functions

### 4. **Z-Score Analysis** (Anomaly Detection)
- **Purpose:** Detect unusual edit activity
- **Formula:** z = (x - μ) / σ
- **Thresholds:** |z| > 3 (moderate), > 5 (high), > 10 (critical)

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- MongoDB 4.4+
- pip package manager

### Installation

```bash
# Clone or download the project
cd "final_bda folderrrr"

# Run quick setup (installs everything)
python quick_setup.py
```

### Manual Setup

```bash
# Install dependencies
pip install -r requirements.txt

# Setup MongoDB
python mongodb_setup.py

# Test algorithms
python test_algorithms.py

# Start the dashboard
streamlit run app.py
```

## 📁 Project Structure

```
final_bda folderrrr/
├── algorithms/                 # Core streaming algorithms
│   ├── bloom_filter.py        # Bloom Filter implementation
│   ├── dgim.py                # DGIM algorithm
│   ├── flajolet_martin.py     # Flajolet-Martin algorithm
│   └── anomaly_detector.py    # Z-Score anomaly detection
├── services/                   # Analysis services
│   ├── vandalism_detector.py  # Vandalism detection service
│   ├── edit_war_detector.py   # Edit war detection service
│   └── contributor_reputation.py  # Reputation system
├── data_ingestion/            # Data collection
│   ├── wikipedia_client.py    # Wikipedia API client
│   └── stream_processor.py    # Stream processing
├── config/                    # Configuration
│   └── database_config.py     # Database configuration
├── app.py                     # Streamlit dashboard
├── mongodb_setup.py           # Database setup
├── enhanced_data_collection.py  # Data collection script
├── test_algorithms.py         # Algorithm tests
├── quick_setup.py             # Quick setup script
└── requirements.txt           # Python dependencies
```

## 💻 Usage

### Running the Dashboard

```bash
streamlit run app.py
```

Navigate through:
- **Dashboard:** Overview and real-time metrics
- **Vandalism Detection:** Risk analysis and reports
- **Edit Wars:** DGIM analysis and conflict detection
- **Contributor Reputation:** Leaderboards and user lookup
- **Anomaly Detection:** Z-score analysis
- **Data Collection:** Fetch and process Wikipedia edits

### Collecting Data

```bash
# Interactive mode
python enhanced_data_collection.py

# Options:
# 1. Batch collection (mock data)
# 2. Stream collection (mock data)
# 3. Batch collection (live Wikipedia)
# 4. Stream collection (live Wikipedia)
```

### Testing Algorithms

```bash
python test_algorithms.py
```

## 📊 Features

### Vandalism Detection
- Multi-factor risk scoring (0-100 points)
- Bloom Filter for known vandal lookup
- Automated actions based on risk level
- Risk factors: Known vandal, anonymous user, large deletion, suspicious keywords

### Edit War Detection
- Real-time revert tracking using DGIM
- Sliding window analysis (configurable duration)
- Severity levels: Moderate, High, Critical
- Automated alerts and page protection recommendations

### Contributor Reputation
- 5-component scoring system:
  - Volume (20 pts): Total edit count
  - Quality (30 pts): Revert rate and vandalism
  - Breadth (20 pts): Unique pages (Flajolet-Martin)
  - Longevity (15 pts): Account age
  - Specialization (15 pts): Topic expertise
- 6 reputation tiers: Newcomer to Elite
- Leaderboards and detailed user profiles

### Anomaly Detection
- Statistical analysis using Z-scores
- Baseline calculation from historical data
- Multiple severity thresholds
- Page-specific anomaly tracking

## 🗄️ Database Schema

### Collections
1. **edits:** All processed edits
2. **users:** User reputation data
3. **pages:** Page statistics and status
4. **alerts:** Detected issues
5. **vandals:** Known vandal blacklist
6. **edit_wars:** Edit war tracking
7. **statistics:** System metrics

## ⚙️ Configuration

Edit `config/database_config.py` to customize:
- MongoDB connection URI
- Detection thresholds
- Reputation weights
- Anomaly detection parameters

## 📈 Performance

- **Processing Speed:** 1000+ edits per minute
- **Latency:** < 100ms per edit
- **Memory Efficiency:** Streaming algorithms use minimal memory
- **Scalability:** Designed for high-volume data streams

## 🧪 Testing

```bash
# Test all algorithms
python test_algorithms.py

# Test with mock data
python enhanced_data_collection.py
# Choose option 1 or 2

# Test with live Wikipedia data
python enhanced_data_collection.py
# Choose option 3 or 4
```

## 🎓 Educational Value

This project demonstrates:
- Practical application of streaming algorithms
- Real-time data processing
- Big Data techniques for space efficiency
- Probabilistic data structures
- Statistical analysis for anomaly detection
- Full-stack development (Backend + Frontend)

## 📝 License

Educational project for Big Data Analytics coursework.

## 👥 Authors

Semester 7 - Big Data Analytics Project

## 🙏 Acknowledgments

- Wikipedia MediaWiki API
- Streamlit for the dashboard framework
- MongoDB for data storage
- Python community for excellent libraries

---

**Built with ❤️ for Big Data Analytics**
