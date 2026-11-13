# Troubleshooting Guide

## Critical Red Flags from Support Team

This guide addresses the three main red flags identified during validation phase.

### Red Flag #1: "Full Radiometric Conversion from Pixel Intensity"

**Problem:** DJI R-JPEG files contain 16-bit raw thermal sensor data embedded in proprietary APP3/APP4 JPEG markers. This data CANNOT be extracted from standard JPEG libraries like PIL.

**Danger:** If libdirp.so is not available, the code previously fell back to mapping 8-bit pixel brightness (0-255) to a fixed temperature range (-40°C to 100°C). This produces completely fabricated temperatures.

**How This Was Fixed:**
1. Added explicit DJI SDK requirement checking in `validation.py`
2. `ThermalExtractor` now validates every image with exiftool before processing
3. If DJI R-JPEG is detected but SDK is unavailable, an explicit error is raised
4. No more silent fallbacks to fake temperature math

**How to Verify:**
```bash
python -c "
from thermal_tuning import ThermalExtractor
extractor = ThermalExtractor()  # strict_mode=True by default
# This will raise DJISDKNotFoundError if SDK not available
"
```

If you get an error, proceed to [Red Flag #2 Solution](#red-flag-2-sdk-missing).

---

### Red Flag #2: "Did Copilot Bundle the Linux DJI SDK?"

**Problem:** DJI's official Linux SDK binaries (libdirp.so, libv_dirp.so, libv_girp.so, libv_iirp.so, libv_list.ini v1.9) cannot be distributed via pip due to license restrictions. The code must be told where to find these files.

**Danger:** Previous implementation silently used fake pixel-intensity math if libdirp.so wasn't found.

**How This Was Fixed:**
1. Created `dji_sdk.py` with ctypes bindings to libdirp.so
2. Added explicit error raising if SDK not found (no silent fallback)
3. `ImageFormatDetector.validate_dji_sdk_available()` searches standard paths
4. Provides helpful error message with installation instructions

**How to Fix - DJI SDK Setup:**

#### Step 1: Download from Official Source
```bash
# Visit: https://www.dji.com/support/downloads
# Search for "DJI Thermal SDK"
# Accept license agreement
# Download "DJI Thermal SDK - Linux" (v1.9)
```

#### Step 2: Extract and Place Files
```bash
unzip dji_thermal_sdk_*.zip
cd dji_thermal_sdk_*/lib/linux

# Copy to system library path (recommended)
sudo cp *.so /usr/local/lib/
sudo ldconfig

# OR copy to project folder
mkdir -p ~/dji_thermal_sdk/lib/linux
cp *.so ~/dji_thermal_sdk/lib/linux/
```

#### Step 3: Verify Installation
```bash
# Method 1: Check if files are in system path
ls -la /usr/local/lib/libdirp.so

# Method 2: Test Python loading
python -c "import ctypes; ctypes.CDLL('/usr/local/lib/libdirp.so'); print('✓ SDK loaded')"

# Method 3: Use ThermalExtractor
python -c "from thermal_tuning import ThermalExtractor; e = ThermalExtractor(); print('✓ Ready to process')"
```

**If Files Are in Non-Standard Location:**
```python
from pathlib import Path
from thermal_tuning import ThermalExtractor

extractor = ThermalExtractor(dji_sdk_path=Path("/path/to/sdk/lib"))
```

---

### Red Flag #3: "Did Copilot Verify GDAL for GeoTIFF?"

**Problem:** GeoTIFF export requires GDAL for proper geospatial referencing. Without GDAL, the code previously fell back to PIL, which strips all WGS84 coordinates. Output TIFFs would look like valid image files but contain no GPS data.

**Danger:** In GIS software (QGIS/ArcGIS), these TIFFs would have no geographic location and couldn't be used for spatial analysis.

**How This Was Fixed:**
1. `GeoTIFFWriter` now raises explicit error if GDAL unavailable (strict_mode=True by default)
2. Metadata validation includes GDAL availability check
3. No more silent fallback to PIL

**How to Fix - GDAL Installation:**

#### Ubuntu/Debian
```bash
sudo apt-get update
sudo apt-get install gdal-bin libgdal-dev python3-gdal
pip install gdal
```

#### macOS
```bash
brew install gdal
pip install gdal
```

#### Verify Installation
```bash
# Method 1: Check command-line tools
gdalinfo --version

# Method 2: Check Python bindings
python -c "from osgeo import gdal; print(f'✓ GDAL {gdal.__version__}')"

# Method 3: Test GeoTIFFWriter
python -c "from thermal_tuning import GeoTIFFWriter; w = GeoTIFFWriter(); print('✓ GeoTIFF ready')"
```

---

## Pre-Processing Validation Checklist

**Before processing your 20 real DJI R-JPEGs, run this complete validation:**

```bash
python << 'EOF'
from pathlib import Path
from thermal_tuning import validate_before_processing

# List your image files
image_dir = Path("path/to/your/thermal/images")
images = sorted(image_dir.glob("*.RJPG")) + sorted(image_dir.glob("*.jpg"))

if not images:
    print(f"❌ No thermal images found in {image_dir}")
    exit(1)

print(f"Found {len(images)} thermal image(s)")

# Run validation (raises errors if anything fails)
try:
    validate_before_processing(images)
    print("\n✅ All validations passed! Ready to process real data.")
except Exception as e:
    print(f"\n❌ Validation failed:\n{e}")
    exit(1)
EOF
```

---

## Common Error Messages and Solutions

### Error: `DJISDKNotFoundError: DJI Thermal SDK binaries not found`

**Cause:** libdirp.so not found in any standard location.

**Solution:**
1. Verify DJI SDK is downloaded and extracted
2. Copy .so files to `/usr/local/lib/`:
   ```bash
   sudo cp ~/Downloads/dji_thermal_sdk_v1.9/lib/linux/*.so /usr/local/lib/
   sudo ldconfig
   ```
3. Test: `python -c "import ctypes; ctypes.CDLL('/usr/local/lib/libdirp.so')"`
4. Try again

### Error: `ThermalImageValidationError: Could not determine thermal image type`

**Cause:** Image is not a recognized DJI R-JPEG or FLIR radiometric JPEG.

**Solution:**
1. Verify image is from a DJI thermal camera
2. Check file extension (.RJPG for DJI)
3. Use exiftool to inspect EXIF data:
   ```bash
   exiftool your_image.RJPG | head -20
   ```
4. Look for "DJI" or "Zenmuse" in Make/Model fields

### Error: `GDALRequiredError: GDAL not installed`

**Cause:** GDAL/osgeo bindings not available.

**Solution:**
```bash
# Ubuntu/Debian
sudo apt-get install gdal-bin libgdal-dev python3-gdal
pip install gdal

# macOS
brew install gdal
pip install gdal
```

### Error: `OSError: libdirp.so: cannot open shared object file`

**Cause:** libdirp.so found but dependencies missing (companion .so files or libc version mismatch).

**Solution:**
1. Verify all companion files are copied:
   ```bash
   ls -la /usr/local/lib/libv_*.so
   ```
2. Check Linux compatibility:
   ```bash
   ldd /usr/local/lib/libdirp.so
   ```
3. Ensure 64-bit version on 64-bit Linux
4. Try running in Docker if architecture mismatch

---

## Temperature Accuracy Verification

To verify that temperatures are accurate (not fabricated), check metadata:

```python
from thermal_tuning import ThermalExtractor
from pathlib import Path

extractor = ThermalExtractor()
image_path = Path("your_thermal_image.RJPG")

temp_matrix, metadata = extractor.extract_temperature_matrix(image_path)

# Check if temperatures were extracted with SDK
print(f"Is Accurate: {metadata['is_accurate']}")
print(f"Method: {metadata['extraction_method']}")

# If is_accurate=False, temperatures are approximations
if not metadata['is_accurate']:
    print("⚠️ WARNING: Using PIL fallback - temperatures are NOT accurate!")
```

**Expected Output (if SDK is available):**
```
Is Accurate: True
Method: DJI Thermal SDK (libdirp.so) - ACCURATE
```

**WARNING Output (if SDK is missing):**
```
Is Accurate: False
Method: PIL fallback (APPROXIMATE - SDK unavailable)
⚠️ WARNING: Using PIL fallback - temperatures are NOT accurate!
```

---

## GIS Output Verification

To verify GeoTIFF files are properly georeferenced:

```bash
# Using GDAL/osgeo
gdalinfo output_file.tif | grep -A5 "Geotransform"

# Using QGIS/ArcGIS
# Import the .tif file - it should appear in correct geographic location
```

**Properly Georeferenced Output:**
```
Geotransform = (longitude, pixel_width, 0, latitude, 0, -pixel_height)
```

**If Output Has No Geotransform (GDAL fallback):**
```
Geotransform = (0.0, 1.0, 0.0, height, 0.0, -1.0)
```
This means GPS coordinates were lost and output is useless for GIS.

---

## If You Still Have Issues

1. **Check exact error message** - includes which component failed
2. **Verify all prerequisites:** Run validation checklist above
3. **Check exiftool installation:** `exiftool -ver`
4. **Check DJI SDK files:** `ls /usr/local/lib/libv_*.so`
5. **Check GDAL installation:** `python -c "from osgeo import gdal"`
6. **Provide error output** when asking for support - includes:
   - Full error message with traceback
   - Output of validation checklist
   - `exiftool -j your_image.RJPG` (first 500 chars)
   - Python version and OS info
