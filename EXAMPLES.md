# Example usage scripts for thermal-tuning

## CLI Examples

### Example 1: Process DJI thermal images from a drone flight

```bash
# List available thermal images
python -m thermal_tuning.cli thermal_images/ --list

# Process all images and save as NumPy arrays
python -m thermal_tuning.cli thermal_images/ output/matrices/

# Export as GeoTIFFs (spatially referenced, GPS-aware)
python -m thermal_tuning.cli thermal_images/ output/geotiff/ --format geotiff

# Both formats + detailed manifest
python -m thermal_tuning.cli thermal_images/ output/ --format both --manifest results.json
```

### Example 2: Quality control workflow (find hot components)

```bash
# Find all pixels with temperatures >= 80°C
python -m thermal_tuning.cli pcb_thermal_images/ quality_check/ \
  --threshold-c 80 \
  --format geotiff \
  --manifest hot_pixels_report.json

# Visualize results in QGIS (open .tif files)
```

### Example 3: Environmental monitoring with custom parameters

```bash
# Process roof/building thermal survey with atmospheric parameters
python -m thermal_tuning.cli building_thermal/ analysis/ \
  --format geotiff \
  --emissivity 0.92 \
  --distance 25.0 \
  --ambient-temp 18.5 \
  --humidity 65 \
  --manifest building_thermal_survey.json
```

### Example 4: Batch process multiple flight missions

```bash
for mission in Mission_001 Mission_002 Mission_003; do
  echo "Processing $mission..."
  python -m thermal_tuning.cli "drone_flights/$mission/thermal/" \
                               "results/$mission/" \
                               --format both \
                               --manifest "results/$mission/manifest.json"
done
```

## Python API Examples

### Example 1: Extract temperature matrices for custom analysis

```python
from thermal_tuning import ThermalExtractor
import numpy as np
from pathlib import Path

extractor = ThermalExtractor()

# Process single image
img_path = Path("thermal_survey/image_001.RJPG")
temp_matrix, metadata = extractor.extract_temperature_matrix(
    img_path,
    params={"emissivity": 0.95}
)

# Analyze
print(f"Temperature range: {temp_matrix.min():.1f}°C to {temp_matrix.max():.1f}°C")

# Find hot spots (pixels above 70°C)
hot_mask = extractor.isolate_threshold_regions(temp_matrix, min_temp=70)
print(f"Hot pixels: {np.sum(hot_mask)}")

# Compute statistics
stats = extractor.extract_statistics(temp_matrix)
print(f"Mean temperature: {stats['mean_temp']:.1f}°C")
print(f"Temperature gradient: {stats.get('max_gradient', 0):.2f} °C/pixel")
```

### Example 2: Batch process with filtering and export

```python
from thermal_tuning import BatchProcessor
from pathlib import Path

processor = BatchProcessor()

# Process directory with temperature threshold
results = processor.process_directory(
    input_dir=Path("thermal_survey/flight_001/"),
    output_dir=Path("processed/flight_001/"),
    format="geotiff",  # Spatially-referenced for QGIS
    threshold_c=60.0,  # Only export pixels >= 60°C
    params={
        "emissivity": 0.90,
        "distance": 15.0,
        "ambient_temp": 20.0,
    },
    manifest_path=Path("processed/flight_001/manifest.json"),
    verbose=True
)

# Check results
print(f"Successfully processed: {len(results['processed'])} images")
print(f"Failed: {len(results['failed'])} images")

# Access aggregate statistics
for stat in results['statistics']:
    print(f"{stat['filename']}: {stat['mean_temp']:.1f}°C")
```

### Example 3: Thermal gradient analysis (find rapid temperature changes)

```python
from thermal_tuning import ThermalExtractor
from thermal_tuning.utils import compute_thermal_gradient
import numpy as np

extractor = ThermalExtractor()

# Extract temperature
temp_matrix, _ = extractor.extract_temperature_matrix("thermal.RJPG")

# Compute spatial gradients
gradient = compute_thermal_gradient(temp_matrix, direction="both")

# Find high-gradient regions (potential defects, edges)
high_gradient_threshold = np.percentile(gradient, 95)
anomaly_mask = gradient > high_gradient_threshold

print(f"Anomaly pixels (high gradient): {np.sum(anomaly_mask)}")
print(f"Anomaly regions: {np.sum(anomaly_mask) / anomaly_mask.size * 100:.2f}%")

# Extract sub-region with anomalies
anomaly_temps = temp_matrix[anomaly_mask]
if len(anomaly_temps) > 0:
    print(f"Anomaly temperature range: {anomaly_temps.min():.1f}°C - {anomaly_temps.max():.1f}°C")
```

### Example 4: GIS workflow with GPS-aware export

