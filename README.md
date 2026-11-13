# thermal-tuning

**⚠️ CRITICAL: This tool requires the official DJI Thermal SDK and GDAL for accurate results. See [Prerequisites](#prerequisites) before use.**

Automated batch processing for thermal imagery. Extract temperature matrices from radiometric JPEGs, compute statistical profiles, and export GeoTIFFs with GPS preservation.

## ⚠️ IMPORTANT NOTICES

### Radiometric Accuracy Requires DJI SDK
DJI R-JPEG files embed **16-bit raw thermal sensor data** in proprietary APP3/APP4 JPEG markers. Only the official **DJI Thermal SDK (`libdirp.so` on Linux)** can correctly decode this data.

**WITHOUT the DJI SDK, this tool will produce completely fabricated temperature values** by falling back to pixel-intensity mapping (0-255 → temperature range).

### GeoTIFF Accuracy Requires GDAL
Proper GeoTIFF export with GPS georeferencing REQUIRES GDAL. Without GDAL, the tool will strip all geographic coordinates, making output unusable for GIS analysis in QGIS/ArcGIS.

### Validation is Mandatory
Before processing real thermal data, this tool validates:
1. ✓ Files are authentic DJI R-JPEGs (via exiftool EXIF inspection)
2. ✓ DJI Thermal SDK is available and loadable
3. ✓ GDAL is installed for GeoTIFF export

If validation fails, explicit errors are raised (no silent fallbacks).

## Prerequisites

### Required
- **Python 3.8+**
- **exiftool** (for EXIF validation)
  - Ubuntu/Debian: `sudo apt-get install libimage-exiftool-perl`
  - macOS: `brew install exiftool`

### For DJI R-JPEG Processing (Strongly Recommended)
- **DJI Thermal SDK** (official binaries required)
  - Download from [DJI Download Center](https://www.dji.com/support/downloads)
  - See [DJI SDK Setup](#dji-sdk-setup) below

### For GeoTIFF Export with GPS (Strongly Recommended)
- **GDAL** with Python bindings
  - Ubuntu/Debian: `sudo apt-get install gdal-bin libgdal-dev python3-gdal`
  - macOS: `brew install gdal && pip install gdal`

## Features

### 🔥 Automated Batch Processing Pipelines
Instead of manually clicking through single images in a GUI, use Python scripts to parse folders of radiometric JPEGs (`.RJPG`, `.JPEG`) and process them programmatically.

### 📊 Matrix Data Extraction
Pull full 2D temperature matrices into NumPy arrays (`float32`) to:
- Compute statistical thermal profiles (min, max, mean, std, median)
- Spot temperature gradients and anomalies
- Isolate specific temperature thresholds programmatically

### 🗺️ GIS & Orthomosaic Workflows
Batch-convert DJI thermal frames into 32-bit temperature GeoTIFFs while:
- Preserving GPS EXIF data for spatial mapping
- Maintaining radiometric calibration parameters (emissivity, distance, ambient temp)
- Ready for analysis in QGIS, ArcGIS, or custom spatial tools

## Installation

### Basic Installation

```bash
pip install -e .
```

### With GeoTIFF Support (Recommended)

```bash
pip install -e ".[geotiff]"
```

### With Visualization Support

```bash
pip install -e ".[visualization]"
```

## DJI SDK Setup

### Step 1: Download DJI Thermal SDK
1. Visit [DJI Download Center](https://www.dji.com/support/downloads)
2. Find **DJI Thermal SDK** (v1.9 current)
3. Download Linux package and accept license agreement

### Step 2: Extract and Place Binaries
```bash
# Extract the downloaded zip
unzip dji_thermal_sdk_*.zip

# Navigate to Linux lib folder
cd dji_thermal_sdk_*/lib/linux

# Copy .so files to system library path (option 1 - recommended)
sudo cp *.so /usr/local/lib/
sudo ldconfig

# OR copy to project folder (option 2)
mkdir -p ~/dji_thermal_sdk/lib/linux
cp *.so ~/dji_thermal_sdk/lib/linux/
```

### Step 3: Verify Installation
```bash
# Check if libdirp.so is accessible
python -c "from thermal_tuning import ImageFormatDetector; d = ImageFormatDetector(); print('✓ DJI SDK ready')"
```

## Quick Start

### Command-Line Usage

#### Validate thermal images BEFORE processing
```bash
python -m thermal_tuning.cli input_dir/ output_dir/ --validate-only
```

#### Process all images (save as NumPy arrays)
```bash
python -m thermal_tuning.cli input_dir/ output_dir/
```

#### Export as GeoTIFF with GPS preservation
```bash
python -m thermal_tuning.cli input_dir/ output_dir/ --format geotiff
```

#### Apply temperature threshold (only pixels ≥ 40°C)
```bash
python -m thermal_tuning.cli input_dir/ output_dir/ --threshold-c 40
```

#### Generate processing manifest with statistics
```bash
python -m thermal_tuning.cli input_dir/ output_dir/ \
  --format both \
  --manifest results.json
```

#### Customize environmental parameters
```bash
python -m thermal_tuning.cli input_dir/ output_dir/ \
  --emissivity 0.95 \
  --distance 10 \
  --ambient-temp 25 \
  --humidity 60
```

### Python Library Usage

#### Extract temperature matrix from single image
```python
from thermal_tuning import ThermalExtractor
import numpy as np

extractor = ThermalExtractor()

# Extract temperature data
temp_matrix, metadata = extractor.extract_temperature_matrix(
    "thermal_image.RJPG",
    params={"emissivity": 0.98, "distance": 5.0}
)

# Temperature matrix is float32, units: Celsius
print(f"Shape: {temp_matrix.shape}")
print(f"Min temp: {np.min(temp_matrix):.1f}°C")
print(f"Max temp: {np.max(temp_matrix):.1f}°C")

# Get statistics
stats = extractor.extract_statistics(temp_matrix)
print(stats)
# {'min_temp': -10.5, 'max_temp': 85.3, 'mean_temp': 22.1, ...}
```

#### Isolate hot regions (temperature thresholding)
```python
# Find all pixels >= 60°C
hot_mask = extractor.isolate_threshold_regions(
    temp_matrix,
    min_temp=60.0
)

# Access hot pixel locations
hot_pixels = np.argwhere(hot_mask)
print(f"Found {len(hot_pixels)} hot pixels")

# Extract submatrix of hot region
hot_region = temp_matrix[hot_mask]
print(f"Hot region statistics: mean={np.mean(hot_region):.1f}°C")
```

#### Batch process a directory
```python
from thermal_tuning import BatchProcessor
from pathlib import Path

processor = BatchProcessor()

results = processor.process_directory(
    input_dir=Path("thermal_images/"),
    output_dir=Path("output/"),
    format="both",  # Save both .npy and GeoTIFF
    threshold_c=40.0,  # Only include pixels >= 40°C
    params={
        "emissivity": 0.95,
        "distance": 8.0,
        "ambient_temp": 22.0,
    },
    manifest_path=Path("processing_manifest.json")
)

print(f"Processed: {len(results['processed'])}")
print(f"Failed: {len(results['failed'])}")
```

#### Export to GeoTIFF with GPS metadata
```python
from thermal_tuning import ThermalExtractor
from thermal_tuning.geotiff import GeoTIFFWriter

extractor = ThermalExtractor()
writer = GeoTIFFWriter()

# Extract temperature and metadata
temp_matrix, metadata = extractor.extract_temperature_matrix("thermal.RJPG")

# Export as GeoTIFF (preserves GPS EXIF data if available)
writer.write(
    output_path="output.tif",
    temp_matrix=temp_matrix,
    metadata=metadata,
    crs="EPSG:4326"  # WGS84
)
```

#### Compute and visualize temperature gradients
```python
from thermal_tuning.utils import compute_thermal_gradient
import numpy as np

# Compute spatial gradient
gradient = compute_thermal_gradient(temp_matrix, direction="both")

# Find high-gradient areas (rapid temperature changes)
high_gradient_mask = gradient > np.percentile(gradient, 95)
print(f"High-gradient pixels: {np.sum(high_gradient_mask)}")
```

#### Apply color visualization
```python
from thermal_tuning.utils import apply_colormap
from PIL import Image

# Convert temperature data to RGB using "turbo" colormap
rgb = apply_colormap(
    temp_matrix,
    colormap="turbo",
    min_temp=-40,
    max_temp=100
)

# Save as image
Image.fromarray(rgb).save("thermal_visualization.png")
```

## Data Formats

### Input: Thermal Images
- **DJI R-JPEG**: `.RJPG`, `.rjpeg` (recommended)
- **FLIR R-JPEG**: `.JPG`, `.JPEG` (with radiometric data)
- **Standard JPEG/TIFF**: Supported with standard intensity→temperature conversion

### Output Formats

#### NumPy Arrays (`.npy`)
- 2D float32 arrays
- Direct access to raw temperature data
- Efficient for batch statistical analysis
- Load: `np.load("matrix.npy")`

#### GeoTIFF (`.tif`)
- 32-bit single-band raster
- Spatial reference system (WGS84)
- GPS coordinates preserved from EXIF
- Compatible with QGIS, ArcGIS, R, Python spatial libraries
- Metadata preserved (emissivity, distance, ambient temp)

#### Metadata JSON (`.json`)
- EXIF data (GPS, camera model, timestamp)
- Processing parameters (emissivity, distance, ambient temp)
- Statistics (min/max/mean/std temperature, gradients)

#### Processing Manifest (`.json`)
- Summary of batch processing
- List of successful/failed outputs
- Aggregate statistics across all images

## Architecture

```
thermal_tuning/
├── __init__.py              # Public API exports
├── extractor.py             # ThermalExtractor: single image processing
├── processor.py             # BatchProcessor: batch workflow pipelines
├── geotiff.py               # GeoTIFFWriter: spatial export
├── utils.py                 # Helper functions (file discovery, gradients, colormaps)
└── cli.py                   # Command-line interface
```

### Key Classes

**ThermalExtractor**
- `extract_temperature_matrix(image_path, params)` → (temperature_array, metadata)
- `extract_statistics(temp_matrix)` → dict with min/max/mean/gradients
- `isolate_threshold_regions(temp_matrix, min_temp, max_temp)` → boolean mask

**BatchProcessor**
- `process_directory(input_dir, output_dir, format, threshold_c, ...)` → results dict
- Supports multiple output formats (NPY, GeoTIFF, both)
- Generates manifest with aggregate statistics

**GeoTIFFWriter**
- `write(output_path, temp_matrix, metadata, crs, geotransform)`
- Preserves GPS coordinates from EXIF
- GDAL-backed with PIL fallback

## Configuration & Parameters

### Environmental Parameters
Control radiometric temperature calculation:

| Parameter | Default | Range | Description |
|-----------|---------|-------|-------------|
| `emissivity` | 0.98 | 0.0-1.0 | Material thermal emissivity |
| `distance` | 5.0 m | 0.5-100 | Object distance from camera |
| `ambient_temp` | 20°C | -40-60 | Ambient temperature |
| `humidity` | 50% | 0-100 | Relative humidity |
| `reflected_temp` | 20°C | -40-60 | Reflected temperature |

Pass custom parameters to override defaults:

```python
params = {
    "emissivity": 0.92,
    "distance": 10.0,
    "ambient_temp": 25.0,
}
results = processor.process_directory(..., params=params)
```

## Supported Workflows

### 1. Research & Analysis
Extract raw temperature matrices for custom statistical analysis, thermal profiling, or machine learning:

```python
import numpy as np
from thermal_tuning import ThermalExtractor

extractor = ThermalExtractor()
temp_matrix, _ = extractor.extract_temperature_matrix("image.RJPG")

# Custom analysis
hot_pixels = temp_matrix[temp_matrix > 50]
gradient = np.gradient(temp_matrix)
```

### 2. Quality Control
Automate thermal inspection workflows with temperature thresholds:

```bash
python -m thermal_tuning.cli production_images/ output/ \
  --threshold-c 80 \
  --format geotiff \
  --manifest inspection_results.json
```

### 3. GIS Integration
Export georeferenced thermal data for mapping and spatial analysis in QGIS:

```bash
python -m thermal_tuning.cli drone_thermal_flights/ geotiffs/ \
  --format geotiff \
  --emissivity 0.95
```

Load in QGIS: File → Open → Select `.tif` files (layers automatically stacked with GPS coords)

### 4. Thermal Reporting
Generate reports with statistics and visualizations:

```python
results = processor.process_directory(...)
manifest = results["statistics"]

for stat in manifest:
    print(f"{stat['filename']}: {stat['mean_temp']:.1f}°C (σ={stat['std_temp']:.2f})")
```

## Development

### Running Tests
```bash
pytest tests/ -v
```

### Code Quality
```bash
black thermal_tuning/
flake8 thermal_tuning/
mypy thermal_tuning/
```

## References & Tools

This project integrates with and references:

- **DJI Thermal Analysis Tool 3 (DTAT 3)**: Inspiration for parameter handling
- **IRimage-UAV**: GeoTIFF export and GPS preservation techniques
- **DJI Thermal SDK**: Low-level radiometric processing concepts
- **FLIR Thermal Studio**: Statistical analysis patterns
- **GDAL/OGR**: Geospatial raster I/O

For additional thermal imaging tools and resources, see [REFERENCES.md](REFERENCES.md).

## License

MIT License - See [LICENSE](LICENSE) file for details

## Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## Citation

If you use thermal-tuning in research, please cite:

```bibtex
@software{thermal_tuning_2024,
  title={thermal-tuning: Automated Batch Processing for Thermal Imagery},
  author={Casillas, G.},
  year={2024},
  url={https://github.com/gcasillas/thermal-tuning}
}
```

## Acknowledgments

Thanks to the thermal imaging and open-source GIS communities for tools, documentation, and inspiration.