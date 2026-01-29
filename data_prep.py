#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Data Preparation Script - MAVAT Scraper & GeoJSON Converter

Fetches planning data from MAVAT (Israeli Planning Authority)
and converts to GeoJSON format for the compliance engine.

Usage:
    python data_prep.py --plan-id 420-0514364 --format geojson
    python data_prep.py --shapefile compilation.shp
"""

import argparse
import json
import geopandas as gpd
from pathlib import Path
from datetime import datetime
import requests
from urllib.parse import urljoin

class MAVATScraper:
    """Scrape planning data from MAVAT API."""
    
    BASE_URL = "https://mavat.iplan.gov.il/api"
    
    def __init__(self):
        self.session = requests.Session()
    
    def get_plan_geojson(self, plan_id: str) -> dict:
        """
        Fetch plan GeoJSON from MAVAT.
        
        Args:
            plan_id: Plan ID (e.g., "420-0514364")
            
        Returns:
            GeoJSON dictionary
        """
        print(f"🔍 Fetching plan {plan_id} from MAVAT...")
        
        url = urljoin(self.BASE_URL, f"/plan/{plan_id}/geojson")
        
        try:
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            
            print(f"✅ Successfully fetched plan {plan_id}")
            return response.json()
        
        except requests.exceptions.RequestException as e:
            print(f"❌ Error fetching from MAVAT: {e}")
            return None
    
    def get_plan_details(self, plan_id: str) -> dict:
        """Fetch plan metadata from MAVAT."""
        url = urljoin(self.BASE_URL, f"/plan/{plan_id}")
        
        try:
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            return response.json()
        except:
            return None


class GeoJSONConverter:
    """Convert between different GIS formats."""
    
    @staticmethod
    def shapefile_to_geojson(shapefile_path: str, output_path: str = None):
        """
        Convert Shapefile to GeoJSON.
        
        Args:
            shapefile_path: Path to .shp file
            output_path: Output GeoJSON path (defaults to same name)
        """
        print(f"📁 Reading shapefile: {shapefile_path}")
        
        try:
            gdf = gpd.read_file(shapefile_path)
            
            if output_path is None:
                output_path = Path(shapefile_path).stem + ".geojson"
            
            print(f"🔄 Converting to GeoJSON...")
            gdf.to_file(output_path, driver='GeoJSON')
            
            print(f"✅ Saved GeoJSON to: {output_path}")
            print(f"   Features: {len(gdf)}")
            print(f"   CRS: {gdf.crs}")
            
            return output_path
        
        except Exception as e:
            print(f"❌ Error converting shapefile: {e}")
            return None
    
    @staticmethod
    def geojson_to_shapefile(geojson_path: str, output_dir: str = None):
        """
        Convert GeoJSON to Shapefile.
        
        Args:
            geojson_path: Path to GeoJSON file
            output_dir: Output directory for shapefile
        """
        print(f"📁 Reading GeoJSON: {geojson_path}")
        
        try:
            gdf = gpd.read_file(geojson_path)
            
            if output_dir is None:
                output_dir = Path(geojson_path).stem
            
            Path(output_dir).mkdir(exist_ok=True)
            
            output_path = Path(output_dir) / "data.shp"
            print(f"🔄 Converting to Shapefile...")
            gdf.to_file(output_path)
            
            print(f"✅ Saved Shapefile to: {output_dir}/")
            print(f"   Features: {len(gdf)}")
            
            return output_dir
        
        except Exception as e:
            print(f"❌ Error converting to shapefile: {e}")
            return None


class DataQualityChecker:
    """Validate GeoJSON data quality."""
    
    @staticmethod
    def validate_geojson(geojson_path: str) -> dict:
        """
        Validate GeoJSON file.
        
        Args:
            geojson_path: Path to GeoJSON file
            
        Returns:
            Validation report
        """
        print(f"🔍 Validating GeoJSON: {geojson_path}")
        
        report = {
            'valid': True,
            'file_size_mb': 0,
            'feature_count': 0,
            'geometry_types': set(),
            'crs': None,
            'bbox': None,
            'issues': []
        }
        
        try:
            gdf = gpd.read_file(geojson_path)
            
            report['file_size_mb'] = Path(geojson_path).stat().st_size / (1024**2)
            report['feature_count'] = len(gdf)
            report['geometry_types'] = list(set(gdf.geometry.type))
            report['crs'] = str(gdf.crs)
            report['bbox'] = gdf.total_bounds.tolist()
            
            # Check for issues
            if gdf.geometry.isnull().any():
                report['issues'].append(f"⚠️  {gdf.geometry.isnull().sum()} null geometries")
            
            if gdf.geometry.is_valid.sum() != len(gdf):
                report['issues'].append(f"⚠️  {len(gdf) - gdf.geometry.is_valid.sum()} invalid geometries")
            
            if gdf.empty:
                report['valid'] = False
                report['issues'].append("❌ GeoJSON is empty")
            
            # Print report
            print(f"\n✅ Validation Report:")
            print(f"   File size: {report['file_size_mb']:.2f} MB")
            print(f"   Features: {report['feature_count']}")
            print(f"   Geometry types: {report['geometry_types']}")
            print(f"   CRS: {report['crs']}")
            print(f"   Bounds: {report['bbox']}")
            
            if report['issues']:
                print(f"\n⚠️  Issues found:")
                for issue in report['issues']:
                    print(f"   {issue}")
            
            return report
        
        except Exception as e:
            print(f"❌ Error validating GeoJSON: {e}")
            report['valid'] = False
            report['issues'].append(str(e))
            return report


class DataPrepper:
    """Main orchestrator for data preparation."""
    
    def __init__(self, output_dir: str = "data"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        self.scraper = MAVATScraper()
        self.converter = GeoJSONConverter()
        self.validator = DataQualityChecker()
    
    def prepare_from_mavat(self, plan_id: str):
        """Fetch and prepare data from MAVAT."""
        print(f"\n{'='*60}")
        print(f"📋 Preparing data from MAVAT for plan {plan_id}")
        print(f"{'='*60}\n")
        
        # Fetch GeoJSON
        geojson_data = self.scraper.get_plan_geojson(plan_id)
        
        if geojson_data is None:
            print("❌ Failed to fetch data from MAVAT")
            return False
        
        # Save GeoJSON
        output_path = self.output_dir / f"master_plan_{plan_id}.geojson"
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(geojson_data, f, ensure_ascii=False, indent=2)
        
        print(f"💾 Saved to: {output_path}")
        
        # Validate
        self.validator.validate_geojson(str(output_path))
        
        return True
    
    def prepare_from_shapefile(self, shapefile_path: str, name: str = "compilation"):
        """Convert shapefile to GeoJSON."""
        print(f"\n{'='*60}")
        print(f"📁 Converting shapefile to GeoJSON")
        print(f"{'='*60}\n")
        
        # Convert
        output_path = self.converter.shapefile_to_geojson(
            shapefile_path,
            self.output_dir / f"{name}.geojson"
        )
        
        if output_path is None:
            return False
        
        # Validate
        self.validator.validate_geojson(output_path)
        
        return True
    
    def prepare_testdata(self):
        """Generate sample test data."""
        print(f"\n{'='*60}")
        print(f"🧪 Generating test data")
        print(f"{'='*60}\n")
        
        # Create sample compilation GeoJSON
        compilation = {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "geometry": {
                        "type": "Polygon",
                        "coordinates": [[[35.19, 31.94], [35.20, 31.94], [35.20, 31.95], [35.19, 31.95], [35.19, 31.94]]]
                    },
                    "properties": {
                        "name": "MTL4",
                        "zoning_type": "residential",
                        "area_sqm": 50000,
                        "current_rights_sqm": 90000
                    }
                }
            ]
        }
        
        # Create sample master plan GeoJSON
        master_plan = {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "geometry": {
                        "type": "Polygon",
                        "coordinates": [[[35.19, 31.94], [35.20, 31.94], [35.20, 31.95], [35.19, 31.95], [35.19, 31.94]]]
                    },
                    "properties": {
                        "name": "MTL4",
                        "zoning_type": "mixed_use",
                        "area_sqm": 50000,
                        "proposed_rights_sqm": 110000
                    }
                }
            ]
        }
        
        # Save
        with open(self.output_dir / "compilation.geojson", 'w', encoding='utf-8') as f:
            json.dump(compilation, f, ensure_ascii=False, indent=2)
        
        with open(self.output_dir / "master_plan_2040.geojson", 'w', encoding='utf-8') as f:
            json.dump(master_plan, f, ensure_ascii=False, indent=2)
        
        print(f"✅ Test data created in {self.output_dir}/")


# ============================================================================
# CLI
# ============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Data preparation for Urban Planning Compliance Engine"
    )
    
    parser.add_argument('--plan-id', help='MAVAT plan ID (e.g., 420-0514364)')
    parser.add_argument('--shapefile', help='Path to shapefile (.shp)')
    parser.add_argument('--geojson', help='Path to GeoJSON file')
    parser.add_argument('--validate', help='Validate GeoJSON file')
    parser.add_argument('--testdata', action='store_true', help='Generate test data')
    parser.add_argument('--output-dir', default='data', help='Output directory')
    
    args = parser.parse_args()
    
    prepper = DataPrepper(args.output_dir)
    
    if args.plan_id:
        prepper.prepare_from_mavat(args.plan_id)
    
    elif args.shapefile:
        prepper.prepare_from_shapefile(args.shapefile)
    
    elif args.validate:
        prepper.validator.validate_geojson(args.validate)
    
    elif args.testdata:
        prepper.prepare_testdata()
    
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
