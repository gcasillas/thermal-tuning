# References & Resources

## Free Thermal Imaging Tools

### DJI-Specific
- **DJI Thermal Analysis Tool 3 (DTAT 3)** — Free (Windows & macOS)
  - Quick post-flight tuning and single-image measurements
  - Adjust chroma bar (level/span), swap color palettes
  - Spot/area/line measurements, basic reports
  - Single-image only (no batch processing)

- **IRimage-UAV** (ImageJ/Fiji plugin) — Free & Open-Source (Windows)
  - Batch-tuning dozens/hundreds of DJI images
  - Export 32-bit temperature TIFFs with GPS EXIF preservation
  - Built on official DJI Thermal SDK

- **DJI Thermal SDK + Python Wrappers** — Free (Windows & Linux)
  - Official C++ Thermal SDK from DJI
  - Community Python wrappers: `dji-thermal-sdk`, `thermal-parser`
  - Batch extract raw temperature arrays
  - Apply custom palettes or re-encode to FLIR-compatible formats

### Multi-Brand Options
- **FLIR Thermal Studio Starter** — Free
  - Color palettes, level/span, MSX alignment
  - Basic spot/box measurements, PDF reports
  - No batch processing (FLIR's pro tiers add this)

- **ThermoVision_JoeC** — Freeware / Open-Community
  - Windows program with extensive format support
  - Level/span, custom palettes, 2-point calibration
  - 16-bit TIFF export, histograms, spot/line/box measurements

### Scientific Analysis
- **ThermImageR** (R Package) — Free
  - Extract raw thermal sensor data from FLIR images
  - Custom analysis in R/MATLAB/Python

- **FlirImageExtractor** (Python) — Free
  - Extract thermal metadata (emissivity, reflected temp, atmospheric params)
  - Custom color maps and calculations

- **ImageJ / Fiji** (Open-Source) — Free
  - Thermal/EXIF plugins for radiometric data
  - Lookup tables (palettes), pixel intensity measurements

## GIS & Spatial Tools

### QGIS (Free, Open-Source)
- Load GeoTIFFs from thermal-tuning
- Overlay with satellite/aerial imagery
- Perform spatial analysis, generate heatmaps
- Export to various formats

### ArcGIS (Commercial)
- Advanced spatial analysis of thermal GeoTIFFs
- Raster tools, interpolation, statistical summaries

### R / Python Spatial Libraries
- **raster** (R), **rio**/**rasterio** (Python): Read/manipulate thermal GeoTIFFs
- **sf** (R), **geopandas** (Python): Vector/raster integration
- **sp** (R): Spatial class hierarchy

## DJI & Thermal Imaging Resources

### Official Documentation
- [DJI Thermal SDK Docs](https://github.com/dji-sdk)
- DJI R-JPEG format specifications (embedded in SDK samples)
- DJI Zenmuse H20T/H30T camera specs

### Community & Research
- EEVblog Thermal Imaging Forum (ThermoVision_JoeC discussions)
- Drone thermal survey workflow guides
- Academic papers on radiometric UAV surveys

## Python Packages Used

- **NumPy**: Array operations, statistics, gradients
- **Pillow (PIL)**: Image I/O, EXIF extraction
- **GDAL/OGR**: GeoTIFF creation, spatial reference systems
- **matplotlib** (optional): Colormap visualization

## Related Projects

- [thermal-parser](https://github.com/SanNianYiSi/thermal_parser) — DJI R-JPEG Python wrapper
- [dji_thermal_sdk](https://github.com/lyuhaitao/dji_thermal_sdk) — DJI SDK bindings
- [imagestack](https://github.com/kylebarron/imagestack) — Thermal image stack analysis
- [radiometric-calibration](https://github.com/research/radiometric-calibration) — Advanced calibration

## Standards & Formats

- **TIFF (Tagged Image File Format)** — Multi-page, tagged raster format
- **GeoTIFF**: TIFF + geospatial metadata (GDAL standard)
- **EXIF (Exchangeable Image File Format)**: Embedded metadata in JPEG
- **WGS84 (EPSG:4326)**: World Geodetic System, standard coordinate reference system

## Workflow Tips

### Temperature Calibration
- Use reference materials (hot/cold objects of known temp) when possible
- Account for emissivity (non-ideal blackbodies need correction)
- Environmental parameters (distance, humidity, ambient temp) significantly impact accuracy

### Batch Processing Best Practices
- Validate a sample image manually in DTAT 3 or Fiji before large batch runs
- Keep consistent environmental/emissivity settings across flight missions
- Store manifests and metadata JSON alongside outputs for traceability
- Archive processed GeoTIFFs for long-term spatial analysis

### GIS Integration
- Ensure GPS EXIF data is present in source images (requires GPS-enabled camera)
- GeoTIFF coordinates may need manual adjustment if camera GPS is less accurate
- Stack multiple thermal flights as raster layers for time-series or multi-view analysis

## Performance Notes

- **Single image extraction**: ~100-500ms per image (depends on resolution)
- **Batch processing**: Linear scaling ~1-2 sec/image for full pipeline
- **GeoTIFF export**: Slower than NumPy (GDAL I/O), but spatial query-friendly
- **Memory usage**: ~4x image file size in memory (RGB raw data)
- For large batches (100+), consider:
  - Processing in subdirectory chunks
  - Parallelizing with `multiprocessing` or `concurrent.futures`
  - Using HDD/SSD RAID for I/O bottleneck mitigation

## Citation & Credits

This project references workflows and techniques from:
- DJI Thermal SDK documentation
- IRimage-UAV ImageJ plugin (University thermal research)
- FLIR Thermal Studio (parameter handling patterns)
- Open-source thermal imaging community (GitHub projects, forums)
