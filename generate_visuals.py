"""
Thermal Image Visualization Pipeline
Generates publication-ready thermal analytics from batch-processed DJI R-JPEG data.

Deliverables:
1. False-Color Thermal Heatmap (single frame)
2. Temperature Distribution Histogram (statistical spread)
3. Hotspot & Threshold Mask Overlay (anomaly detection)
4. GPS Flight Path & Thermal Summary Map (spatial context)
"""

import os
import json
from pathlib import Path
from typing import Tuple, List, Dict, Optional
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap


def parse_gps_coordinates(gps_info: Dict) -> Optional[Tuple[float, float]]:
    """
    Parse DMS (Degrees, Minutes, Seconds) GPS coordinates from EXIF.
    
    Args:
        gps_info: GPSInfo dictionary from EXIF metadata
        
    Returns:
        Tuple of (latitude, longitude) in decimal degrees, or None if invalid
    """
    try:
        lat = gps_info.get('2')
        lon = gps_info.get('4')
        lat_ref = gps_info.get('1', 'N')
        lon_ref = gps_info.get('3', 'W')
        
        if lat is None or lon is None:
            return None
        
        def dms_to_dd(degrees, minutes, seconds, direction):
            dd = degrees + minutes / 60 + seconds / 3600
            if direction in ['S', 'W']:
                dd *= -1
            return dd
        
        latitude = dms_to_dd(lat[0], lat[1], lat[2], lat_ref)
        longitude = dms_to_dd(lon[0], lon[1], lon[2], lon_ref)
        
        return (latitude, longitude)
    except (TypeError, IndexError, KeyError):
        return None


def generate_thermal_heatmap(temp_matrix: np.ndarray, output_dir: Path, 
                             filename: str, metadata: Dict) -> Path:
    """
    Generate false-color thermal heatmap using perceptual colormap.
    
    Args:
        temp_matrix: 2D numpy array of temperature values
        output_dir: Directory to save output
        filename: Base filename for output
        metadata: Frame metadata for title
        
    Returns:
        Path to saved heatmap PNG
    """
    fig, ax = plt.subplots(figsize=(10, 8), dpi=300)
    
    # Use 'turbo' colormap for high-contrast thermal representation
    im = ax.imshow(temp_matrix, cmap='turbo', origin='upper')
    cbar = fig.colorbar(im, ax=ax, label='Temperature (°C)')
    cbar.ax.tick_params(labelsize=10)
    
    # Extract metadata for title
    source = metadata.get('metadata', {}).get('source', filename)
    stats = metadata.get('statistics', {})
    min_t = stats.get('min_temp', np.min(temp_matrix))
    max_t = stats.get('max_temp', np.max(temp_matrix))
    mean_t = stats.get('mean_temp', np.mean(temp_matrix))
    
    title = f'False-Color Thermal Heatmap\n{source}\n'
    title += f'Min: {min_t:.2f}°C | Mean: {mean_t:.2f}°C | Max: {max_t:.2f}°C'
    ax.set_title(title, fontsize=12, fontweight='bold', pad=15)
    
    ax.set_xlabel('Pixel X', fontsize=10)
    ax.set_ylabel('Pixel Y', fontsize=10)
    ax.grid(False)
    
    heatmap_path = output_dir / f"{filename.replace('.npy', '')}_heatmap.png"
    plt.tight_layout()
    plt.savefig(heatmap_path, bbox_inches='tight', dpi=300)
    plt.close()
    
    return heatmap_path


