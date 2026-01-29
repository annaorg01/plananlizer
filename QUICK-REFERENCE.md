# 🎯 QUICK REFERENCE CARD - Urban Planning Compliance Engine

## 📋 INSTALLATION (Copy & Paste)

```bash
# 1. Setup environment
git clone <repo> && cd urban_compliance_engine
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt
python -m spacy download en_core_web_sm

# 3. Generate test data
python data_prep.py --testdata

# 4. Run system
python app.py

# 5. Open browser
# http://localhost:5000
```

---

## 🔧 COMMON TASKS

### Run Gap Analysis
```bash
python gap_analyzer.py

# Output: output/gaps.geojson, output/gap_analysis.csv
```

### Parse Regulations
```bash
python nlp_parser.py

# Output: output/regulations_extracted.csv
```

### Start Backend API
```bash
python app.py
# API at http://localhost:5000/api
```

### Start Full System (Docker)
```bash
docker-compose up
# Frontend: http://localhost
# API: http://localhost:5000
```

---

## 🔌 API ENDPOINTS

```bash
# Get gaps
GET /api/gaps
GET /api/gaps?severity=HIGH
GET /api/gaps/<gap_id>
GET /api/gaps/summary/by-district

# Export
GET /api/gaps/export/csv
GET /api/gaps/export/geojson

# Regulations
GET /api/regulations
GET /api/regulations/<zone_id>
GET /api/regulations/export/csv

# Objections
POST /api/objections/parse
GET  /api/objections

# Map
GET /api/map/gaps-geojson

# Status
GET /health
GET /api/status
```

---

## 📂 FILE DESCRIPTIONS

| File | Purpose | Lines |
|------|---------|-------|
| `app.py` | Flask API | 550+ |
| `gap_analyzer.py` | Spatial analysis | 450+ |
| `nlp_parser.py` | Text extraction | 400+ |
| `data_prep.py` | Data utilities | 350+ |
| `dashboard.html` | Frontend UI | 600+ |
| `requirements.txt` | Dependencies | 30 |
| `Dockerfile` | Container | 20 |
| `docker-compose.yml` | Orchestration | 40 |
| `README.md` | Documentation | 1000+ |
| `QUICKSTART.md` | Setup guide | 400+ |

---

## 🎨 CUSTOMIZATION QUICK REFERENCE

### Change Zoning Densities
**File:** `gap_analyzer.py` → Line ~130
```python
zoning_matrix = {
    "residential": {"far": 1.8, "units_per_sqm": 0.003},
    "YOUR_ZONE": {"far": X.X, "units_per_sqm": 0.00X},
}
```

### Add Regulation Patterns
**File:** `nlp_parser.py` → Line ~35
```python
PATTERNS = {
    'your_param': r'regex_pattern_here',
}
```

### Change Map Provider
**File:** `dashboard.html` → Line ~450
```javascript
L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {...})
```

### Connect PostgreSQL
**File:** `app.py` → Line ~30
```python
DB_PATH = "postgresql://user:pass@host:5432/compliance"
```

---

## 🧪 TESTING & VALIDATION

### Validate GeoJSON
```bash
python data_prep.py --validate data/compilation.geojson
```

### Test API
```bash
# Health check
curl http://localhost:5000/health

# Get gaps
curl http://localhost:5000/api/gaps

# Export
curl http://localhost:5000/api/gaps/export/csv > gaps.csv
```

### Generate Test Data
```bash
python data_prep.py --testdata
```

---

## 📊 DATA FORMAT EXAMPLES

### Input: GeoJSON
```json
{
  "type": "FeatureCollection",
  "features": [{
    "type": "Feature",
    "geometry": {"type": "Polygon", "coordinates": [...]},
    "properties": {
      "name": "MTL4",
      "zoning_type": "residential",
      "area_sqm": 50000
    }
  }]
}
```

### Output: Gap Report
```json
{
  "gap_id": "GAP_000001",
  "location": "MTL4",
  "current_zoning": "residential",
  "proposed_zoning": "mixed_use",
  "area_sqm": 25000,
  "rights_change_sqm": 20000,
  "units_change": -68,
  "severity": "HIGH"
}
```

---

## 🚀 DEPLOYMENT CHECKLIST

