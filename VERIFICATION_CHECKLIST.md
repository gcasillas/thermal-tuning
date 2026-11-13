# Pre-Processing Verification Checklist

## Critical: Before Processing Your 20 Real DJI R-JPEGs

This checklist verifies that all three critical red flags from the support team have been fixed and validated.

---

## ✅ Checklist Item 1: DJI R-JPEG Format Validation

**What was fixed:** Previously, code could silently fall back to fake pixel-intensity math (0-255 → temperature) instead of using real DJI SDK.

**How it's fixed now:**
- `ImageFormatDetector` uses exiftool to inspect EXIF data
- Confirms file is from actual DJI camera (checks Make/Model fields)
- Raises explicit error if validation fails (NO silent fallbacks)

**Run this verification:**

```bash
# 1. Install exiftool (required)
sudo apt-get update
sudo apt-get install libimage-exiftool-perl

# 2. Test one of your real DJI R-JPEGs
exiftool your_thermal_image.RJPG | head -20

# 3. Look for these markers in output:
# - Make: DJI
# - Model: Contains "Zenmuse" or "DJI"
# - Software: Contains "DJI"

# If you DON'T see these markers, the file is NOT a genuine DJI R-JPEG!
```

**Expected output (should see DJI markers):**
```
Make                            : DJI
Model                           : Zenmuse H20T
Software                        : DJI XYZ v1.9.0
```

**✓ Verification passed if:** You see DJI in Make/Model/Software fields

---

## ✅ Checklist Item 2: DJI Thermal SDK Integration

**What was fixed:** Code previously had no ctypes bindings to libdirp.so and would silently use fake math if SDK not found.

**How it's fixed now:**
- `dji_sdk.py` provides ctypes bindings to official DJI Thermal SDK
- `ThermalExtractor` searches standard SDK locations
- Raises explicit `DJISDKBindingError` if SDK missing (NO silent fallback)

### Step 1: Verify DJI SDK is Downloaded

```bash
# Check if you have extracted the DJI Thermal SDK
# Look for these files:
# - libdirp.so (CRITICAL - core radiometric decoder)
# - libv_dirp.so, libv_girp.so, libv_iirp.so (companion libraries)
# - libv_list.ini (configuration)

# If you downloaded but haven't extracted yet:
unzip dji_thermal_sdk_*.zip
ls dji_thermal_sdk_*/lib/linux/
# You should see all .so files and .ini file
```

### Step 2: Install SDK Binaries

**Option A: System-wide installation (RECOMMENDED)**
```bash
# Copy .so files to system library path
cd ~/dji_thermal_sdk_*/lib/linux/  # Navigate to extracted folder
sudo cp *.so /usr/local/lib/
sudo ldconfig

# Verify installation
ls -la /usr/local/lib/libdirp.so
# Should show: -rw-r--r-- ... /usr/local/lib/libdirp.so
```

**Option B: Project-local installation**
```bash
# Copy SDK files into your project
mkdir -p ~/thermal-tuning/libs/dji_sdk
cd ~/dji_thermal_sdk_*/lib/linux/
cp *.so ~/thermal-tuning/libs/dji_sdk/

# Then use in Python:
from thermal_tuning import ThermalExtractor
from pathlib import Path
extractor = ThermalExtractor(dji_sdk_path=Path("libs/dji_sdk"))
```

### Step 3: Verify SDK Loading

**Test 1: System library check**
```bash
# Verify .so files are in system path
python -c "import ctypes; ctypes.CDLL('/usr/local/lib/libdirp.so'); print('✓ libdirp.so accessible')"
```

**Test 2: Test Python integration**
```bash
# Try loading through ThermalExtractor
python << 'EOF'
from thermal_tuning import ThermalExtractor, DJISDKNotFoundError

try:
    extractor = ThermalExtractor(strict_mode=True)
    print("✓ DJI SDK loaded successfully")
    print(f"  SDK object: {extractor.dji_sdk}")
except DJISDKNotFoundError as e:
    print(f"✗ DJI SDK NOT found: {e}")
except Exception as e:
    print(f"✗ Error: {e}")
EOF
```

**Expected successful output:**
```
✓ DJI SDK loaded successfully
  SDK object: <thermal_tuning.dji_sdk.DJIThermalSDK object at 0x...>
```

