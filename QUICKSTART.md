# 🚀 Urban Planning Compliance Engine - Quick Start Guide

## 📋 Overview

This system provides **3 integrated modules** for urban planning analysis:

1. **Gap Analysis Engine** - Identify conflicts between current zoning (compilation) and master plan 2040
2. **NLP Regulatory Parser** - Extract regulations from PDF documents automatically
3. **Interactive Dashboard** - Visualize gaps on maps, filter by severity, export reports

---

## 🛠️ Installation & Setup

### Prerequisites
- Python 3.8+
- pip
- Git

### Step 1: Clone Repository
```bash
git clone <repo-url>
cd urban_compliance_engine
```

### Step 2: Create Virtual Environment
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Download spaCy Model (Optional, for NLP)
```bash
python -m spacy download he_core_news_md  # Hebrew model
# or
python -m spacy download en_core_web_sm   # English fallback
```

---

## 📂 Data Preparation

### Required Files

Place your GIS data in the `data/` directory:

```
data/
├── compilation.geojson         # Current zoning state (GeoJSON)
├── master_plan_2040.geojson   # Master plan 2040 (GeoJSON)
├── regulations.pdf             # Plan regulations (PDF)
├── objection.txt              # Objection document (text)
└── infrastructure.geojson      # Schools, hospitals, roads (optional)
```

### How to Get GIS Data

#### From MAVAT (Israeli Planning Authority)
```python
# mavat_scraper.py - fetch from https://mavat.iplan.gov.il/
# Example: Download plan 420-0514364 (Modiin 2040)

import requests
import json

plan_id = "420-0514364"
url = f"https://mavat.iplan.gov.il/api/plan/{plan_id}/geojson"

response = requests.get(url)
with open("data/master_plan_2040.geojson", "w") as f:
    json.dump(response.json(), f)
```

#### Convert Shapefiles to GeoJSON
```python
import geopandas as gpd

# Read shapefile
gdf = gpd.read_file("data/compilation.shp")

# Save as GeoJSON
gdf.to_file("data/compilation.geojson", driver='GeoJSON')
```

---

## 🚀 Running the Application

### Method 1: Direct Python

```bash
# Run gap analysis
python gap_analyzer.py

# Parse regulations
python nlp_parser.py

# Start Flask backend
python app.py

# In another terminal, open dashboard
# Open http://localhost:5000 in browser
```

### Method 2: Docker

```bash
# Build Docker image
docker build -t urban-compliance-engine .

# Run container
docker run -p 5000:5000 -v $(pwd)/data:/app/data urban-compliance-engine

# Access at http://localhost:5000
```

### Method 3: Docker Compose

```bash
docker-compose up
```

---

## 📊 API Endpoints

### Gap Analysis

```bash
# Get all gaps
curl http://localhost:5000/api/gaps

# Filter by severity
curl "http://localhost:5000/api/gaps?severity=HIGH"

# Filter by conflict type
curl "http://localhost:5000/api/gaps?conflict_type=LOSS"

# Get specific gap detail
curl http://localhost:5000/api/gaps/GAP_000001

# Export CSV
curl http://localhost:5000/api/gaps/export/csv > gaps.csv

# Export GeoJSON
curl http://localhost:5000/api/gaps/export/geojson > gaps.geojson

# Get summary by district
curl http://localhost:5000/api/gaps/summary/by-district
```

### Regulations

```bash
# Get all regulations
curl http://localhost:5000/api/regulations

# Get regulations for specific zone
curl http://localhost:5000/api/regulations/MTL5

# Filter by parameter
curl "http://localhost:5000/api/regulations?parameter=max_height"

# Export regulations
curl http://localhost:5000/api/regulations/export/csv > regulations.csv
```

### Objections

```bash
# Parse objection document
curl -X POST http://localhost:5000/api/objections/parse \
  -H "Content-Type: application/json" \
  -d '{
    "text": "מבוקש להפחית את מספר היחידות...",
    "source": "Local Committee"
  }'
```

### Map Data

```bash
# Get gaps as GeoJSON for map
curl http://localhost:5000/api/map/gaps-geojson > gaps_map.geojson
```

---

## 💻 Python Usage Examples

### Example 1: Gap Analysis

```python
from gap_analyzer import GapAnalysisEngine

# Initialize
engine = GapAnalysisEngine(
    "data/compilation.geojson",
    "data/master_plan_2040.geojson"
)

# Run analysis
gaps = engine.analyze_gaps(output_geojson_path="output/gaps.geojson")

# Export reports
engine.export_csv_report("output/gap_analysis.csv")

# Get summary
summary = engine.get_summary_by_district()
print(summary)
```

### Example 2: Regulatory Extraction

```python
from nlp_parser import RegulatoryNLPParser

# Initialize
parser = RegulatoryNLPParser()

# Parse PDF regulations
regulation_db = parser.parse_regulation_document("data/regulations.pdf")

# Export results
parser.export_to_csv("output/regulations.csv")
parser.export_to_json("output/regulations.json")

# Get zone parameters
mtl5_params = parser.get_zone_parameters("MTL5")
print(mtl5_params)
```

