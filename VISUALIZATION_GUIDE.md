# Thermal Visualization Pipeline: Publication-Ready Analytics

## Overview

The thermal visualization pipeline transforms your batch-processed DJI R-JPEG thermal matrices (`.npy` files) and EXIF metadata (`.json` files) into **four production-ready visual deliverables** designed for academic reports, technical presentations, and anomaly detection workflows.

## Deliverables

### 1. **False-Color Thermal Heatmap** (`*_heatmap.png`)

**What it is:**
A perceptually-optimized false-color image rendering your temperature matrix using the `turbo` colormap—designed to maximize visual contrast while maintaining scientific accuracy.

**Why it matters:**
- **Instant thermal contrast:** Differentiates ambient surfaces from localized heat anomalies
- **Perceptual accuracy:** The `turbo` colormap is specifically designed for precise color discrimination across temperature ranges
- **Publication-ready:** 300 DPI output suitable for academic papers and formal reports

**Technical details:**
- Colormap: `turbo` (perceptual, uniform lightness)
- DPI: 300 (publication standard)
- Frame selection: Configurable (default: Frame #22, last frame)
- Statistics overlay: Min/Max/Mean temperature annotations

**Example use case:**
Identify cooling vehicle engine blocks on asphalt, differentiating subtle 0.5–1.0°C variations across the scene.

---

### 2. **Temperature Distribution Histogram** (`*_histogram.png`)

**What it is:**
A statistical bar chart showing the frequency distribution of pixel temperatures across your sample frame, with statistical annotations (mean, median, ±1σ bands).

**Why it matters:**
- **Quantitative rigor:** Proves you analyzed the full statistical distribution, not just cherry-picked features
- **Anomaly detection baseline:** The histogram width reveals natural thermal variation vs. true outliers
- **Confidence in measurements:** Documents min/max range and standard deviation

**Features:**
- Gradient-colored bins (yellow → orange → red as temperature increases)
- Mean, median, and ±1σ overlay annotations
- Full statistics box (min, max, range, std dev)
- Pixel count overlay

**Example interpretation:**
If your distribution is bimodal (two distinct peaks), you have two distinct thermal populations—e.g., sun-exposed vs. shaded surfaces.

---

### 3. **Hotspot & Threshold Mask Overlay** (`*_hotspot_mask.png`)

**What it is:**
A side-by-side comparison showing:
- **Left:** Original thermal heatmap (for reference)
- **Right:** Binary mask overlay highlighting pixels exceeding a temperature threshold

**Why it matters:**
- **Automated anomaly detection:** Demonstrates industrial-strength thermal screening (critical for search-and-rescue, predictive maintenance)
- **Actionable insights:** Instantly identifies which pixels exceed your threshold
- **Threshold flexibility:** Automatic (mean + 1.5σ) or user-defined

**Default behavior:**
- **Adaptive threshold:** mean + 1.5σ (isolates top ~6.7% of pixels)
- **Custom threshold:** Use `--threshold X.X` to override

**Example scenarios:**
- **Search-and-rescue:** Threshold = body temperature (~37°C) to highlight warm objects
- **Predictive maintenance:** Threshold = normal operating temp + safety margin
- **Urban heat islands:** Threshold = baseline + anomaly tolerance

**Statistics reported:**
- Number of hotspot pixels
- Percentage coverage
- Actual threshold applied

---

### 4. **GPS Flight Path & Thermal Summary Map** (`01_flight_thermal_map.png`)

**What it is:**
A scatter plot of all 20 UAV frames plotted by their GPS coordinates, with each point color-coded by that frame's mean temperature.

**Why it matters:**
- **Spatial context:** Bridges thermal data with geographic location—simulating lightweight GIS without full QGIS
- **Flight pattern validation:** Ensures your drone followed the intended survey route
- **Thermal gradient mapping:** Reveals geographic hotspots (e.g., hotter on south-facing slopes)

**Features:**
- Flight path line connecting frames in sequence
- Frame numbering (00–19) on each point
- Color gradient: Cool (blue) → Neutral (white) → Hot (red)
- Bounding box showing lat/lon coverage
- Frame count and temperature range annotation

**Data sources:**
- GPS coordinates: Extracted from EXIF `GPSInfo` field (DMS → decimal degrees conversion)
- Mean temperature: From frame statistics computed during batch processing

**Example interpretation:**
If frame #15 is significantly redder than frame #10, that location was measurably warmer during the survey—useful for detecting thermal anomalies across the flight area.

---

## Installation & Usage

### Prerequisites
```bash
# Ensure NumPy and Matplotlib are installed
pip install numpy matplotlib
```

### Quick Start (Default Settings)

Generate all four deliverables using default configuration:

```bash
python3 generate_visuals.py
```

This will:
1. Find all `.npy` files in `output/` directory
2. Use frame #22 (or the last available frame) for single-frame analysis
3. Apply adaptive hotspot threshold (mean + 1.5σ)
4. Include all 20 frames in the GPS flight map

### Advanced Usage via CLI Wrapper

The `visualize.py` CLI provides flexible control:

```bash
# Use a different sample frame
python3 visualize.py --sample-frame 10

# Specify custom output directory
python3 visualize.py --output-dir ./my_thermal_data

# Define custom hotspot threshold (e.g., isolate temps above 4.0°C)
python3 visualize.py --threshold 4.0

# Combine options
python3 visualize.py --output-dir ./analysis --sample-frame 15 --threshold 3.8
```

### Programmatic Usage (Python)

```python
from generate_visuals import generate_all_visuals
from pathlib import Path

# Generate all visuals
results = generate_all_visuals(
    output_dir=Path('output'),
    sample_frame=22,
    threshold_c=4.5  # Custom threshold or None for adaptive
)

# results is a dict: {'heatmap': Path, 'histogram': Path, 'hotspot_mask': Path, 'flight_map': Path}
for name, filepath in results.items():
    print(f"{name}: {filepath}")
```

---

## Data Flow & Dependencies

```
output/
├── DJI_*.npy                    # Temperature matrices (20 frames)
├── DJI_*_metadata.json          # EXIF + statistics per frame
└── [Generated outputs below]
    ├── DJI_*_heatmap.png        # Single-frame heatmap
    ├── DJI_*_histogram.png      # Temperature distribution
    ├── DJI_*_hotspot_mask.png   # Anomaly detection overlay
    └── 01_flight_thermal_map.png # Spatial GPS map (all frames)
```

**Input requirements:**
- `.npy` files: 2D NumPy arrays (float32) of temperature values in Celsius
- `_metadata.json` files: Must contain:
  - `metadata.exif.GPSInfo` (for flight map)
  - `statistics.min_temp`, `statistics.max_temp`, `statistics.mean_temp` (for annotations)

---

## Customization Examples

### Use a Specific Frame from Middle of Flight

```bash
python3 visualize.py --sample-frame 10  # Frame #10 (11th frame, 0-indexed)
```

### Industrial Maintenance: Detect Components Above Operating Temperature

```bash
# Isolate pixels above 5.0°C (assuming normal operation at 3.5°C)
python3 visualize.py --threshold 5.0
```

### Search & Rescue: Detect Human-Temperature Anomalies

```bash
# Threshold very high (relative to ambient) to isolate warm objects
python3 visualize.py --threshold 10.0  # Adjust based on ambient conditions
```

### Batch Generate Visualizations for Multiple Datasets

```bash
for dataset_dir in dataset_1 dataset_2 dataset_3; do
    python3 visualize.py --output-dir $dataset_dir
done
```

---

## Output Specifications

| Deliverable | Filename | Format | Size (Typical) | DPI | Color Space |
|---|---|---|---|---|---|
| Heatmap | `*_heatmap.png` | PNG | ~700 KB | 300 | RGB (turbo colormap) |
| Histogram | `*_histogram.png` | PNG | ~150 KB | 300 | RGB (gradient + annotations) |
| Hotspot Mask | `*_hotspot_mask.png` | PNG | ~2.9 MB | 300 | RGB (grayscale + red overlay) |
| Flight Map | `01_flight_thermal_map.png` | PNG | ~330 KB | 300 | RGB (scatter + colormap) |

**All outputs are:**
- 300 DPI (suitable for academic/professional print)
- PNG format (lossless, universally compatible)
- Color-accessible (using perceptual colormaps where applicable)

---

## Interpreting Results

### Heatmap Analysis
- **Uniform color:** Homogeneous thermal environment (e.g., flat parking lot in steady conditions)
- **Color gradients:** Natural thermal variation (e.g., sun exposure, surface properties)
- **Sharp boundaries:** Real anomalies (e.g., hot engine block, cold water feature)

### Histogram Analysis
- **Tight single peak:** Homogeneous scene (low thermal diversity)
- **Wide distribution:** Highly varied thermal scene (high diversity)
- **Multiple peaks:** Distinct thermal populations (e.g., asphalt vs. grass vs. water)
- **Long tail:** Presence of true outliers/anomalies

### Hotspot Mask Analysis
- **0–5% coverage:** Scene is thermally homogeneous; hotspots are genuine anomalies
- **5–20% coverage:** Moderate thermal diversity; threshold may need adjustment
- **>20% coverage:** Threshold too aggressive; consider raising it or analyzing histogram first

### Flight Path Map Analysis
- **Tight cluster:** UAV hovered over a small area
- **Linear path:** Planned survey line (typical for systematic monitoring)
- **Color gradient along path:** Thermal change correlates with location (real geographic gradient vs. temporal drift)
- **Outlier points:** Frames with anomalously hot/cold mean temperatures—investigate further

---

## Troubleshooting

### No output files generated
- **Check:** Do `.npy` and `_metadata.json` files exist in the output directory?
- **Verify:** `python3 -c "from pathlib import Path; print(len(list(Path('output').glob('*.npy'))))"`

### "No valid GPS data found in metadata files"
- **Cause:** EXIF GPS data may not be embedded in your source images
- **Solution:** Flight map will be skipped; other three deliverables will still generate
- **Check metadata:** `python3 -c "import json; print(json.load(open('output/DJI_*_metadata.json'))['metadata']['exif'].get('GPSInfo'))"`

### Histogram looks skewed or unexpected
- **Check:** Is your sample frame representative? Try `--sample-frame 10` or `--sample-frame 15`
- **Note:** Each frame has a different thermal distribution; frame #22 may be an outlier

### Hotspot mask shows too many/too few pixels
- **Too many:** Threshold is too low. Try `--threshold 4.0` (or higher)
- **Too few:** Threshold is too high. Try `--threshold 3.5` (or lower)
- **Default logic:** mean + 1.5σ ≈ top 6.7% of pixels

---

## Technical Notes

### Colormap Choice: Why "turbo"?

The `turbo` colormap is intentionally chosen for thermal imagery because:
1. **Perceptually uniform:** Equal steps in data correspond to equal perceived color steps
2. **Color-blind friendly:** Distinguishable for most forms of color vision deficiency
3. **High contrast:** Blue (cool) → green → yellow → red (hot) provides maximum visual differentiation
4. **Scientific standard:** Increasingly adopted in climate science, medical imaging, and materials research

### GPS Coordinate Parsing

DJI thermal EXIF stores GPS in Degrees-Minutes-Seconds (DMS) format:
```
GPSInfo['2'] = [33°, 52', 36.93"]  → Latitude: 33.8769°N
GPSInfo['4'] = [117°, 55', 5.28"]  → Longitude: 117.9181°W
```

The pipeline automatically converts to decimal degrees for plotting.

### Adaptive Hotspot Threshold

Default threshold = **mean + 1.5σ**

This approach:
- Adapts to each frame's thermal characteristics
- Statistically isolates the hottest ~6.7% of pixels (z-score = 1.5)
- Avoids arbitrary thresholds that require manual calibration

For reproducible results or specific use cases, always specify `--threshold X.X` explicitly.

---

## Integration with Reports

### For Academic Papers
1. Embed the **flight map** in Introduction/Methods (shows survey coverage)
2. Include **heatmap** in Results (demonstrates false-color analysis)
3. Add **histogram** in Results (statistical rigor)
4. Reference **hotspot mask** in Discussion (anomaly validation)

### For Technical Reports
1. Executive summary: Flight map + overall thermal statistics
2. Detailed analysis: Heatmap + histogram for each zone
3. Anomalies: Hotspot masks highlighting areas of concern
4. Conclusions: Supported by quantitative evidence from histograms

### For Presentations
- **Slide 1:** Flight map (geographic context)
- **Slide 2:** Heatmap (visual impact)
- **Slide 3:** Histogram + hotspot mask (rigor + actionability)
- **Slide 4:** Key findings and recommendations

---

## License & Attribution

This visualization pipeline is part of the **thermal-tuning** project, leveraging libdirp.so for radiometric-accurate batch processing of DJI M4T thermal imagery.

**Citation:**
```
thermal-tuning Visualization Pipeline v1.0
Thermal R-JPEG to NumPy batch processor with publication-ready analytics
```

---

## Future Enhancements

- [ ] Multi-frame temporal analysis (temperature change over time)
- [ ] 3D surface reconstruction from flight path + thermal data
- [ ] Automated report generation (HTML + PDF)
- [ ] GeoTIFF output (once Python 3.14 GDAL ABI compatibility resolves)
- [ ] Real-time streaming visualization for live drone feeds
- [ ] Machine learning integration: anomaly clustering, predictive maintenance models

---

## Questions & Support

For issues, feature requests, or clarifications:
1. Check this documentation first
2. Review troubleshooting section
3. Inspect your metadata: `python3 -m json.tool output/*_metadata.json | head -100`
4. Verify data integrity: `python3 -c "import numpy as np; m = np.load('output/DJI_*.npy'); print(m.shape, m.min(), m.max())"`
