"""
Sentinel-2 Collection Inspection for Nagaon District, Assam (January 2020)
===========================================================================
Part of Phase 2: Optical Remote Sensing with Sentinel-2 Surface Reflectance.

Objectives:
1. Connect and initialize Google Earth Engine (GEE) using project 'satellite-earth-observation'.
2. Load the verified district boundary from GeoJSON and convert to an ee.Geometry.
3. Load the Sentinel-2 Level-2A Harmonized collection ('COPERNICUS/S2_SR_HARMONIZED').
4. Spatially filter the collection using Nagaon District's boundary.
5. Temporally filter the collection for January 2020 ('2020-01-01' to '2020-02-01').
6. Select key optical and infrared spectral bands (B2, B3, B4, B8, B11).
7. Inspect and report collection metadata:
   - Total number of intersecting scenes.
   - Selected band names and their physical characteristics.
   - Detailed metadata for the first several acquisitions (Date, Spacecraft, Tile ID, Cloud %).

Key Remote Sensing & Earth Engine Concepts:
- Client vs. Server Objects: GEE functions create an execution graph on Google servers.
  Python objects (like dicts and lists) live on your local machine ('client').
  Calling `.getInfo()` evaluates and fetches data from the Google servers to the client.
- COPERNICUS/S2_SR_HARMONIZED: Surface Reflectance (Level-2A, bottom-of-atmosphere),
  harmonized across processing baselines so that reflectances after baseline 04.00
  (January 2022) align with earlier baselines.
- MGRS Tiling: Sentinel-2 images are tiled according to the Military Grid Reference
  System (100 km x 100 km UTM tiles). Nagaon overlaps three tiles: 46RDQ, 46RDP, and 46REQ.
"""

import os
import json
import sys
from pathlib import Path
import ee

# Robust project root detection: resolves 2 levels up from src/sentinel2/
PROJECT_ROOT = Path(__file__).resolve().parents[2]


# -------------------------------------------------------------------------
# 1. INITIALIZE GOOGLE EARTH ENGINE
# -------------------------------------------------------------------------
def initialize_earth_engine(project_id: str = "satellite-earth-observation"):
    """
    Initializes the Google Earth Engine Python API.
    
    In GEE, initialization connects your Python session to Google Cloud infrastructure
    under the specified billing/quota project.
    """
    try:
        ee.Initialize(project=project_id)
        print(f"[OK] Successfully initialized Google Earth Engine (Project ID: '{project_id}')")
    except Exception as e:
        print(f"[ERROR] Failed to initialize Earth Engine: {e}")
        print("Tip: Run 'earthengine authenticate' in your terminal or check project permissions.")
        sys.exit(1)


# -------------------------------------------------------------------------
# 2. LOAD STUDY AREA BOUNDARY
# -------------------------------------------------------------------------
def load_study_area(geojson_relative_path: str = "data/boundaries/nagaon_district.geojson") -> ee.Geometry:
    """
    Loads the GeoJSON polygon of Nagaon district and converts it into an ee.Geometry object.
    
    How it works:
    - Step A: Standard Python reads and parses the local GeoJSON text file.
              The path is resolved against PROJECT_ROOT if relative, ensuring seamless
              execution regardless of working directory (e.g. running from PyCharm or terminal).
    - Step B: The GeoJSON geometry dictionary is passed to `ee.Geometry()`.
              This packages the coordinates into a server-side geometry that
              GEE's cloud computing engine can use for spatial filtering.
    """
    path = Path(geojson_relative_path)
    if not path.is_absolute():
        path = PROJECT_ROOT / path

    if not path.exists():
        raise FileNotFoundError(f"Boundary file not found at: {path.resolve()}")
    
    with open(path, "r", encoding="utf-8") as f:
        geojson_data = json.load(f)
    
    # Extract the geometry dictionary of the first feature
    geometry_dict = geojson_data["features"][0]["geometry"]
    ee_geometry = ee.Geometry(geometry_dict)
    
    print(f"[OK] Loaded study area boundary: {path.name}")
    print(f"     Geometry Type: {geometry_dict['type']}")
    print(f"     Coordinates Count: {len(geometry_dict['coordinates'][0])} vertices")
    
    return ee_geometry