def generate_temperature_histogram(temp_matrix: np.ndarray, output_dir: Path, 
                                   filename: str, metadata: Dict) -> Path:
    """
    Generate temperature distribution histogram showing statistical spread.
    
    Args:
        temp_matrix: 2D numpy array of temperature values
        output_dir: Directory to save output
        filename: Base filename for output
        metadata: Frame metadata for statistics
        
    Returns:
        Path to saved histogram PNG
    """
    fig, ax = plt.subplots(figsize=(9, 6), dpi=300)
    
    flat_temps = temp_matrix.flatten()
    
    # Compute statistics
    mean_val = np.mean(flat_temps)
    median_val = np.median(flat_temps)
    std_val = np.std(flat_temps)
    min_val = np.min(flat_temps)
    max_val = np.max(flat_temps)
    
    # Create histogram
    n, bins, patches = ax.hist(flat_temps, bins=60, color='#ff7f0e', 
                                edgecolor='black', alpha=0.75, linewidth=0.5)
    
    # Color gradient based on bin values
    cm = plt.cm.YlOrRd
    bin_centers = (bins[:-1] + bins[1:]) / 2
    norm = plt.Normalize(vmin=min_val, vmax=max_val)
    for patch, center in zip(patches, bin_centers):
        patch.set_facecolor(cm(norm(center)))
    
    # Add statistical markers
    ax.axvline(mean_val, color='blue', linestyle='--', linewidth=2.5, 
               label=f'Mean: {mean_val:.3f}°C', alpha=0.8)
    ax.axvline(median_val, color='green', linestyle=':', linewidth=2.5, 
               label=f'Median: {median_val:.3f}°C', alpha=0.8)
    
    # Shade ±1σ region
    ax.axvspan(mean_val - std_val, mean_val + std_val, alpha=0.15, 
               color='purple', label=f'±1σ: ±{std_val:.3f}°C')
    
    # Formatting
    ax.set_title(f'Pixel Temperature Distribution\n{len(flat_temps):,} pixels analyzed', 
                 fontsize=12, fontweight='bold', pad=15)
    ax.set_xlabel('Temperature (°C)', fontsize=11, fontweight='bold')
    ax.set_ylabel('Pixel Count', fontsize=11, fontweight='bold')
    ax.legend(loc='upper right', fontsize=10, framealpha=0.95)
    ax.grid(True, linestyle=':', alpha=0.4, axis='y')
    
    # Add statistics box
    stats_text = (f'Min: {min_val:.3f}°C\nMax: {max_val:.3f}°C\n'
                  f'Range: {max_val - min_val:.3f}°C\nStd Dev: {std_val:.3f}°C')
    ax.text(0.98, 0.97, stats_text, transform=ax.transAxes, 
            fontsize=9, verticalalignment='top', horizontalalignment='right',
            bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))
    
    hist_path = output_dir / f"{filename.replace('.npy', '')}_histogram.png"
    plt.tight_layout()
    plt.savefig(hist_path, bbox_inches='tight', dpi=300)
    plt.close()
    
    return hist_path


def generate_hotspot_mask_overlay(temp_matrix: np.ndarray, output_dir: Path, 
                                  filename: str, threshold_c: Optional[float] = None) -> Path:
    """
    Generate hotspot threshold mask overlay for anomaly detection.
    
    Args:
        temp_matrix: 2D numpy array of temperature values
        output_dir: Directory to save output
        filename: Base filename for output
        threshold_c: Temperature threshold in Celsius (defaults to mean + 1.5σ)
        
    Returns:
        Path to saved mask overlay PNG
    """
    fig, axes = plt.subplots(1, 2, figsize=(14, 5), dpi=300)
    
    # Compute adaptive threshold if not provided
    if threshold_c is None:
        mean_val = np.mean(temp_matrix)
        std_val = np.std(temp_matrix)
        threshold_c = mean_val + 1.5 * std_val
    
    # Create binary mask
    hotspot_mask = temp_matrix > threshold_c
    hotspot_pixels = np.sum(hotspot_mask)
    hotspot_pct = (hotspot_pixels / hotspot_mask.size) * 100
    
    # Left: Original heatmap
    im1 = axes[0].imshow(temp_matrix, cmap='turbo', origin='upper')
    axes[0].set_title('Original Thermal Heatmap', fontsize=11, fontweight='bold')
    axes[0].axis('off')
    plt.colorbar(im1, ax=axes[0], label='Temperature (°C)')
    
    # Right: Hotspot overlay (binary mask)
    overlay = np.zeros_like(temp_matrix)
    overlay[hotspot_mask] = 1
    
    # Create custom colormap: transparent for background, red for hotspots
    colors = ['white', 'red']
    n_bins = 2
    cmap = LinearSegmentedColormap.from_list('hotspot', colors, N=n_bins)
    
    im2 = axes[1].imshow(temp_matrix, cmap='gray', origin='upper', alpha=0.6)
    im_overlay = axes[1].imshow(overlay, cmap='Reds', origin='upper', alpha=0.7, vmin=0, vmax=1)
    axes[1].set_title(f'Hotspot Mask Overlay\nThreshold: {threshold_c:.2f}°C', 
                      fontsize=11, fontweight='bold')
    axes[1].axis('off')
    
    # Add statistics
    stats_text = (f'Hotspots: {hotspot_pixels:,} pixels\n'
                  f'Coverage: {hotspot_pct:.2f}%\nThreshold: {threshold_c:.2f}°C')
    fig.text(0.98, 0.02, stats_text, fontsize=9, 
            bbox=dict(boxstyle='round', facecolor='yellow', alpha=0.7),
            horizontalalignment='right')
    
    mask_path = output_dir / f"{filename.replace('.npy', '')}_hotspot_mask.png"
    plt.tight_layout()
    plt.savefig(mask_path, bbox_inches='tight', dpi=300)
    plt.close()
    
    return mask_path


