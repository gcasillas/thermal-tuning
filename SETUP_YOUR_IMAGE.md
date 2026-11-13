# SETUP & RESOLUTION GUIDE FOR YOUR DJI THERMAL IMAGE

## ✅ GOOD NEWS: Your Image is VALID and GENUINE!

Your test image **`DJI_20261029113942_0023_T.JPG`** has been verified:

```
✅ Format: Genuine DJI R-JPEG (M4T thermal camera)
✅ GPS Data: 33°52'34.52"N, 117°55'6.35"W at 58.6m elevation
✅ Embedded Thermal Payload: Yes (655,360 bytes of 16-bit sensor data)
✅ Camera Serial: 8AVSN1A42AA0C0
✅ Drone Model: DJI M4T
✅ Image Size: 1280×1024 pixels
```

---

## ⚠️ CURRENT ISSUE: DJI SDK Not Installed

When we tried to process your image, the system detected that the **DJI Thermal SDK is missing** and gave this warning:

```
Warning: DJI SDK not available, using fallback (APPROXIMATE)
WARNING: Using PIL fallback - temperatures are APPROXIMATE!
```

**This means your image is perfect, but we need the proprietary DJI binaries to decode it properly.**

---

## 🔧 HOW TO FIX IT: Install DJI Thermal SDK (3 Steps)

### Step 1: Download the SDK from DJI
1. Go to **[https://www.dji.com/en/downloads](https://www.dji.com/en/downloads)**
2. Search for **"Thermal SDK"** or look for **"DJI Thermal SDK"**
3. Download the **Linux version** (usually named `dji_thermal_sdk_v*.zip`)
4. Accept the end-user license agreement

### Step 2: Upload to Codespace
1. Drag and drop the downloaded `.zip` file into the VS Code file explorer on the left
2. Drop it directly into `/workspaces/thermal-tuning/` directory
3. You should see the `.zip` file appear in the file list

### Step 3: Extract and Install
```bash
cd /workspaces/thermal-tuning

# Unzip the SDK (adjust filename if yours is different)
unzip dji_thermal_sdk_v*.zip

# Navigate to Linux libraries
cd dji_thermal_sdk_*/lib/linux

# Copy all .so files to system library path
sudo cp *.so /usr/local/lib/

# If there's a .ini file, copy that too
sudo cp *.ini /usr/local/lib/ 2>/dev/null || true

# Update library cache
sudo ldconfig

# Verify installation
ls -lah /usr/local/lib/libdirp.so*
```

---

## ✅ VERIFY INSTALLATION

After installing, run this verification:

```bash
cd /workspaces/thermal-tuning

python -m thermal_tuning.cli thermal_images/ output/ --format npy
```

**Expected output (SUCCESS):**
```
[1/1] Processing DJI_20261029113942_0023_T.JPG
Validating thermal image format: DJI_20261029113942_0023_T.JPG... ✓ DJI_R_JPEG
✓ DJI SDK available - using accurate radiometric decoding
Processing complete: 1 succeeded, 0 failed
```

**Output files:**
```
output/
├── DJI_20261029113942_0023_T.JPG.npy          # Temperature matrix (NumPy array)
└── DJI_20261029113942_0023_T.JPG_metadata.json # EXIF + processing params
```

---

## 📊 WHAT YOU'LL GET WITH SDK INSTALLED

### Accurate Temperature Matrix
```python
from thermal_tuning import ThermalExtractor

extractor = ThermalExtractor()
temp_matrix, metadata = extractor.extract_temperature_matrix(
    "thermal_images/DJI_20261029113942_0023_T.JPG"
)

print(f"Is Accurate: {metadata['is_accurate']}")
# Output: Is Accurate: True (using official DJI SDK)

print(f"Temperature Range: {temp_matrix.min():.1f}°C to {temp_matrix.max():.1f}°C")
print(f"Mean Temperature: {temp_matrix.mean():.1f}°C")
```

### Temperature Statistics
```python
stats = extractor.extract_statistics(temp_matrix)
print(f"Mean: {stats['mean_temp']:.1f}°C")
print(f"Max: {stats['max_temp']:.1f}°C")
print(f"Min: {stats['min_temp']:.1f}°C")
print(f"Std Dev: {stats['std_temp']:.2f}°C")
```

### GeoTIFF Export (with GPS)
```bash
# Export as GeoTIFF with GPS coordinates preserved
python -m thermal_tuning.cli thermal_images/ output/ --format geotiff
```

This creates a `.tif` file that you can open in QGIS or ArcGIS with proper GPS georeferencing.

---

## ⏱️ QUICK CLI USAGE REFERENCE

```bash
# List thermal images
python -m thermal_tuning.cli thermal_images/ output/ --list

# Process to NumPy arrays (.npy)
python -m thermal_tuning.cli thermal_images/ output/ --format npy

# Process to GeoTIFF with GPS (requires GDAL)
python -m thermal_tuning.cli thermal_images/ output/ --format geotiff

# Process with both formats + manifest
python -m thermal_tuning.cli thermal_images/ output/ \
  --format both \
  --manifest results.json

# Find hot pixels (≥50°C)
python -m thermal_tuning.cli thermal_images/ output/ \
  --threshold-c 50 \
  --format both

# Custom parameters (emissivity, distance, etc.)
python -m thermal_tuning.cli thermal_images/ output/ \
  --emissivity 0.95 \
  --distance 15.0 \
  --ambient-temp 22.0 \
  --humidity 55.0
```

---

## 📋 SUMMARY TABLE

| Component | Status | Action Required |
|-----------|--------|-----------------|
| Your Image | ✅ VALID (DJI M4T) | None - ready to process |
| Image Format | ✅ Genuine R-JPEG | None |
| GPS Data | ✅ Present | None |
| Thermal Payload | ✅ Present | None |
| exiftool | ✅ Installed | None |
| DJI SDK | ⚠️ MISSING | **Download & install from DJI** |
| GDAL | ⚠️ MISSING (optional) | Only if you want GeoTIFF export |

---

## 🎯 NEXT STEPS

1. **Download** DJI Thermal SDK Linux package from [dji.com/downloads](https://www.dji.com/en/downloads)
2. **Upload** the `.zip` file to your Codespace
3. **Extract** and install using the commands above
4. **Verify** with: `python -m thermal_tuning.cli thermal_images/ output/ --format npy`
5. **Check** output files in `output/` directory
6. **Verify accuracy** with: `is_accurate` flag in metadata

---

## ❓ TROUBLESHOOTING

**Error: "libdirp.so not found"**
- Make sure you ran: `sudo cp *.so /usr/local/lib/`
- Make sure you ran: `sudo ldconfig`
- Verify with: `ls -lah /usr/local/lib/libdirp.so*`

**Error: "GDAL not available"**
- This is OK for `.npy` format processing
- Only needed if you want `.tif` export: `pip install gdal`

**Error: "JSON serialization error"**
- This should be fixed now after the recent update
- Try running again: `python -m thermal_tuning.cli thermal_images/ output/`

---

## 📞 NEED HELP?

- Check [TROUBLESHOOTING.md](./TROUBLESHOOTING.md) for detailed troubleshooting
- See [VERIFICATION_CHECKLIST.md](./VERIFICATION_CHECKLIST.md) for complete setup validation
- See [EXAMPLES.md](./EXAMPLES.md) for code examples
- See [RED_FLAGS_STATUS.md](./RED_FLAGS_STATUS.md) for technical details on accuracy

**Your image is ready - just install the SDK!** 🚀
