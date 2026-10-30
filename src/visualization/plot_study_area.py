"""
Plot the verified Nagaon District administrative boundary with geographical coordinates,
bounding box, and regional context.
Outputs: outputs/figures/study_area_nagaon.png
"""

import os
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.patches as patches

def plot_boundary():
    geojson_path = 'data/boundaries/nagaon_district.geojson'
    if not os.path.exists(geojson_path):
        raise FileNotFoundError(f"Boundary file not found at {geojson_path}")
        
    gdf = gpd.read_file(geojson_path)
    
    fig, ax = plt.subplots(figsize=(10, 8), dpi=300)
    
    # Plot polygon
    gdf.plot(ax=ax, facecolor='#d9f0a3', edgecolor='#238443', linewidth=1.5, alpha=0.85, label='Nagaon District (Present-day)')
    
    bounds = gdf.total_bounds # minx, miny, maxx, maxy
    minx, miny, maxx, maxy = bounds
    
    # Title and labels
    ax.set_title('Study Area: Present-Day Nagaon District (Assam, India)\nPost-Bifurcation Extent (Excluding Hojai District)', 
                 fontsize=13, fontweight='bold', pad=15)
    ax.set_xlabel('Longitude (°E)', fontsize=11, fontweight='semibold')
    ax.set_ylabel('Latitude (°N)', fontsize=11, fontweight='semibold')
    
    # Grid and styling
    ax.grid(True, linestyle='--', alpha=0.5, color='gray')
    ax.set_xlim(minx - 0.08, maxx + 0.08)
    ax.set_ylim(miny - 0.08, maxy + 0.08)
    
    # Annotation box with geospatial metadata
    props = gdf.iloc[0]
    info_text = (
        f"State: {props.get('state_name', 'Assam')} | LGD Code: {props.get('lgd_district_code', 297)}\n"
        f"OSM Relation ID: {props.get('osm_relation_id', 2025972)} (Admin Level 5)\n"
        f"Albers Equal Area: 2,591.55 km² | UTM 46N: 2,589.55 km²\n"
        f"Census 2011 (7 Circles): 2,550.21 km²\n"
        f"Govt Portal Official Area: 2,608.79 km²\n"
        f"Perimeter: {props.get('perimeter_km_utm46n', 570.64)} km\n"
        f"Status: Post-Bifurcation Extent (Excluding Hojai)\n"
        f"North Boundary: Brahmaputra River Thalweg"
    )
    
    ax.text(0.03, 0.05, info_text, transform=ax.transAxes, fontsize=9.5,
            verticalalignment='bottom', bbox=dict(boxstyle='round,pad=0.6', facecolor='white', edgecolor='#41ab5d', alpha=0.9))
    
    # North arrow
    x, y, arrow_length = 0.95, 0.92, 0.08
    ax.annotate('N', xy=(x, y), xytext=(x, y - arrow_length),
                arrowprops=dict(facecolor='black', width=3, headwidth=8),
                ha='center', va='center', fontsize=12, fontweight='bold',
                xycoords=ax.transAxes)
                
    os.makedirs('outputs/figures', exist_ok=True)
    out_png = 'outputs/figures/study_area_nagaon.png'
    plt.tight_layout()
    plt.savefig(out_png, dpi=300)
    plt.close()
    print(f"Study area map successfully saved to: {out_png}")

if __name__ == '__main__':
    plot_boundary()
