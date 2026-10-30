# Study Area Administrative Boundary: Nagaon District, Assam

## Overview
This directory contains the verified, reproducible administrative boundary for **present-day Nagaon District**, located on the south bank of the Brahmaputra River in Central Assam, India.

## Administrative Context & Boundary Verification
* **Post-Bifurcation Status:**  
  On **August 15, 2015 (gazetted 2016)**, the southern revenue circles (Hojai, Doboka, and Lanka) of undivided Nagaon were bifurcated to form **Hojai District**. Although administrative reorganizations were temporarily deliberated in late 2022 during state-wide delimitation, Hojai was formally reaffirmed as a separate district in **August 2023**.
* **Pre-Bifurcation Area (Census 2011 / FAO GAUL 2015):** $\approx 3,973 \text{ km}^2$.
* **Hojai Carved-out Area:** $\approx 1,450 - 1,686 \text{ km}^2$.
* **Current Nagaon District Extent:** $\approx 2,287 - 2,590 \text{ km}^2$ (depending on dynamic riverine sandbars/*chapories* and channel delineations along the Brahmaputra thalweg).

## Geospatial Properties
* **File:** `nagaon_district.geojson`
* **Format:** GeoJSON (RFC 7946)
* **Coordinate Reference System:** EPSG:4326 (WGS 84, Lat/Lon)
* **Projected CRS for Analysis:** EPSG:32646 (WGS 84 / UTM Zone 46N, Central Meridian 93°E)
* **Calculated Projected Area (UTM 46N):** **2,589.55 km²**
* **Perimeter:** **570.42 km**
* **Bounding Box (WGS 84):**
  * Min Longitude: `92.3963431° E`
  * Max Longitude: `93.3190512° E`
  * Min Latitude: `25.9625206° N`
  * Max Latitude: `26.6999574° N`
* **Topology & Quality Check:**
  * Validity: `Valid Geometry` (verified via Shapely `is_valid` & `explain_validity`)
  * Self-intersections: None
  * Missing rings / holes: None (Single continuous Polygon with 2,186 exterior vertices)
  * Disconnected fragments / unexpected islands: None

## Provenance & Attribution
* **Authoritative Alignment:** Matches Local Government Directory (LGD) District Code **297** (Ministry of Panchayati Raj, Government of India).
* **OSM Relation ID:** `2025972` (Admin Level 5)
* **Wikidata Identifier:** `Q42686`
* **Retrieval & Processing Date:** October 30, 2026
* **License:** Open Data Commons Open Database License (ODbL) 1.0 (© OpenStreetMap contributors)