**If you see `✗ DJI SDK NOT found`:**
1. Verify files in `/usr/local/lib/`: `ls -la /usr/local/lib/libv_*.so`
2. Run `sudo ldconfig` to update library cache
3. Check for architecture mismatch (32-bit vs 64-bit): `file /usr/local/lib/libdirp.so`
4. Try Docker if native Linux version incompatible

**✓ Verification passed if:** Python successfully loads ThermalExtractor without SDK errors

---

## ✅ Checklist Item 3: GDAL/GeoTIFF Georeferencing

**What was fixed:** Code previously fell back to PIL for GeoTIFF export, stripping all geographic coordinates.

**How it's fixed now:**
- `GeoTIFFWriter` requires GDAL with strict_mode=True (default)
- Raises explicit `GDALRequiredError` if GDAL not installed (NO silent fallback)
- Without GDAL, GeoTIFFs lose all GPS data and are useless for GIS

### Step 1: Install GDAL

```bash
# Ubuntu/Debian
sudo apt-get update
sudo apt-get install gdal-bin libgdal-dev python3-gdal

# macOS
brew install gdal

# Then install Python bindings
pip install gdal
```

### Step 2: Verify GDAL Installation

**Test 1: Command-line tools**
```bash
gdalinfo --version
# Expected: GDAL X.X.X, released YYYY/MM/DD
```

**Test 2: Python bindings**
```bash
python -c "from osgeo import gdal; print(f'✓ GDAL {gdal.__version__}')"
```

**Test 3: Test GeoTIFFWriter**
```bash
python << 'EOF'
from thermal_tuning import GeoTIFFWriter, GDALRequiredError
import numpy as np
from pathlib import Path

try:
    writer = GeoTIFFWriter(strict_mode=True)
    print("✓ GDAL/GeoTIFF support available")
    
    # Test writing a dummy GeoTIFF
    temp_matrix = np.random.randn(100, 100).astype(np.float32)
    writer.write(
        Path("/tmp/test.tif"),
        temp_matrix,
        metadata={"test": "data"},
        geotransform=(0.0, 0.1, 0.0, 90.0, 0.0, -0.1)
    )
    
    # Check file exists and has geospatial data
    import subprocess
    result = subprocess.run(["gdalinfo", "/tmp/test.tif"], capture_output=True, text=True)
    if "Geotransform" in result.stdout and "0.1" in result.stdout:
        print("✓ GeoTIFF includes proper geospatial transform")
    else:
        print("✗ GeoTIFF may lack geospatial data")
        
except GDALRequiredError as e:
    print(f"✗ GDAL NOT available: {e}")
except Exception as e:
    print(f"✗ Error: {e}")
EOF
```

**Expected successful output:**
```
✓ GDAL/GeoTIFF support available
✓ GeoTIFF includes proper geospatial transform
```

**✓ Verification passed if:** GeoTIFFWriter loads and test GeoTIFF contains geospatial data

---

## 🔄 FULL VALIDATION BEFORE PROCESSING 20 REAL IMAGES

Run this comprehensive validation with your actual DJI R-JPEG files:

```bash
python << 'EOF'
from pathlib import Path
from thermal_tuning import validate_before_processing

# Point to your actual thermal images
image_dir = Path("path/to/your/images")
images = sorted(image_dir.glob("*.RJPG"))

if not images:
    print(f"❌ No .RJPG files found in {image_dir}")
    # Also try .jpg
    images = sorted(image_dir.glob("*.jpg"))

if not images:
    print(f"❌ Still no thermal images found!")
    exit(1)

print(f"\nFound {len(images)} thermal image(s)")
print(f"Validating first 5: {[img.name for img in images[:5]]}")

# Run full validation (raises explicit errors if anything fails)
try:
    validate_before_processing(images[:5])  # Test on first 5
    print("\n✅ SUCCESS: All validations passed!")
    print("   Your system is ready to process all 20 images with ACCURATE temperatures.")
except Exception as e:
    print(f"\n❌ VALIDATION FAILED:\n{e}\n")
    exit(1)
EOF
```

---

## ⚠️ RED FLAG VERIFICATION SUMMARY

Run this to show validation status for all three red flags:

