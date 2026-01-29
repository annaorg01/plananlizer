# Urban Planning Compliance Engine - System Architecture

## 📐 System Overview

### Three Core Modules

```
┌─────────────────────────────────────────────────────────┐
│           INPUT LAYER - Data Sources                    │
├─────────────────────────────────────────────────────────┤
│  GIS Compilation  │  Master Plan 2040  │  Regulations   │
│   (Current State) │   (Proposed State) │   (PDF/Text)   │
└────────┬──────────┴────────┬───────────┴────────┬────────┘
         │                   │                    │
         └───────────────────┼────────────────────┘
                             │
        ┌────────────────────▼─────────────────────┐
        │    PROCESSING LAYER                      │
        ├──────────────────────────────────────────┤
        │  Module 1: Gap Analysis Engine           │
        │  - Spatial intersection                  │
        │  - Zoning conflicts                      │
        │  - Rights quantification                 │
        │                                          │
        │  Module 2: NLP Regulatory Parser         │
        │  - Regulation extraction                 │
        │  - Entity recognition                    │
        │  - Constraint mapping                    │
        │                                          │
        │  Module 3: Feasibility Checker           │
        │  - Infrastructure analysis               │
        │  - Service radius validation             │
        │  - Traffic bottleneck detection          │
        └────────────────────┬─────────────────────┘
                             │
        ┌────────────────────▼─────────────────────┐
        │    OUTPUT LAYER                          │
        ├──────────────────────────────────────────┤
        │  Database (SQLite/PostgreSQL)            │
        │  ├─ gap_analysis                         │
        │  ├─ regulations_extracted                │
        │  ├─ objections_tracking                  │
        │  └─ feasibility_reports                  │
        │                                          │
        │  API Endpoints (Flask)                   │
        │  ├─ /api/gaps                            │
        │  ├─ /api/regulations                     │
        │  ├─ /api/map                             │
        │  └─ /api/objections                      │
        │                                          │
        │  Dashboard (Vue.js + Leaflet)            │
        │  ├─ Interactive map                      │
        │  ├─ Gap analysis table                   │
        │  ├─ Regulation lookup                    │
        │  └─ Objection tracker                    │
        └──────────────────────────────────────────┘
```

## 🔧 Module Details

### Module 1: Gap Analysis Engine
**Input:** GeoJSON/Shapefile (Compilation + Master Plan)
**Output:** Gap polygons + statistics

```json
{
  "gap_id": "GAP_001",
  "location": {"lat": 31.943, "lon": 35.199},
  "current_zoning": "residential",
  "proposed_zoning": "open_space",
  "current_rights_sqm": 15000,
  "proposed_rights_sqm": 0,
  "loss_sqm": 15000,
  "loss_units": 45,
  "severity": "high"
}
```

### Module 2: NLP Regulatory Parser
**Input:** PDF/Text regulations
**Output:** Structured rules database

```json
{
  "rule_id": "REG_HEIGHT_MTC5",
  "zone": "residential_mtc5",
  "parameter": "max_height",
  "value": 23,
  "unit": "stories",
  "subsections": ["4.2.4.1.d.2.3"]
}
```

### Module 3: Feasibility Checker
**Input:** Density changes + infrastructure layers
**Output:** Risk assessment

```json
{
  "analysis_id": "FEAS_MTL5",
  "zone": "mtl5",
  "new_units": 11550,
  "existing_schools": 2,
  "students_per_school": 800,
  "gap_analysis": {
    "deficit_seats": 3950,
    "status": "CRITICAL"
  }
}
```

## 📦 Data Flow

1. **Load Phase**
   - Read GeoJSON compilation
   - Read Master Plan 2040 GeoJSON
   - Parse regulation PDFs (PyPDF2 + OCR)

2. **Processing Phase**
   - Spatial intersection (geopandas)
   - NLP extraction (spaCy + LLM)
   - Feasibility calculation

3. **Store Phase**
   - SQLite tables
   - GeoJSON export
   - Report generation

4. **Serve Phase**
   - Flask API
   - Vue.js dashboard
   - Real-time updates

## 🗂️ File Structure

```
urban_compliance_engine/
├── backend/
│   ├── app.py                    # Flask main app
│   ├── modules/
│   │   ├── gap_analyzer.py       # Gap analysis engine
│   │   ├── nlp_parser.py         # Regulatory NLP parser
│   │   ├── feasibility.py        # Feasibility checker
│   │   └── database.py           # DB operations
│   ├── data/
│   │   ├── compilation.geojson   # Current state
│   │   ├── master_plan_2040.geojson
│   │   ├── regulations.pdf
│   │   └── infrastructure.geojson
│   └── requirements.txt
├── frontend/
│   ├── index.html
│   ├── js/
│   │   ├── app.js
│   │   ├── map.js
│   │   └── api.js
│   ├── css/
│   │   └── style.css
│   └── components/
│       ├── GapAnalysisTable.vue
│       ├── RegulationLookup.vue
│       └── MapViewer.vue
├── data_prep/
│   ├── shape_to_geojson.py      # Convert shapefiles
│   ├── pdf_extractor.py         # PDF → structured data
│   └── mavat_scraper.py         # Pull from MAVAT
└── README.md
```

## 🚀 Deployment

- **Backend:** Flask (Python)
- **Frontend:** Vue.js + Leaflet.js
- **Database:** SQLite (development) / PostgreSQL (production)
- **Containerization:** Docker
- **Hosting:** AWS/Azure/Heroku

---

## 📊 Expected Outputs

### Gap Analysis Report
| Zone | Current Zoning | Proposed Zoning | Area Loss | Units Loss | Severity |
|------|-----------------|-----------------|-----------|------------|----------|
| MTL4 | residential | mixed-use | 25,000 m² | 68 units | HIGH |
| MTL5 | industrial | residential | 0 | +11,550 units | GAIN |

### Regulation Extraction Table
| Parameter | Zone | Current | Proposed | Source |
|-----------|------|---------|----------|--------|
| Max Height | MTL8 | 9 stories | 23 stories | 4.2.6.1.d |
| Min Open Space | MTL4 | 30% | 40% | 4.1.2 |

### Objection Tracker
| ID | Source | Date | Status | Action Items |
|----|--------|------|--------|--------------|
| OBJ_001 | Local Committee | 2021-10-14 | ACCEPTED | Reduce units MTL4 |
| OBJ_002 | Environmental | 2021-11-05 | PENDING | Review ecology |
