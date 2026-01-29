#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Urban Planning Compliance Engine - Backend API
Flask application serving gap analysis, regulations, and objection data
with GIS visualization endpoints.
"""

from flask import Flask, jsonify, request, send_file
from flask_cors import CORS
import json
import sqlite3
from pathlib import Path
from datetime import datetime
import geopandas as gpd

# Import our modules
from gap_analyzer import GapAnalysisEngine, GapAnalysisResult
from nlp_parser import RegulatoryNLPParser

# ============================================================================
# FLASK APP SETUP
# ============================================================================

app = Flask(__name__)
CORS(app)  # Enable CORS for cross-origin requests

# Configuration
DB_PATH = "compliance_engine.db"
DATA_DIR = Path("data")
OUTPUT_DIR = Path("output")

# Initialize engines (lazy load)
gap_engine = None
nlp_parser = None


def init_db():
    """Initialize SQLite database with tables for gaps, regulations, objections."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Gap Analysis table
    c.execute('''
        CREATE TABLE IF NOT EXISTS gaps (
            gap_id TEXT PRIMARY KEY,
            location_name TEXT,
            current_zoning TEXT,
            proposed_zoning TEXT,
            geometry TEXT,
            area_sqm REAL,
            current_rights_sqm REAL,
            proposed_rights_sqm REAL,
            rights_change_sqm REAL,
            units_current INTEGER,
            units_proposed INTEGER,
            units_change INTEGER,
            severity TEXT,
            conflict_type TEXT,
            subdistrict TEXT,
            created_at TIMESTAMP
        )
    ''')
    
    # Regulations table
    c.execute('''
        CREATE TABLE IF NOT EXISTS regulations (
            rule_id TEXT PRIMARY KEY,
            zone_id TEXT,
            zone_name TEXT,
            parameter TEXT,
            value REAL,
            unit TEXT,
            source_subsection TEXT,
            confidence REAL,
            extracted_text TEXT,
            created_at TIMESTAMP
        )
    ''')
    
    # Objections table
    c.execute('''
        CREATE TABLE IF NOT EXISTS objections (
            objection_id TEXT PRIMARY KEY,
            source TEXT,
            date_filed TIMESTAMP,
            status TEXT,
            proposed_changes TEXT,
            affected_zones TEXT,
            claims TEXT,
            created_at TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()
    print("✅ Database initialized")


def load_gap_engine():
    """Lazy load gap analysis engine."""
    global gap_engine
    if gap_engine is None:
        compilation_path = DATA_DIR / "compilation.geojson"
        master_plan_path = DATA_DIR / "master_plan_2040.geojson"
        
        if compilation_path.exists() and master_plan_path.exists():
            gap_engine = GapAnalysisEngine(
                str(compilation_path),
                str(master_plan_path)
            )
    return gap_engine


def load_nlp_parser():
    """Lazy load NLP parser."""
    global nlp_parser
    if nlp_parser is None:
        nlp_parser = RegulatoryNLPParser()
    return nlp_parser


# ============================================================================
# API ENDPOINTS - Gap Analysis
# ============================================================================

@app.route('/api/gaps', methods=['GET'])
def get_gaps():
    """
    Get all gaps or filtered gaps.
    
    Query parameters:
    - severity: "HIGH", "MEDIUM", "LOW"
    - conflict_type: "LOSS", "GAIN", "CHANGE_USE"
    - subdistrict: zone/district name
    - limit: max results
    """
    engine = load_gap_engine()
    if engine is None:
        return jsonify({'error': 'GIS data not loaded'}), 404
    
    # Run analysis if not cached
    if not engine.gaps:
        gaps = engine.analyze_gaps()
    else:
        gaps = engine.gaps
    
    # Apply filters
    filtered_gaps = gaps
    
    severity_filter = request.args.get('severity')
    if severity_filter:
        filtered_gaps = [g for g in filtered_gaps if g.severity == severity_filter]
    
    conflict_filter = request.args.get('conflict_type')
    if conflict_filter:
        filtered_gaps = [g for g in filtered_gaps if g.conflict_type == conflict_filter]
    
    district_filter = request.args.get('subdistrict')
    if district_filter:
        filtered_gaps = [g for g in filtered_gaps if district_filter.lower() in g.subdistrict.lower()]
    
    limit = int(request.args.get('limit', 100))
    filtered_gaps = filtered_gaps[:limit]
    
    # Convert to JSON
    response = {
        'total_gaps': len(gaps),
        'filtered_gaps': len(filtered_gaps),
        'gaps': [
            {
                'gap_id': g.gap_id,
                'location_name': g.location_name,
                'current_zoning': g.current_zoning,
                'proposed_zoning': g.proposed_zoning,
                'area_sqm': round(g.area_sqm, 2),
                'rights_change_sqm': round(g.rights_change_sqm, 2),
                'units_change': g.units_change,
                'severity': g.severity,
                'conflict_type': g.conflict_type,
                'subdistrict': g.subdistrict,
                'geometry': g.geometry
            }
            for g in filtered_gaps
        ]
    }
    
    return jsonify(response)


@app.route('/api/gaps/<gap_id>', methods=['GET'])
def get_gap_detail(gap_id):
    """Get detailed information for a specific gap."""
    engine = load_gap_engine()
    
    if not engine.gaps:
        gaps = engine.analyze_gaps()
    else:
        gaps = engine.gaps
    
    gap = next((g for g in gaps if g.gap_id == gap_id), None)
    
    if gap is None:
        return jsonify({'error': 'Gap not found'}), 404
    
    return jsonify({
        'gap_id': gap.gap_id,
        'location_name': gap.location_name,
        'current_zoning': gap.current_zoning,
        'proposed_zoning': gap.proposed_zoning,
        'area_sqm': round(gap.area_sqm, 2),
        'current_rights_sqm': round(gap.current_rights_sqm, 2),
        'proposed_rights_sqm': round(gap.proposed_rights_sqm, 2),
        'rights_change_sqm': round(gap.rights_change_sqm, 2),
        'units_current': gap.units_current,
        'units_proposed': gap.units_proposed,
        'units_change': gap.units_change,
        'severity': gap.severity,
        'conflict_type': gap.conflict_type,
        'subdistrict': gap.subdistrict,
        'geometry': gap.geometry,
        'timestamp': gap.timestamp
    })


@app.route('/api/gaps/summary/by-district', methods=['GET'])
def get_gaps_summary_by_district():
    """Get summary statistics by district."""
    engine = load_gap_engine()
    
    if not engine.gaps:
        gaps = engine.analyze_gaps()
    
    summary = engine.get_summary_by_district()
    
    # Format for JSON
    formatted_summary = {}
    for district, stats in summary.items():
        formatted_summary[district] = {
            'total_gaps': stats['total_gaps'],
            'total_area_sqm': round(stats['total_area_sqm'], 2),
            'total_rights_loss_sqm': round(stats['total_rights_loss_sqm'], 2),
            'total_rights_gain_sqm': round(stats['total_rights_gain_sqm'], 2),
            'total_units_loss': stats['total_units_loss'],
            'total_units_gain': stats['total_units_gain'],
            'high_severity': stats['high_severity'],
            'medium_severity': stats['medium_severity'],
            'low_severity': stats['low_severity']
        }
    
    return jsonify(formatted_summary)


@app.route('/api/gaps/export/csv', methods=['GET'])
def export_gaps_csv():
    """Export gap analysis to CSV."""
    engine = load_gap_engine()
    
    if not engine.gaps:
        gaps = engine.analyze_gaps()
    
    csv_path = OUTPUT_DIR / "gaps_export.csv"
    engine.export_csv_report(str(csv_path))
    
    return send_file(csv_path, mimetype='text/csv', as_attachment=True)


@app.route('/api/gaps/export/geojson', methods=['GET'])
def export_gaps_geojson():
    """Export gap analysis to GeoJSON."""
    engine = load_gap_engine()
    
    if not engine.gaps:
        gaps = engine.analyze_gaps()
    
    geojson_path = OUTPUT_DIR / "gaps_export.geojson"
    engine._export_gaps_geojson(engine.gaps, str(geojson_path))
    
    return send_file(geojson_path, mimetype='application/geo+json', as_attachment=True)


# ============================================================================
# API ENDPOINTS - Regulations
# ============================================================================

@app.route('/api/regulations', methods=['GET'])
def get_regulations():
    """
    Get all extracted regulations or filtered by zone.
    
    Query parameters:
    - zone: zone_id (e.g., "MTL5")
    - parameter: parameter name (e.g., "max_height")
    - limit: max results
    """
    parser = load_nlp_parser()
    
    filtered_rules = parser.rules
    
    zone_filter = request.args.get('zone')
    if zone_filter:
        filtered_rules = [r for r in filtered_rules if r.zone_id.lower() == zone_filter.lower()]
    
    param_filter = request.args.get('parameter')
    if param_filter:
        filtered_rules = [r for r in filtered_rules if param_filter.lower() in r.parameter.lower()]
    
    limit = int(request.args.get('limit', 100))
    filtered_rules = filtered_rules[:limit]
    
    response = {
        'total_rules': len(parser.rules),
        'filtered_rules': len(filtered_rules),
        'rules': [
            {
                'rule_id': r.rule_id,
                'zone_id': r.zone_id,
                'zone_name': r.zone_name,
                'parameter': r.parameter,
                'value': r.value,
                'unit': r.unit,
                'source_subsection': r.source_subsection,
                'confidence': r.confidence
            }
            for r in filtered_rules
        ]
    }
    
    return jsonify(response)


@app.route('/api/regulations/<zone_id>', methods=['GET'])
def get_zone_regulations(zone_id):
    """Get all regulations for a specific zone."""
    parser = load_nlp_parser()
    
    zone_rules = [r for r in parser.rules if r.zone_id.lower() == zone_id.lower()]
    
    if not zone_rules:
        return jsonify({'error': 'No regulations found for this zone'}), 404
    
    # Group by parameter
    grouped = {}
    for rule in zone_rules:
        if rule.parameter not in grouped:
            grouped[rule.parameter] = []
        grouped[rule.parameter].append({
            'value': rule.value,
            'unit': rule.unit,
            'source': rule.source_subsection,
            'confidence': rule.confidence
        })
    
    return jsonify({
        'zone_id': zone_id,
        'zone_name': parser.ZONE_MAPPING.get(zone_id.lower(), zone_id),
        'total_rules': len(zone_rules),
        'parameters': grouped
    })


@app.route('/api/regulations/export/csv', methods=['GET'])
def export_regulations_csv():
    """Export regulations to CSV."""
    parser = load_nlp_parser()
    csv_path = OUTPUT_DIR / "regulations_export.csv"
    parser.export_to_csv(str(csv_path))
    
    return send_file(csv_path, mimetype='text/csv', as_attachment=True)


# ============================================================================
# API ENDPOINTS - Map Visualization
# ============================================================================

@app.route('/api/map/gaps-geojson', methods=['GET'])
def get_gaps_geojson():
    """Get gaps as GeoJSON for map rendering."""
    engine = load_gap_engine()
    
    if not engine.gaps:
        gaps = engine.analyze_gaps()
    else:
        gaps = engine.gaps
    
    features = []
    for gap in gaps:
        feature = {
            "type": "Feature",
            "geometry": gap.geometry,
            "properties": {
                "gap_id": gap.gap_id,
                "location_name": gap.location_name,
                "current_zoning": gap.current_zoning,
                "proposed_zoning": gap.proposed_zoning,
                "area_sqm": round(gap.area_sqm, 2),
                "rights_change_sqm": round(gap.rights_change_sqm, 2),
                "units_change": gap.units_change,
                "severity": gap.severity,
                "conflict_type": gap.conflict_type
            }
        }
        features.append(feature)
    
    geojson = {
        "type": "FeatureCollection",
        "features": features
    }
    
    return jsonify(geojson)


# ============================================================================
# API ENDPOINTS - Objections
# ============================================================================

@app.route('/api/objections', methods=['GET'])
def get_objections():
    """Get all recorded objections."""
    # This would query from database in production
    # For now, return empty list
    return jsonify({
        'total_objections': 0,
        'objections': []
    })


@app.route('/api/objections/parse', methods=['POST'])
def parse_objection():
    """
    Parse an objection document.
    
    Request body:
    {
        "text": "objection document text",
        "source": "Local Committee"
    }
    """
    data = request.json
    
    if 'text' not in data:
        return jsonify({'error': 'Missing text field'}), 400
    
    parser = load_nlp_parser()
    objection_data = parser.parse_objection_document(data['text'])
    
    return jsonify({
        'source': data.get('source', 'Unknown'),
        'timestamp': objection_data['timestamp'],
        'proposed_changes': objection_data['proposed_changes'],
        'affected_zones': objection_data['affected_zones'],
        'claims': objection_data['claims']
    })


# ============================================================================
# API ENDPOINTS - Health & Status
# ============================================================================

@app.route('/api/status', methods=['GET'])
def get_status():
    """Get system status."""
    engine_status = "ready" if load_gap_engine() is not None else "not_loaded"
    parser_status = "ready" if load_nlp_parser() is not None else "not_loaded"
    
    return jsonify({
        'status': 'operational',
        'gap_engine': engine_status,
        'nlp_parser': parser_status,
        'timestamp': datetime.now().isoformat()
    })


@app.route('/health', methods=['GET'])
def health():
    """Simple health check."""
    return jsonify({'status': 'ok'})


# ============================================================================
# ERROR HANDLERS
# ============================================================================

@app.errorhandler(404)
def not_found(e):
    return jsonify({'error': 'Endpoint not found'}), 404


@app.errorhandler(500)
def internal_error(e):
    return jsonify({'error': 'Internal server error'}), 500


# ============================================================================
# MAIN
# ============================================================================

if __name__ == '__main__':
    # Create output directory if it doesn't exist
    OUTPUT_DIR.mkdir(exist_ok=True)
    
    # Initialize database
    init_db()
    
    # Run Flask app
    print("\n🚀 Starting Urban Planning Compliance Engine API...")
    print("📍 Server running at http://localhost:5000")
    print("📚 API documentation at http://localhost:5000/api/docs")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