```bash
python << 'EOF'
print("\n" + "="*70)
print("THERMAL TUNING - RED FLAG VERIFICATION REPORT")
print("="*70 + "\n")

# Red Flag #1: exiftool available
print("🚨 RED FLAG #1: DJI R-JPEG Format Validation")
try:
    import subprocess
    subprocess.run(["exiftool", "-ver"], capture_output=True, check=True)
    print("✅ exiftool installed and working")
except:
    print("❌ exiftool NOT available - install: sudo apt-get install libimage-exiftool-perl")

# Red Flag #2: DJI SDK available
print("\n🚨 RED FLAG #2: DJI Thermal SDK Integration (libdirp.so)")
from pathlib import Path
sdk_found = False
for path in [Path("/usr/local/lib"), Path("/usr/lib"), Path.home() / "dji_thermal_sdk/lib/linux"]:
    if (path / "libdirp.so").exists():
        print(f"✅ DJI SDK found at: {path}")
        sdk_found = True
        break
if not sdk_found:
    print("❌ DJI SDK NOT found - download from DJI Download Center and install to /usr/local/lib/")

# Red Flag #3: GDAL available
print("\n🚨 RED FLAG #3: GDAL/GeoTIFF Georeferencing")
try:
    from osgeo import gdal
    print(f"✅ GDAL installed: version {gdal.__version__}")
except ImportError:
    print("❌ GDAL NOT available - install: sudo apt-get install gdal-bin libgdal-dev python3-gdal")

print("\n" + "="*70)
print("Fix any ❌ items above before processing real thermal data!")
print("="*70 + "\n")
EOF
```

---

## 🎯 Temperature Accuracy Verification

After processing, verify that temperatures are ACCURATE (not fallback approximations):

```bash
python << 'EOF'
from thermal_tuning import ThermalExtractor, GeoTIFFWriter
from pathlib import Path

# Process one real thermal image
extractor = ThermalExtractor(strict_mode=False)  # Allow fallback but show warnings
image_path = Path("your_thermal_image.RJPG")

temp_matrix, metadata = extractor.extract_temperature_matrix(image_path)

print("\nTEMPERATURE ACCURACY CHECK:")
print(f"  Is Accurate: {metadata['is_accurate']}")
print(f"  Extraction Method: {metadata['extraction_method']}")
print(f"  Temperature Range: {temp_matrix.min():.1f}°C to {temp_matrix.max():.1f}°C")

if metadata['is_accurate']:
    print("\n✅ GOOD: Using DJI SDK - temperatures are ACCURATE")
else:
    print("\n⚠️  WARNING: Using PIL fallback - temperatures are NOT accurate!")
    print("   Fix: Ensure DJI SDK (libdirp.so) is installed and findable")
EOF
```

---

## 📋 Final Pre-Processing Checklist

Before you process your 20 real thermal images, check all boxes:

- [ ] exiftool installed: `exiftool -ver`
- [ ] One real RJPG confirmed with DJI markers: `exiftool your_image.RJPG | grep -i dji`
- [ ] DJI SDK binaries in `/usr/local/lib/`: `ls /usr/local/lib/libdirp.so libv_*.so`
- [ ] libdirp.so loads in Python: `python -c "import ctypes; ctypes.CDLL('/usr/local/lib/libdirp.so')"`
- [ ] ThermalExtractor loads without errors: Check "Verification passed" above
- [ ] GDAL installed: `gdalinfo --version`
- [ ] Python GDAL works: `python -c "from osgeo import gdal; print(gdal.__version__)"`
- [ ] GeoTIFFWriter loads without errors: Check "Verification passed" above
- [ ] Full validation passes on first 5 images: `python validate_before_processing(images[:5])`
- [ ] Temperature accuracy check shows "DJI SDK": Shows "✅ GOOD: Using DJI SDK"

**ALL BOXES CHECKED?** ✅ You are ready to process all 20 real DJI thermal images with ACCURATE temperatures and proper GPS-preserved GeoTIFFs!

---

## 🆘 If Anything Fails

1. **Check TROUBLESHOOTING.md** - Comprehensive guide for all known issues
2. **Run the Red Flag Verification Report** (above) - Shows which component failed
3. **Provide error output** to support team with:
   - Full error message and traceback
   - Red Flag Verification Report output
   - `exiftool -j your_image.RJPG | head -100` (first 100 chars)
   - `python --version` and `uname -a` (system info)

---

## 📚 Documentation References

- **README.md** - Features and prerequisites overview
- **QUICKSTART.md** - Installation and basic usage
- **DJI_SDK_SETUP.md** (in README) - Step-by-step SDK installation
- **TROUBLESHOOTING.md** - Complete troubleshooting guide
- **This file (VERIFICATION.md)** - Pre-processing validation checklist

---

**Date Verified:** $(date)
**Thermal Tuning Version:** 0.1.0+critical-fixes
**Status:** Ready for production thermal analysis