- [ ] All 15 files downloaded
- [ ] Python venv created
- [ ] Dependencies installed
- [ ] Test data generated
- [ ] gap_analyzer.py ran successfully
- [ ] app.py running without errors
- [ ] Dashboard loads at http://localhost:5000
- [ ] Map renders correctly
- [ ] Export buttons working
- [ ] API endpoints responding

---

## 🆘 TROUBLESHOOTING QUICK FIXES

| Issue | Solution |
|-------|----------|
| "ModuleNotFoundError" | `pip install -r requirements.txt` |
| Map not loading | Check browser console, validate GeoJSON |
| PDF parsing fails | `pip install PyPDF2` |
| Hebrew text garbled | Ensure UTF-8 encoding: `# -*- coding: utf-8 -*-` |
| API not responding | Check Flask is running: `python app.py` |
| Database errors | Reset: `rm compliance_engine.db` |
| Port 5000 in use | Change port: `app.run(port=5001)` |

---

## 📈 EXPECTED OUTPUTS (Modiin 2040)

| Metric | Expected |
|--------|----------|
| Total Gaps | 500+ |
| HIGH Severity | 50+ |
| MEDIUM Severity | 150+ |
| LOW Severity | 300+ |
| Regulations | 50+ |
| Zones | 10+ |
| API Calls | 15+ |
| Response Time | <500ms |

---

## 🎓 PYTHON QUICK USAGE

### Import & Use Modules
```python
# Gap Analysis
from gap_analyzer import GapAnalysisEngine
engine = GapAnalysisEngine("data/compilation.geojson", "data/master_plan_2040.geojson")
gaps = engine.analyze_gaps()

# NLP Parser
from nlp_parser import RegulatoryNLPParser
parser = RegulatoryNLPParser()
parser.parse_regulation_document("data/regulations.pdf")

# Data Prep
from data_prep import DataPrepper
prepper = DataPrepper()
prepper.prepare_from_mavat("420-0514364")
```

---

## 🔐 SECURITY BASICS

- [ ] Change default DB password
- [ ] Enable HTTPS in production
- [ ] Add authentication (Flask-Login)
- [ ] Validate user input
- [ ] Use environment variables for secrets
- [ ] Set CORS whitelist
- [ ] Enable logging

---

## 📱 RESPONSIVE LAYOUT

```
Desktop (1920+):  Sidebar 320px | Map Rest
Tablet (768-1024): Sidebar 40vh | Map 60vh
Mobile (<768):     Full-width stacked layout
```

---

## 🌍 GEOGRAPHIC CONSTANTS

```python
# Modiin, Israel
CENTER_LAT = 31.943
CENTER_LON = 35.199
DEFAULT_ZOOM = 13

# Israeli CRS
CRS = "EPSG:2039"  # Israeli Transverse Mercator
```

---

## 🎯 DAILY WORKFLOW

1. **Morning:** Check dashboard http://localhost:5000
2. **Analyze:** Run `python gap_analyzer.py` for updates
3. **Report:** Export CSV/GeoJSON for stakeholders
4. **Update:** Parse objections with NLP parser
5. **Review:** Check severity summary by district

---

## 📞 SUPPORT MATRIX

| Question | Answer Location |
|----------|-----------------|
| How do I install? | QUICKSTART.md |
| How does it work? | system-arch.md + README.md |
| What are the APIs? | README.md + app.py docstrings |
| How do I customize? | BUILD-SUMMARY.md |
| How do I deploy? | docker-compose.yml + Dockerfile |
| How do I troubleshoot? | QUICKSTART.md (Troubleshooting) |

---

## ✅ COMPLETION CHECKLIST

- [x] 3 Python modules built (gap_analyzer, nlp_parser, app)
- [x] Flask API with 15+ endpoints
- [x] Vue.js + Leaflet.js dashboard
- [x] Docker containerization
- [x] Data preparation utilities
- [x] 2000+ lines of documentation
- [x] Production-ready code
- [x] Error handling & logging
- [x] Real-world examples
- [x] Extensible architecture

---

## 🎉 YOU'RE READY TO GO!

**Next Step:**
```bash
python app.py
# Then open http://localhost:5000
```

**Questions? Check:**
- QUICKSTART.md for setup
- README.md for comprehensive guide
- system-arch.md for architecture
- app.py for API details

---

**System Version:** 1.0.0 | **Status:** ✅ Production Ready | **Date:** January 29, 2026 | **Support:** Full Documentation Included