def generate_flight_path_map(output_dir: Path) -> Optional[Path]:
    """
    Generate GPS flight path map with spatial thermal profile visualization.
    
    Args:
        output_dir: Directory containing metadata files
        
    Returns:
        Path to saved flight path map PNG, or None if no GPS data found
    """
    lats, lons, mean_temps, filenames = [], [], [], []
    
    # Extract GPS and thermal data from all metadata files
    for meta_file in sorted(output_dir.glob("*_metadata.json")):
        if meta_file.name == "results.json":
            continue
        
        try:
            with open(meta_file, 'r') as f:
                data = json.load(f)
                
                # Extract GPS coordinates from EXIF
                gps_info = data.get('metadata', {}).get('exif', {}).get('GPSInfo', {})
                coords = parse_gps_coordinates(gps_info)
                
                # Extract thermal statistics
                stats = data.get('statistics', {})
                mean_t = stats.get('mean_temp')
                
                if coords and mean_t is not None:
                    lat, lon = coords
                    lats.append(lat)
                    lons.append(lon)
                    mean_temps.append(mean_t)
                    source = data.get('metadata', {}).get('source', meta_file.stem)
                    filenames.append(source)
        except Exception as e:
            continue
    
    if not lats or not lons:
        print("⚠ No valid GPS data found in metadata files.")
        return None
    
    # Create scatter plot
    fig, ax = plt.subplots(figsize=(10, 7), dpi=300)
    
    sc = ax.scatter(lons, lats, c=mean_temps, cmap='coolwarm', s=150, 
                    edgecolor='black', alpha=0.85, linewidth=1.5, zorder=3)
    
    # Draw flight path line
    ax.plot(lons, lats, 'k-', alpha=0.3, linewidth=1, zorder=2)
    
    # Add frame numbers as labels
    for i, (lon, lat, fname) in enumerate(zip(lons, lats, filenames)):
        frame_num = str(i).zfill(2)
        ax.annotate(frame_num, (lon, lat), fontsize=7, 
                   ha='center', va='center', fontweight='bold', zorder=4)
    
    # Colorbar
    cbar = fig.colorbar(sc, ax=ax, label='Mean Frame Temperature (°C)', pad=0.02)
    cbar.ax.tick_params(labelsize=9)
    
    # Formatting
    ax.set_title('UAV Flight Spatial Path & Thermal Profile\n' + 
                f'{len(lats)} frames | {min(mean_temps):.2f}°C to {max(mean_temps):.2f}°C',
                fontsize=12, fontweight='bold', pad=15)
    ax.set_xlabel('Longitude (°W)', fontsize=11, fontweight='bold')
    ax.set_ylabel('Latitude (°N)', fontsize=11, fontweight='bold')
    ax.grid(True, linestyle='--', alpha=0.3)
    
    # Add bounding box info
    bbox_text = (f'Flight Area Bounds:\n'
                f'Lat: [{min(lats):.4f}, {max(lats):.4f}]\n'
                f'Lon: [{min(lons):.4f}, {max(lons):.4f}]')
    ax.text(0.02, 0.02, bbox_text, transform=ax.transAxes, fontsize=8,
           verticalalignment='bottom', bbox=dict(boxstyle='round', 
           facecolor='lightblue', alpha=0.8))
    
    spatial_path = output_dir / "01_flight_thermal_map.png"
    plt.tight_layout()
    plt.savefig(spatial_path, bbox_inches='tight', dpi=300)
    plt.close()
    
    return spatial_path