```python
from thermal_tuning import ThermalExtractor, BatchProcessor
from thermal_tuning.geotiff import GeoTIFFWriter
from pathlib import Path

# Batch process thermal images with GPS preservation
processor = BatchProcessor()
results = processor.process_directory(
    input_dir=Path("drone_flight/thermal/"),
    output_dir=Path("gis_ready/"),
    format="geotiff",  # Preserves GPS coordinates in GeoTIFF
)

# Each .tif file now has GPS coordinates from EXIF
# Import into QGIS: Raster → Open as Layers
# Layer stack will be automatically georeferenced
print(f"Generated {len(results['processed'])} georeferenced thermal TIFFs")
print("Ready for import into QGIS/ArcGIS")
```

### Example 5: Visualization with colormaps

```python
from thermal_tuning import ThermalExtractor
from thermal_tuning.utils import apply_colormap
from PIL import Image
import numpy as np

extractor = ThermalExtractor()

# Extract temperature
temp_matrix, _ = extractor.extract_temperature_matrix("thermal.RJPG")

# Convert to RGB with "turbo" colormap (good for thermal)
rgb = apply_colormap(
    temp_matrix,
    colormap="turbo",
    min_temp=-20,  # Colormap range
    max_temp=80
)

# Save visualization
Image.fromarray(rgb).save("thermal_visualization.png")

# Also try other colormaps
for cmap in ["hot", "cool", "twilight", "RdYlBu_r"]:
    rgb = apply_colormap(temp_matrix, colormap=cmap)
    Image.fromarray(rgb).save(f"thermal_{cmap}.png")
```

### Example 6: Region of interest analysis

```python
from thermal_tuning import ThermalExtractor
from thermal_tuning.utils import extract_region_of_interest
import numpy as np

extractor = ThermalExtractor()
temp_matrix, _ = extractor.extract_temperature_matrix("thermal.RJPG")

# Extract specific region (e.g., component on circuit board)
# Bounds: (x_min, y_min, x_max, y_max) in pixels
component_roi = extract_region_of_interest(temp_matrix, bounds=(100, 150, 250, 300))

# Analyze component
stats = extractor.extract_statistics(component_roi)
print(f"Component {stats['filename']}:")
print(f"  Mean temp: {stats['mean_temp']:.1f}°C")
print(f"  Max temp: {stats['max_temp']:.1f}°C")
print(f"  Std dev: {stats['std_temp']:.2f}°C")

# Check for thermal hotspots within component
if stats['max_temp'] > 65:
    print("  ⚠ WARNING: Component running hot!")
```

### Example 7: Time-series thermal analysis (multiple flights over time)

```python
from thermal_tuning import BatchProcessor
from pathlib import Path
import json
from datetime import datetime

# Process thermal images from multiple drone flights over time
flights = [
    ("2024-01-15_morning", Path("flights/2024_01_15_morning/")),
    ("2024-01-15_afternoon", Path("flights/2024_01_15_afternoon/")),
    ("2024-01-16_morning", Path("flights/2024_01_16_morning/")),
]

processor = BatchProcessor()
thermal_trends = []

for flight_name, flight_path in flights:
    results = processor.process_directory(
        input_dir=flight_path,
        output_dir=Path(f"analysis/{flight_name}/"),
        manifest_path=Path(f"analysis/{flight_name}/manifest.json"),
        verbose=False
    )
    
    # Aggregate statistics
    if results["statistics"]:
        mean_temps = [s["mean_temp"] for s in results["statistics"]]
        thermal_trends.append({
            "timestamp": flight_name,
            "mean_temperature": sum(mean_temps) / len(mean_temps),
            "images_processed": len(mean_temps),
        })

# Analyze trends
print("Thermal Trends Over Time:")
for trend in thermal_trends:
    print(f"  {trend['timestamp']}: {trend['mean_temperature']:.1f}°C "
          f"({trend['images_processed']} images)")
```

## Advanced: Parallel Processing for Large Batches

```python
from thermal_tuning import ThermalExtractor
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np

def process_image(image_path):
    """Process single image (for parallel execution)."""
    extractor = ThermalExtractor()
    temp_matrix, metadata = extractor.extract_temperature_matrix(image_path)
    stats = extractor.extract_statistics(temp_matrix)
    
    # Save NumPy array
    output_path = Path("output") / f"{image_path.stem}.npy"
    np.save(output_path, temp_matrix)
    
    return stats

# Parallel batch processing
image_files = list(Path("thermal_images/").glob("*.RJPG"))

with ThreadPoolExecutor(max_workers=4) as executor:
    futures = {executor.submit(process_image, img): img for img in image_files}
    
    for future in as_completed(futures):
        img_file = futures[future]
        try:
            stats = future.result()
            print(f"✓ {img_file.name}: {stats['mean_temp']:.1f}°C")
        except Exception as e:
            print(f"✗ {img_file.name}: {e}")
```
