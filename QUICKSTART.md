# Quick Start Guide

Get thermal-tuning up and running in 5 minutes.

## Installation

```bash
pip install -e .
```

With GeoTIFF support (recommended):
```bash
pip install -e ".[geotiff]"
```

## Usage

### From Command Line

List thermal images:
```bash
python -m thermal_tuning.cli images/ --list
```

Process and extract temperature matrices:
```bash
python -m thermal_tuning.cli images/ output/
```

Export as GeoTIFF (GPS-aware):
```bash
python -m thermal_tuning.cli images/ output/ --format geotiff
```

Find hot pixels (≥60°C):
```bash
python -m thermal_tuning.cli images/ output/ --threshold-c 60 --format both
```

### From Python

```python
from thermal_tuning import ThermalExtractor, BatchProcessor
from pathlib import Path

# Extract single image
extractor = ThermalExtractor()
temp_matrix, metadata = extractor.extract_temperature_matrix("thermal.jpg")

# Get statistics
stats = extractor.extract_statistics(temp_matrix)
print(f"Mean: {stats['mean_temp']:.1f}°C")

# Batch process directory
processor = BatchProcessor()
results = processor.process_directory(
    input_dir=Path("thermal_images/"),
    output_dir=Path("output/"),
    format="both",  # NumPy + GeoTIFF
)
```

## Output Files

- **`.npy`**: NumPy arrays (temperature matrices)
- **`.tif`**: GeoTIFF files (spatially referenced, GPS-aware)
- **`_metadata.json`**: EXIF and processing parameters
- **`manifest.json`**: Batch processing summary

## Common Tasks

### Temperature Thresholding
```python
mask = extractor.isolate_threshold_regions(
    temp_matrix, 
    min_temp=50.0,  # Only pixels >= 50°C
    max_temp=80.0   # Only pixels <= 80°C
)
```

### Thermal Gradients
```python
from thermal_tuning.utils import compute_thermal_gradient
gradient = compute_thermal_gradient(temp_matrix)
# Find rapid temperature changes
high_gradient = gradient > gradient.mean() + 2 * gradient.std()
```

### Visualization
```python
from thermal_tuning.utils import apply_colormap
from PIL import Image

rgb = apply_colormap(temp_matrix, colormap="turbo")
Image.fromarray(rgb).save("thermal.png")
```

## Supported Formats

- DJI R-JPEG (`.RJPG`, `.rjpeg`)
- FLIR R-JPEG (`.JPG`, `.JPEG`)
- Standard JPEG/TIFF

## Parameters

Customize temperature conversion:

```python
params = {
    "emissivity": 0.95,      # Material emissivity (0-1)
    "distance": 8.0,         # Distance in meters
    "ambient_temp": 22.0,    # Ambient temperature (°C)
    "humidity": 60.0,        # Relative humidity (%)
}

processor.process_directory(..., params=params)
```

## Next Steps

- See [EXAMPLES.md](EXAMPLES.md) for detailed workflows
- Check [REFERENCES.md](REFERENCES.md) for tool recommendations
- Read [CONTRIBUTING.md](CONTRIBUTING.md) to contribute

## Help

```bash
python -m thermal_tuning.cli --help
```

## Troubleshooting

**GDAL not available (GeoTIFF export)?**
```bash
pip install gdal  # May require additional system libraries
```

**Import errors?**
```bash
pip install -e .  # Reinstall package
```

**Tests failing?**
```bash
pip install pytest pytest-cov
pytest tests/ -v
```

---

**Ready to process thermal images! 🔥**