# -------------------------------------------------------------------------
# 3. INSPECT SENTINEL-2 COLLECTION
# -------------------------------------------------------------------------
def inspect_sentinel2_collection(
    aoi: ee.Geometry,
    start_date: str = "2020-01-01",
    end_date: str = "2020-02-01",
    bands: list = None
):
    """
    Queries, filters, selects bands, and inspects Sentinel-2 L2A Harmonized imagery.
    
    Parameters:
        aoi: ee.Geometry for Nagaon District.
        start_date: Start date string (inclusive, 'YYYY-MM-DD').
        end_date: End date string (exclusive, 'YYYY-MM-DD').
        bands: List of band names to select.
    """
    if bands is None:
        bands = ["B2", "B3", "B4", "B8", "B11"]

    print("\n" + "=" * 70)
    print("SENTINEL-2 SURFACE REFLECTANCE (L2A HARMONIZED) INSPECTION")
    print("=" * 70)
    print(f"Collection Asset : COPERNICUS/S2_SR_HARMONIZED")
    print(f"Study Area       : Nagaon District, Assam, India")
    print(f"Temporal Window  : {start_date} to {end_date} (January 2020)")
    print(f"Selected Bands   : {', '.join(bands)}")
    print("-" * 70)

    # ---------------------------------------------------------------------
    # Step 3a: Load ImageCollection
    # ---------------------------------------------------------------------
    # ee.ImageCollection represents a lazy server-side stack of satellite rasters.
    # No raster pixels are downloaded to your machine here.
    raw_collection = ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")

    # ---------------------------------------------------------------------
    # Step 3b: Spatial Filtering (.filterBounds)
    # ---------------------------------------------------------------------
    # Prunes the global collection down to only those image granules whose spatial
    # footprint intersects our Area of Interest (AOI).
    spatial_filtered = raw_collection.filterBounds(aoi)

    # ---------------------------------------------------------------------
    # Step 3c: Temporal Filtering (.filterDate)
    # ---------------------------------------------------------------------
    # Note: GEE's filterDate is inclusive on the start date and exclusive on the end date.
    # Therefore, '2020-01-01' to '2020-02-01' captures all scenes in January 2020.
    temporal_filtered = spatial_filtered.filterDate(start_date, end_date)

    # ---------------------------------------------------------------------
    # Step 3d: Band Selection (.select)
    # ---------------------------------------------------------------------
    # Restricts the raster stack to our 5 target spectral bands:
    #   B2  = Blue (490 nm, 10 m resolution)
    #   B3  = Green (560 nm, 10 m resolution)
    #   B4  = Red (665 nm, 10 m resolution) - Chlorophyll absorption
    #   B8  = NIR (842 nm, 10 m resolution) - Leaf cellular structure reflection
    #   B11 = SWIR-1 (1610 nm, 20 m resolution) - Soil & canopy moisture sensitivity
    s2_selected = temporal_filtered.select(bands)

    # ---------------------------------------------------------------------
    # Step 3e: Evaluate Total Available Images (.size().getInfo())
    # ---------------------------------------------------------------------
    # .size() counts the images on the server; .getInfo() transfers the integer to Python.
    image_count = s2_selected.size().getInfo()
    print(f"\n[1] Total Available Images: {image_count} scenes found in January 2020.")
    print("    Explanation: Nagaon overlaps 3 MGRS tiles (46RDQ, 46RDP, 46REQ), and both")
    print("    Sentinel-2A and Sentinel-2B pass over every 5 days, yielding multiple")
    print("    intersecting granules each week.")

    # ---------------------------------------------------------------------
    # Step 3f: Inspect Available Band Names
    # ---------------------------------------------------------------------
    # Get the band names of the first image in the selected collection
    first_image = s2_selected.first()
    available_bands = first_image.bandNames().getInfo()
    print(f"\n[2] Available Band Names in Filtered Collection:")
    band_descriptions = {
        "B2": "Blue (Central Wavelength: ~492 nm, Spatial Resolution: 10 m)",
        "B3": "Green (Central Wavelength: ~560 nm, Spatial Resolution: 10 m)",
        "B4": "Red (Central Wavelength: ~665 nm, Spatial Resolution: 10 m)",
        "B8": "NIR - Near Infrared (Central Wavelength: ~833 nm, Spatial Resolution: 10 m)",
        "B11": "SWIR-1 - Shortwave Infrared (Central Wavelength: ~1614 nm, Spatial Resolution: 20 m)"
    }
    for b in available_bands:
        desc = band_descriptions.get(b, "Auxiliary / Quality Band")
        print(f"    - {b:4s} : {desc}")

    # ---------------------------------------------------------------------
    # Step 3g: Inspect Metadata of the First Few Images
    # ---------------------------------------------------------------------
    # We query the first 5 images to inspect their acquisition dates, spacecraft,
    # tile identifiers, and cloudy pixel percentages.
    num_samples = 5
    print(f"\n[3] Detailed Metadata for First {num_samples} Acquisitions:")
    print("-" * 90)
    print(f"{'#':<3} {'Image Granule ID':<38} {'Acquisition (UTC)':<20} {'Platform':<12} {'Tile':<7} {'Cloud %':<8}")
    print("-" * 90)

    # Server-side mapping to extract only the needed metadata attributes
    # This keeps network transfer lightweight and fast.
    def extract_scene_meta(img):
        return ee.Feature(None, {
            "id": img.id(),
            "date": ee.Date(img.get("system:time_start")).format("YYYY-MM-dd HH:mm:ss"),
            "spacecraft": img.get("SPACECRAFT_NAME"),
            "tile_id": img.get("MGRS_TILE"),
            "cloud_pct": img.get("CLOUDY_PIXEL_PERCENTAGE")
        })

    sample_meta = s2_selected.limit(num_samples).map(extract_scene_meta).getInfo()

    for idx, feature in enumerate(sample_meta["features"], start=1):
        props = feature["properties"]
        img_id = props.get("id", "N/A")
        acq_date = props.get("date", "N/A")
        spacecraft = props.get("spacecraft", "N/A")
        tile = props.get("tile_id", "N/A")
        cloud_pct = props.get("cloud_pct", 0.0)
        cloud_str = f"{cloud_pct:.2f}%" if isinstance(cloud_pct, (int, float)) else str(cloud_pct)

        print(f"{idx:<3} {img_id:<38} {acq_date:<20} {spacecraft:<12} {tile:<7} {cloud_str:<8}")

    print("-" * 90)

    # ---------------------------------------------------------------------
    # Step 3h: Cloud Percentage Overview Across the Month
    # ---------------------------------------------------------------------
    # To provide hydroclimatic context, we compute basic cloud stats over all 37 scenes.
    cloud_list = temporal_filtered.aggregate_array("CLOUDY_PIXEL_PERCENTAGE").getInfo()
    if cloud_list:
        min_cloud = min(cloud_list)
        max_cloud = max(cloud_list)
        mean_cloud = sum(cloud_list) / len(cloud_list)
        clear_scenes = sum(1 for c in cloud_list if c < 20.0)
        
        print("\n[4] Cloud Cover Summary for January 2020 (Winter Dry Season):")
        print(f"    - Mean Scene Cloud Cover : {mean_cloud:.2f}%")
        print(f"    - Minimum Cloud Cover    : {min_cloud:.2f}%")
        print(f"    - Maximum Cloud Cover    : {max_cloud:.2f}%")
        print(f"    - Clear Scenes (<20%): {clear_scenes} of {len(cloud_list)} ({clear_scenes/len(cloud_list)*100:.1f}%)")
        print("    Scientific Note: January offers optimal optical observation conditions in")
        print("    the Brahmaputra valley due to the dry northeast monsoon regime.")

    print("\n" + "=" * 70)
    print("INSPECTION COMPLETE -- READY FOR PREPROCESSING & MASKING")
    print("=" * 70)


# -------------------------------------------------------------------------
# MAIN EXECUTION BLOCK
# -------------------------------------------------------------------------
if __name__ == "__main__":
    # 1. Connect to GEE
    initialize_earth_engine(project_id="satellite-earth-observation")

    # 2. Load Nagaon district polygon
    nagaon_boundary = load_study_area("data/boundaries/nagaon_district.geojson")

    # 3. Inspect collection for January 2020
    inspect_sentinel2_collection(
        aoi=nagaon_boundary,
        start_date="2020-01-01",
        end_date="2020-02-01",
        bands=["B2", "B3", "B4", "B8", "B11"]
    )
