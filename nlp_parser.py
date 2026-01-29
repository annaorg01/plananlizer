#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Urban Planning Compliance Engine - NLP Regulatory Parser
Module 2: Extract regulations from PDFs/text using NLP and LLM

Extracts building codes, zoning rules, height limits, density requirements
and converts them to structured data suitable for GIS integration.
"""

import re
import json
import csv
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, asdict
from datetime import datetime
import PyPDF2
from pathlib import Path

# Try importing spacy for NER (Named Entity Recognition)
try:
    import spacy
    SPACY_AVAILABLE = True
except ImportError:
    SPACY_AVAILABLE = False
    print("⚠️  spacy not available. Install with: pip install spacy")

@dataclass
class RegulationRule:
    """Data class for extracted regulation"""
    rule_id: str
    zone_id: str
    zone_name: str
    parameter: str  # e.g., "max_height", "min_setback", "density"
    value: float
    unit: str  # e.g., "meters", "stories", "percent", "sqm/dunam"
    data_type: str  # "numeric", "categorical", "binary"
    source_subsection: str  # e.g., "4.2.4.1.d.2.3"
    extracted_text: str
    confidence: float  # 0-1 confidence score
    timestamp: str


class RegulatoryNLPParser:
    """
    NLP-based parser for extracting regulations from planning documents.
    
    Capabilities:
    - Extract height limits by zone
    - Extract density requirements
    - Extract setback rules
    - Extract parking requirements
    - Extract green space requirements
    - Extract special conditions
    """
    
    # Common regulation patterns (regex)
    PATTERNS = {
        'max_height_stories': r'(?:גובה|height|קומות|stories|stories|max\s*:?)[\s:]*(\d+)(?:\s*-\s*)?(?:קומות|stories)?',
        'max_height_meters': r'(?:גובה|height)[\s:]*(\d+)[\s]*(?:מ(?:\.)?|m(?:\.)?|meters?)',
        'height_absolute': r'(?:רום|absolute.*height|מעל פני|above sea level)[\s:]*(\d+)',
        'max_density': r'(?:צפיפות|density)[\s:]*(\d+)(?:\s*-\s*)?(?:יח"ד|units)?',
        'floor_area_ratio': r'(?:FAR|far|זכויות בנייה|building rights)[\s:]*(\d+\.?\d*)',
        'setback_front': r'(?:מרווח(?:\s+קדמי)?|front setback)[\s:]*(\d+)[\s]*(?:מ(?:\.)?|m|מטר)',
        'setback_side': r'(?:מרווח(?:\s+צדדי)?|side setback)[\s:]*(\d+)[\s]*(?:מ(?:\.)?|m|מטר)',
        'parking': r'(?:חניה|parking)[\s:]*(\d+)(?:\s*-\s*)?(?:יח"ד|units)?',
        'green_space': r'(?:שטח(?:\s+ירוק)?|green space|open space)[\s:]*(\d+)(?:\s*%)?',
        'affordable_housing': r'(?:דיור בר השגה|affordable housing|דיור בר השגה להשכרה)[\s:]*(\d+)(?:\s*%)?'
    }
    
    # Zone mapping (Israeli planning convention)
    ZONE_MAPPING = {
        'mtc1': 'Raot - Zone 1',
        'mtc2': 'Makabim - Zone 2',
        'mtc3': 'Carmel Neighborhood - Zone 3',
        'mtc4': 'New Residential - Zone 4',
        'mtc5': 'New Residential - Zone 5',
        'mtc6': 'New Residential - Zone 6',
        'mtc7': 'Business Center - Zone 7',
        'mtc8': 'Business Quarter - Zone 8',
        'mtc9': 'Northern Industrial - Zone 9',
        'mtc10': 'Workshop Area - Zone 10'
    }
    
    def __init__(self):
        """Initialize the NLP parser"""
        self.rules = []
        self.extracted_zones = {}
        self.confidence_threshold = 0.6
        
        # Try to load spacy model if available
        if SPACY_AVAILABLE:
            try:
                self.nlp = spacy.load("he_core_news_md")  # Hebrew model
                print("✅ Loaded Hebrew spaCy model")
            except:
                try:
                    self.nlp = spacy.load("en_core_web_sm")  # English fallback
                    print("⚠️  Using English spaCy model (Hebrew model not found)")
                except:
                    self.nlp = None
                    print("⚠️  No spaCy model available")
        else:
            self.nlp = None
    
    def extract_from_pdf(self, pdf_path: str) -> str:
        """
        Extract text from PDF file.
        
        Args:
            pdf_path: Path to PDF regulation document
            
        Returns:
            Extracted text content
        """
        text = ""
        try:
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                for page_num in range(len(pdf_reader.pages)):
                    page = pdf_reader.pages[page_num]
                    text += page.extract_text()
        except Exception as e:
            print(f"❌ Error reading PDF: {e}")
        
        return text
    
    def extract_zone_section(self, text: str, zone_id: str) -> str:
        """
        Extract relevant section for a specific zone.
        
        Args:
            text: Full regulation text
            zone_id: Zone identifier (e.g., "MTL5")
            
        Returns:
            Extracted section text
        """
        # Look for section headers like "4.2.4" for MTL5
        section_patterns = [
            rf'4\.2\.4.*?(?=4\.2\.|$)',  # MTL5 - 4.2.4
            rf'4\.2\.5.*?(?=4\.2\.|$)',  # MTL7 - 4.2.5
            rf'4\.2\.6.*?(?=4\.2\.|$)',  # MTL8 - 4.2.6
        ]
        
        for pattern in section_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE | re.DOTALL)
            for match in matches:
                section_text = match.group(0)
                if zone_id.lower() in section_text.lower() or zone_id in section_text:
                    return section_text[:5000]  # Return first 5000 chars
        
        return ""
    
    def extract_rules_from_text(self, text: str, zone_id: str, 
                               source_subsection: str = "") -> List[RegulationRule]:
        """
        Extract regulation rules from text using regex patterns.
        
        Args:
            text: Text containing regulations
            zone_id: Zone identifier
            source_subsection: Source section reference (e.g., "4.2.4.1.d.2.3")
            
        Returns:
            List of extracted rules
        """
        rules = []
        rule_counter = 1
        
        for param_name, pattern in self.PATTERNS.items():
            matches = re.finditer(pattern, text, re.IGNORECASE)
            
            for match in matches:
                try:
                    value = float(match.group(1)) if match.group(1) else 0
                    
                    # Determine unit
                    if 'stories' in param_name or 'meters' in param_name:
                        unit = 'stories' if 'stories' in param_name else 'meters'
                    elif 'density' in param_name:
                        unit = 'units'
                    elif 'ratio' in param_name:
                        unit = 'FAR'
                    elif 'parking' in param_name:
                        unit = 'spaces/unit'
                    else:
                        unit = '%'
                    
                    rule = RegulationRule(
                        rule_id=f"RULE_{zone_id}_{rule_counter:03d}",
                        zone_id=zone_id,
                        zone_name=self.ZONE_MAPPING.get(zone_id.lower(), zone_id),
                        parameter=param_name.replace('_', ' ').title(),
                        value=value,
                        unit=unit,
                        data_type='numeric',
                        source_subsection=source_subsection,
                        extracted_text=match.group(0),
                        confidence=0.85,  # Default confidence
                        timestamp=datetime.now().isoformat()
                    )
                    
                    rules.append(rule)
                    rule_counter += 1
                    
                except (ValueError, IndexError):
                    continue
        
        return rules
    
    def parse_objection_document(self, objection_text: str) -> Dict:
        """
        Parse an objection document to extract key claims and changes.
        
        Example from file:2 (תנגדות הוועדה המקומית):
        - Unit count reduction: 46,365 → 30,500
        - Height reduction: 9 stories → 6 stories
        - Density changes: 20 units/dunam → 15 units/dunam
        
        Args:
            objection_text: Full objection document text
            
        Returns:
            Structured objection data
        """
        objection_data = {
            'timestamp': datetime.now().isoformat(),
            'proposed_changes': {},
            'affected_zones': [],
            'financial_impact': {},
            'claims': []
        }
        
        # Extract unit changes
        unit_pattern = r'(\d+,?\d*)\s*(?:יח"ד|units?).*?(\d+,?\d*)\s*(?:יח"ד|units?)'
        for match in re.finditer(unit_pattern, objection_text, re.IGNORECASE):
            original = int(match.group(1).replace(',', ''))
            proposed = int(match.group(2).replace(',', ''))
            objection_data['proposed_changes']['unit_reduction'] = {
                'original': original,
                'proposed': proposed,
                'change': proposed - original
            }
        
        # Extract density changes
        density_pattern = r'צפיפות|density.*?(\d+).*?יח"ד.*?(\d+)'
        for match in re.finditer(density_pattern, objection_text, re.IGNORECASE):
            objection_data['proposed_changes']['density_reduction'] = {
                'current': float(match.group(1)),
                'proposed': float(match.group(2))
            }
        
        # Extract zones mentioned
        zone_pattern = r'(?:מתחם|zone)\s*(\d+)'
        zones = re.findall(zone_pattern, objection_text, re.IGNORECASE)
        objection_data['affected_zones'] = list(set(zones))
        
        # Extract key claims (section headers in objections)
        claims_pattern = r'(?:^|\n)\d+\.\s+([^\n]+)'
        claims = re.findall(claims_pattern, objection_text)
        objection_data['claims'] = claims[:10]  # Top 10 claims
        
        return objection_data
    
    def parse_regulation_document(self, pdf_path: str) -> Dict:
        """
        Parse a complete regulation document (PDF).
        
        Workflow:
        1. Extract text from PDF
        2. Identify zone sections
        3. Extract rules for each zone
        4. Compile into structured database
        
        Args:
            pdf_path: Path to regulation PDF
            
        Returns:
            Structured regulation database
        """
        print(f"\n📄 Parsing regulation document: {pdf_path}")
        
        # Extract text from PDF
        text = self.extract_from_pdf(pdf_path)
        
        if not text:
            print("❌ Could not extract text from PDF")
            return {}
        
        regulation_db = {
            'source_file': pdf_path,
            'extraction_date': datetime.now().isoformat(),
            'zones': {}
        }
        
        # Process each zone
        for zone_id in self.ZONE_MAPPING.keys():
            zone_section = self.extract_zone_section(text, zone_id)
            
            if zone_section:
                rules = self.extract_rules_from_text(zone_section, zone_id)
                
                if rules:
                    regulation_db['zones'][zone_id] = {
                        'name': self.ZONE_MAPPING[zone_id],
                        'rules_count': len(rules),
                        'rules': [asdict(r) for r in rules]
                    }
                    
                    print(f"  ✅ {zone_id}: {len(rules)} rules extracted")
                    self.rules.extend(rules)
        
        return regulation_db
    
    def export_to_csv(self, output_path: str):
        """Export extracted rules to CSV for Excel."""
        with open(output_path, 'w', newline='', encoding='utf-8-sig') as csvfile:
            fieldnames = ['rule_id', 'zone_id', 'zone_name', 'parameter', 'value', 
                         'unit', 'source_subsection', 'confidence', 'extracted_text']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            
            writer.writeheader()
            for rule in self.rules:
                writer.writerow({
                    'rule_id': rule.rule_id,
                    'zone_id': rule.zone_id,
                    'zone_name': rule.zone_name,
                    'parameter': rule.parameter,
                    'value': rule.value,
                    'unit': rule.unit,
                    'source_subsection': rule.source_subsection,
                    'confidence': rule.confidence,
                    'extracted_text': rule.extracted_text
                })
        
        print(f"💾 Exported {len(self.rules)} rules to {output_path}")
    
    def export_to_json(self, output_path: str):
        """Export extracted rules to JSON."""
        data = {
            'export_date': datetime.now().isoformat(),
            'total_rules': len(self.rules),
            'rules': [asdict(r) for r in self.rules]
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print(f"💾 Exported {len(self.rules)} rules to {output_path}")
    
    def get_zone_parameters(self, zone_id: str) -> Dict[str, float]:
        """
        Get all extracted parameters for a specific zone.
        
        Args:
            zone_id: Zone identifier
            
        Returns:
            Dictionary of parameter → value mappings
        """
        params = {}
        for rule in self.rules:
            if rule.zone_id.lower() == zone_id.lower():
                params[rule.parameter] = rule.value
        
        return params


# ============================================================================
# EXAMPLE USAGE
# ============================================================================

if __name__ == "__main__":
    parser = RegulatoryNLPParser()
    
    # Example: Parse regulation document
    regulation_db = parser.parse_regulation_document("data/regulations.pdf")
    
    # Export results
    parser.export_to_csv("output/regulations_extracted.csv")
    parser.export_to_json("output/regulations_extracted.json")
    
    # Get zone-specific parameters
    print("\n📊 MTL5 Parameters:")
    mtl5_params = parser.get_zone_parameters("MTL5")
    for param, value in mtl5_params.items():
        print(f"  {param}: {value}")
    
    # Example: Parse objection document
    print("\n\n📋 Parsing Objection Document...")
    with open("data/objection.txt", 'r', encoding='utf-8') as f:
        objection_text = f.read()
    
    objection_data = parser.parse_objection_document(objection_text)
    print(json.dumps(objection_data, ensure_ascii=False, indent=2))