def generate_all_visuals(output_dir: Path = Path("output"), 
                        sample_frame: int = 22,
                        threshold_c: Optional[float] = None) -> Dict[str, Path]:
    """
    Master function to generate all visualization deliverables.
    
    Args:
        output_dir: Directory containing .npy and _metadata.json files
        sample_frame: Index of frame to use for single-frame analysis (default: frame 22)
        threshold_c: Optional temperature threshold for hotspot detection
        
    Returns:
        Dictionary mapping visualization names to output file paths
    """
    output_dir = Path(output_dir)
    if not output_dir.exists():
        print(f"Error: Output directory {output_dir} not found.")
        return {}
    
    npy_files = sorted(list(output_dir.glob("*.npy")))
    
    if not npy_files:
        print("No .npy files found in output directory.")
        return {}
    
    print(f"\n{'='*70}")
    print(f"Thermal Visualization Pipeline")
    print(f"{'='*70}")
    print(f"Found {len(npy_files)} thermal matrices in {output_dir}\n")
    
    results = {}
    
    # Select sample frame (with fallback)
    if sample_frame >= len(npy_files):
        sample_frame = len(npy_files) - 1
        print(f"⚠ Sample frame index adjusted to {sample_frame}")
    
    sample_npy = npy_files[sample_frame]
    sample_meta_path = output_dir / f"{sample_npy.stem}_metadata.json"
    
    print(f"Sample Frame: {sample_npy.name} (Frame #{sample_frame})")
    print(f"Metadata: {sample_meta_path.name}\n")
    
    # Load temperature matrix
    temp_matrix = np.load(sample_npy)
    print(f"Matrix shape: {temp_matrix.shape}")
    print(f"Value range: [{np.min(temp_matrix):.3f}, {np.max(temp_matrix):.3f}]°C\n")
    
    # Load metadata
    metadata = {}
    if sample_meta_path.exists():
        with open(sample_meta_path, 'r') as f:
            metadata = json.load(f)
    
    # Generate Deliverable 1: False-Color Heatmap
    print("Generating Deliverable 1: False-Color Thermal Heatmap...")
    try:
        heatmap_path = generate_thermal_heatmap(temp_matrix, output_dir, 
                                               sample_npy.name, metadata)
        results['heatmap'] = heatmap_path
        print(f"✓ Saved: {heatmap_path.name}\n")
    except Exception as e:
        print(f"✗ Error generating heatmap: {e}\n")
    
    # Generate Deliverable 2: Temperature Histogram
    print("Generating Deliverable 2: Temperature Distribution Histogram...")
    try:
        hist_path = generate_temperature_histogram(temp_matrix, output_dir, 
                                                  sample_npy.name, metadata)
        results['histogram'] = hist_path
        print(f"✓ Saved: {hist_path.name}\n")
    except Exception as e:
        print(f"✗ Error generating histogram: {e}\n")
    
    # Generate Deliverable 3: Hotspot Mask Overlay
    print("Generating Deliverable 3: Hotspot & Threshold Mask Overlay...")
    try:
        mask_path = generate_hotspot_mask_overlay(temp_matrix, output_dir, 
                                                 sample_npy.name, threshold_c)
        results['hotspot_mask'] = mask_path
        print(f"✓ Saved: {mask_path.name}\n")
    except Exception as e:
        print(f"✗ Error generating mask: {e}\n")
    
    # Generate Deliverable 4: GPS Flight Path Map (uses all frames)
    print("Generating Deliverable 4: GPS Flight Path & Thermal Summary Map...")
    try:
        flight_map_path = generate_flight_path_map(output_dir)
        if flight_map_path:
            results['flight_map'] = flight_map_path
            print(f"✓ Saved: {flight_map_path.name}\n")
        else:
            print("⚠ Skipping flight map (no valid GPS data)\n")
    except Exception as e:
        print(f"✗ Error generating flight map: {e}\n")
    
    # Summary
    print(f"{'='*70}")
    print(f"✓ Visualization Pipeline Complete!")
    print(f"{'='*70}")
    print(f"Generated {len(results)} assets:\n")
    for name, path in results.items():
        print(f"  • {name}: {path.name}")
    print(f"\nAll outputs saved to: {output_dir.resolve()}\n")
    
    return results


if __name__ == "__main__":
    # Main execution
    generate_all_visuals(output_dir=Path("output"), sample_frame=22)