### Example 3: Objection Parsing

```python
from nlp_parser import RegulatoryNLPParser

parser = RegulatoryNLPParser()

# Read objection document
with open("data/objection.txt", "r", encoding="utf-8") as f:
    objection_text = f.read()

# Parse it
objection_data = parser.parse_objection_document(objection_text)

print("Proposed changes:", objection_data['proposed_changes'])
print("Affected zones:", objection_data['affected_zones'])
print("Claims:", objection_data['claims'])
```

---

## 🗺️ Dashboard Features

### Interactive Map
- **Visualize gaps** on OpenStreetMap
- **Color-coded by severity** (High=Red, Medium=Orange, Low=Green)
- **Click for details** on each gap

### Gap Analysis Tab
- **Filter** by severity, conflict type, or district
- **View statistics** - total gaps, HIGH/MEDIUM/LOW breakdown
- **Export** as CSV or GeoJSON

### Regulations Tab
- **Browse** extracted regulations by zone
- **View parameters** - height limits, density, setbacks, etc.
- **Search** by parameter type

### Summary Tab
- **District-level statistics**
- **Totals** for units lost/gained, area changes
- **Severity breakdown** per district

---

## 📈 Output Formats

### CSV Report
```
Gap ID,Location,Current Zoning,Proposed Zoning,Area (sqm),Rights Change (sqm),Units Change,Severity,Conflict Type
GAP_000001,MTL4,residential,mixed_use,25000,-5000,-68,HIGH,LOSS
```

### GeoJSON (Map-ready)
```json
{
  "type": "FeatureCollection",
  "features": [{
    "type": "Feature",
    "geometry": { "type": "Polygon", "coordinates": [...] },
    "properties": {
      "gap_id": "GAP_000001",
      "severity": "HIGH",
      "units_change": -68,
      ...
    }
  }]
}
```

### JSON (Regulations)
```json
{
  "rule_id": "RULE_MTL5_001",
  "zone_id": "MTL5",
  "parameter": "max_height_stories",
  "value": 23,
  "unit": "stories",
  "source_subsection": "4.2.4.1.d.2.3"
}
```

---

## 🔧 Advanced Configuration

### Customize Density Matrix

Edit `gap_analyzer.py`:

```python
zoning_matrix = {
    "residential": {"far": 1.8, "units_per_sqm": 0.003},
    "residential_dense": {"far": 2.5, "units_per_sqm": 0.0045},
    # Add your zones here
}
```

### Customize Regulation Patterns

Edit `nlp_parser.py`:

```python
PATTERNS = {
    'max_height_stories': r'your_regex_here',
    'custom_param': r'another_pattern',
}
```

### Database Configuration

Edit `app.py`:

```python
DB_PATH = "compliance_engine.db"  # or PostgreSQL connection string
```

---

## 🐛 Troubleshooting

### Issue: "ModuleNotFoundError: No module named 'geopandas'"
**Solution:**
```bash
pip install geopandas
```

### Issue: PDF parsing fails
**Solution:**
```bash
pip install PyPDF2
# For OCR of scanned PDFs:
pip install pytesseract
```

### Issue: Map not loading
**Solution:**
- Check browser console for errors
- Ensure GeoJSON is valid: https://geojsonlint.com/
- Verify Leaflet.js CDN is accessible

### Issue: Hebrew text appears garbled
**Solution:**
- Ensure files are saved as UTF-8 encoding
- Add to Python scripts: `# -*- coding: utf-8 -*-`

---

## 📚 Documentation

- [GeoJSON Spec](https://geojson.org/)
- [Leaflet.js Docs](https://leafletjs.com/)
- [Flask API Guide](https://flask.palletsprojects.com/)
- [GeoPandas Documentation](https://geopandas.org/)
- [Israeli Planning Rules](https://mavat.iplan.gov.il/)

---

## 🤝 Contributing

1. Fork repository
2. Create feature branch: `git checkout -b feature/your-feature`
3. Commit changes: `git commit -am 'Add feature'`
4. Push to branch: `git push origin feature/your-feature`
5. Submit pull request

---

## 📞 Support

For issues, feature requests, or questions:
- Open GitHub issue
- Email: support@example.com
- Documentation: /docs

---

## 📄 License

MIT License - See LICENSE file

---

## 🎯 Future Roadmap

- [ ] Real-time MAVAT API integration
- [ ] Advanced 3D visualization
- [ ] Machine learning for conflict prediction
- [ ] Integration with Salesforce CRM
- [ ] Mobile app for field inspections
- [ ] AI agent for autonomous compliance checks
- [ ] WebGIS server deployment
- [ ] Historical plan versioning

---

**Version:** 1.0.0 | **Last Updated:** January 2026 | **Status:** ✅ Production Ready
