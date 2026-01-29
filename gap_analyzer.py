#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Urban Planning Compliance Engine - Gap Analysis Module
Module 1: Spatial Gap Analysis Engine

Performs spatial intersection analysis between compilation (current state)
and master plan 2040 to identify zoning conflicts and rights changes.
"""

import json
import geopandas as gpd
from shapely.geometry import shape, mapping
from shapely.ops import unary_union
import pandas as pd
from typing import Dict, List, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime

@dataclass
class GapAnalysisResult:
    """Data class for gap analysis results"""
    gap_id: str
    location_name: str
    current_zoning: str
    proposed_zoning: str
    geometry: Dict
    area_sqm: float
    current_rights_sqm: float
    proposed_rights_sqm: float
    rights_change_sqm: float
    units_current: int
    units_proposed: int
    units_change: int
    severity: str  # "HIGH", "MEDIUM", "LOW"
    conflict_type: str  # "LOSS", "GAIN", "CHANGE_USE"
    subdistrict: str
    timestamp: str

class GapAnalysisEngine:
    """
    Spatial analysis engine for identifying planning conflicts.
    
    Workflow:
    1. Load compilation GeoJSON and Master Plan GeoJSON
    2. Create spatial index
    3. Find intersections
    4. Calculate rights and units changes
    5. Generate gap report
    """
    
    def __init__(self, compilation_geojson_path: str, master_plan_geojson_path: str):
        """
        Initialize the gap analysis engine.
        
        Args:
            compilation_geojson_path: Path to current zoning (GeoJSON)
            master_plan_geojson_path: Path to 2040 plan (GeoJSON)
        """
        print("🔄 Loading GIS data...")
        
        # Load GeoDataFrames
        self.compilation_gdf = gpd.read_file(compilation_geojson_path)
        self.master_plan_gdf = gpd.read_file(master_plan_geojson_path)
        
        # Ensure same CRS
        if self.compilation_gdf.crs != self.master_plan_gdf.crs:
            self.master_plan_gdf = self.master_plan_gdf.to_crs(self.compilation_gdf.crs)
        
        self.crs = self.compilation_gdf.crs
        self.gaps = []
        
        print(f"✅ Loaded {len(self.compilation_gdf)} compilation features")
        print(f"✅ Loaded {len(self.master_plan_gdf)} master plan features")
    
    def calculate_building_rights(self, zoning_type: str, area_sqm: float, 
                                   density_factor: float = None) -> Tuple[float, int]:
        """
        Calculate building rights (sqm) and units from zoning type.
        
        Args:
            zoning_type: Zoning classification (e.g., "residential", "commercial")
            area_sqm: Parcel area in sqm
            density_factor: Optional density override
            
        Returns:
            Tuple of (building_rights_sqm, estimated_units)
        """
        
        # Zoning density matrix (FAR - Floor Area Ratio)
        zoning_matrix = {
            "residential": {"far": 1.8, "units_per_sqm": 0.003},  # ~3.65 persons/unit, ~110 sqm/unit
            "residential_dense": {"far": 2.5, "units_per_sqm": 0.0045},
            "residential_low": {"far": 0.8, "units_per_sqm": 0.0015},
            "commercial": {"far": 2.0, "units_per_sqm": 0},
            "industrial": {"far": 1.0, "units_per_sqm": 0},
            "office": {"far": 2.5, "units_per_sqm": 0},
            "hotel": {"far": 2.0, "units_per_sqm": 0.01},
            "mixed_use": {"far": 2.2, "units_per_sqm": 0.002},
            "open_space": {"far": 0, "units_per_sqm": 0},
            "public_facilities": {"far": 0.5, "units_per_sqm": 0},
            "undefined": {"far": 1.0, "units_per_sqm": 0.001}
        }
        
        config = zoning_matrix.get(zoning_type.lower(), zoning_matrix["undefined"])
        
        if density_factor:
            far = density_factor
        else:
            far = config["far"]
        
        building_rights_sqm = area_sqm * far
        units = int(area_sqm * config["units_per_sqm"])
        
        return building_rights_sqm, units
    
    def get_conflict_severity(self, rights_change_sqm: float, 
                               area_sqm: float, units_change: int) -> str:
        """
        Determine severity of planning conflict.
        
        Args:
            rights_change_sqm: Change in building rights (sqm)
            area_sqm: Parcel area
            units_change: Change in units
            
        Returns:
            Severity level: "HIGH", "MEDIUM", "LOW"
        """
        
        percent_change = abs(rights_change_sqm) / area_sqm if area_sqm > 0 else 0
        
        if abs(units_change) >= 50 or percent_change >= 0.5:
            return "HIGH"
        elif abs(units_change) >= 20 or percent_change >= 0.2:
            return "MEDIUM"
        else:
            return "LOW"
    
    def analyze_gaps(self, output_geojson_path: str = None) -> List[GapAnalysisResult]:
        """
        Perform spatial gap analysis.
        
        Process:
        1. Intersect compilation and master plan
        2. For each intersection, identify changes
        3. Calculate loss/gain of rights
        4. Classify by severity
        
        Args:
            output_geojson_path: Optional path to save results
            
        Returns:
            List of GapAnalysisResult objects
        """
        
        print("\n🔍 Starting gap analysis...")
        
        # Spatial join: find all intersections
        intersections = gpd.sjoin(
            self.compilation_gdf,
            self.master_plan_gdf,
            how='inner',
            predicate='intersects'
        )
        
        gap_counter = 1
        results = []
        
        # Group by compilation feature to handle multiple master plan overlaps
        for comp_idx, comp_features in intersections.groupby(intersections.index):
            comp_geom = self.compilation_gdf.loc[comp_idx, 'geometry']
            comp_area_sqm = comp_geom.area * 10000  # Convert to sqm (assuming UTM)
            comp_zoning = self.compilation_gdf.loc[comp_idx, 'zoning_type']
            comp_name = self.compilation_gdf.loc[comp_idx, 'name']
            
            for _, master_row in comp_features.iterrows():
                # Calculate intersection geometry
                master_geom = master_row.geometry
                intersection_geom = comp_geom.intersection(master_geom)
                
                if intersection_geom.area == 0:
                    continue
                
                intersection_area_sqm = intersection_geom.area * 10000
                
                # Get proposed zoning
                proposed_zoning = master_row.get('zoning_type', 'undefined')
                
                # Calculate rights
                current_rights, current_units = self.calculate_building_rights(
                    comp_zoning, intersection_area_sqm
                )
                proposed_rights, proposed_units = self.calculate_building_rights(
                    proposed_zoning, intersection_area_sqm
                )
                
                rights_change = proposed_rights - current_rights
                units_change = proposed_units - current_units
                
                # Only record if there's a change
                if rights_change != 0 or comp_zoning != proposed_zoning:
                    
                    # Determine conflict type
                    if comp_zoning == proposed_zoning:
                        conflict_type = "DENSITY_CHANGE"
                    elif proposed_zoning == "open_space" or proposed_zoning == "public_facilities":
                        conflict_type = "LOSS"
                    elif rights_change > 0:
                        conflict_type = "GAIN"
                    else:
                        conflict_type = "CHANGE_USE"
                    
                    severity = self.get_conflict_severity(rights_change, intersection_area_sqm, units_change)
                    
                    gap_result = GapAnalysisResult(
                        gap_id=f"GAP_{gap_counter:06d}",
                        location_name=f"{comp_name} / {proposed_zoning}",
                        current_zoning=comp_zoning,
                        proposed_zoning=proposed_zoning,
                        geometry=mapping(intersection_geom),
                        area_sqm=intersection_area_sqm,
                        current_rights_sqm=current_rights,
                        proposed_rights_sqm=proposed_rights,
                        rights_change_sqm=rights_change,
                        units_current=current_units,
                        units_proposed=proposed_units,
                        units_change=units_change,
                        severity=severity,
                        conflict_type=conflict_type,
                        subdistrict=comp_name.split('/')[-1] if '/' in comp_name else "Unknown",
                        timestamp=datetime.now().isoformat()
                    )
                    
                    results.append(gap_result)
                    gap_counter += 1
        
        self.gaps = results
        
        print(f"\n✅ Analysis complete. Found {len(results)} gaps/changes")
        print(f"   • HIGH severity: {sum(1 for g in results if g.severity == 'HIGH')}")
        print(f"   • MEDIUM severity: {sum(1 for g in results if g.severity == 'MEDIUM')}")
        print(f"   • LOW severity: {sum(1 for g in results if g.severity == 'LOW')}")
        
        # Save to GeoJSON if requested
        if output_geojson_path:
            self._export_gaps_geojson(results, output_geojson_path)
        
        return results
    
    def _export_gaps_geojson(self, gaps: List[GapAnalysisResult], output_path: str):
        """Export gap analysis results to GeoJSON."""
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
            "features": features,
            "properties": {
                "analysis_date": datetime.now().isoformat(),
                "total_gaps": len(gaps)
            }
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(geojson, f, ensure_ascii=False, indent=2)
        
        print(f"💾 Saved gap analysis to {output_path}")
    
    def export_csv_report(self, output_path: str) -> pd.DataFrame:
        """Export gap analysis to CSV for Excel import."""
        data = []
        for gap in self.gaps:
            data.append({
                'Gap ID': gap.gap_id,
                'Location': gap.location_name,
                'Current Zoning': gap.current_zoning,
                'Proposed Zoning': gap.proposed_zoning,
                'Area (sqm)': round(gap.area_sqm, 2),
                'Current Rights (sqm)': round(gap.current_rights_sqm, 2),
                'Proposed Rights (sqm)': round(gap.proposed_rights_sqm, 2),
                'Rights Change (sqm)': round(gap.rights_change_sqm, 2),
                'Current Units': gap.units_current,
                'Proposed Units': gap.units_proposed,
                'Units Change': gap.units_change,
                'Severity': gap.severity,
                'Conflict Type': gap.conflict_type,
                'Subdistrict': gap.subdistrict
            })
        
        df = pd.DataFrame(data)
        df.to_csv(output_path, index=False, encoding='utf-8-sig')
        print(f"📊 Saved CSV report to {output_path}")
        
        return df
    
    def get_summary_by_district(self) -> Dict:
        """
        Generate summary statistics by district.
        
        Returns:
            Dictionary with district-level summaries
        """
        summary = {}
        for gap in self.gaps:
            district = gap.subdistrict
            if district not in summary:
                summary[district] = {
                    'total_gaps': 0,
                    'total_area_sqm': 0,
                    'total_rights_loss_sqm': 0,
                    'total_rights_gain_sqm': 0,
                    'total_units_loss': 0,
                    'total_units_gain': 0,
                    'high_severity': 0,
                    'medium_severity': 0,
                    'low_severity': 0
                }
            
            summary[district]['total_gaps'] += 1
            summary[district]['total_area_sqm'] += gap.area_sqm
            
            if gap.rights_change_sqm < 0:
                summary[district]['total_rights_loss_sqm'] += abs(gap.rights_change_sqm)
            else:
                summary[district]['total_rights_gain_sqm'] += gap.rights_change_sqm
            
            if gap.units_change < 0:
                summary[district]['total_units_loss'] += abs(gap.units_change)
            else:
                summary[district]['total_units_gain'] += gap.units_change
            
            if gap.severity == 'HIGH':
                summary[district]['high_severity'] += 1
            elif gap.severity == 'MEDIUM':
                summary[district]['medium_severity'] += 1
            else:
                summary[district]['low_severity'] += 1
        
        return summary

# ============================================================================
# EXAMPLE USAGE
# ============================================================================

if __name__ == "__main__":
    # Initialize engine
    engine = GapAnalysisEngine(
        compilation_geojson_path="data/compilation.geojson",
        master_plan_geojson_path="data/master_plan_2040.geojson"
    )
    
    # Run analysis
    gaps = engine.analyze_gaps(output_geojson_path="output/gaps.geojson")
    
    # Export reports
    engine.export_csv_report("output/gap_analysis.csv")
    
    # Get summary
    summary = engine.get_summary_by_district()
    print("\n📈 Summary by District:")
    for district, stats in summary.items():
        print(f"\n{district}:")
        print(f"  Gaps: {stats['total_gaps']}")
        print(f"  Rights Loss: {stats['total_rights_loss_sqm']:,.0f} sqm")
        print(f"  Rights Gain: {stats['total_rights_gain_sqm']:,.0f} sqm")
        print(f"  Units Loss: {stats['total_units_loss']}")
        print(f"  Units Gain: {stats['total_units_gain']}")
