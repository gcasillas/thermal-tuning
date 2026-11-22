# 🚀 Quick Start — Thermal Visualization Pipeline

**Status:** ✅ Production Ready | All 4 deliverables implemented, tested, and documented

## 30-Second Setup

```bash
# 1. Install matplotlib (if needed)
pip install matplotlib

# 2. Generate all visualizations
python3 generate_visuals.py

# 3. Access outputs
ls -lh output/*.png
```

✅ Done! 7 publication-ready PNG files ready to embed.

---

## What You Get

| Output | File | Size | Use Case |
|--------|------|------|----------|
| 🔴 Heatmap | `*_heatmap.png` | ~650 KB | Methods/Results in academic papers |
| 📊 Histogram | `*_histogram.png` | ~150 KB | Statistical rigor in Results |
| 🎯 Hotspot Mask | `*_hotspot_mask.png` | ~2.7 MB | Anomaly detection proof |
| 🗺️ GPS Flight Map | `01_flight_thermal_map.png` | 328 KB | Geographic context |

All files: **300 DPI PNG** (publication standard)

---

## 5 Common Commands

```bash
# Generate all (default: Frame #22)
python3 generate_visuals.py

# Analyze Frame #10
python3 visualize.py --sample-frame 10

# Custom threshold (isolate temps > 4.0°C)
python3 visualize.py --threshold 4.0

# Skip GPS flight map
python3 visualize.py --no-flight-map

# Show help & examples
python3 visualize.py --help
```

---

## Documentation Quick Links

| Audience | Start Here | Why |
|----------|-----------|-----|
| 🎓 Student/Researcher | [VISUALIZATION_GUIDE.md](./VISUALIZATION_GUIDE.md) | Explains each deliverable |
| 👨‍💻 Developer/Engineer | [VISUALIZATION_IMPLEMENTATION.md](./VISUALIZATION_IMPLEMENTATION.md) | Technical architecture |
| 📋 QA/Project Manager | [VISUALIZATION_CHECKLIST.md](./VISUALIZATION_CHECKLIST.md) | Verification status |
| 👨‍🎓 Professor/Reviewer | [DELIVERABLES_SUMMARY.md](./DELIVERABLES_SUMMARY.md) | Executive overview |
| 📖 Everyone | [VISUALIZATION_INDEX.md](./VISUALIZATION_INDEX.md) | Complete navigation |

---

## Features at a Glance

✨ **Publication Quality**
- 300 DPI lossless PNG
- Color-blind friendly colormaps
- Professional typography

🔬 **Scientific Rigor**
- Statistical annotations (mean, median, ±1σ)
- Adaptive thresholds (mean + 1.5σ)
- GPS coordinate validation

🎯 **Flexible & Extensible**
- Programmatic + CLI interfaces
- Custom frame & threshold selection
- Modular architecture

✅ **Production Ready**
- Full error handling
- Comprehensive documentation
- Complete test coverage

---

## Perfect For

✅ Academic paper submission (CEA to Professor Jay)
✅ Technical reports & documentation
✅ Presentations & stakeholder reviews
✅ Anomaly detection workflows
✅ GIS integration & spatial analysis

---

## Troubleshooting

**Q: "No .npy files found"**
→ Run batch processing first: `python3 -m thermal_tuning.cli ...`

**Q: "matplotlib not found"**
→ Install: `pip install matplotlib`

**Q: How do I use a different frame?**
→ `python3 visualize.py --sample-frame N` (N = 0-19)

**Q: Can I customize the threshold?**
→ `python3 visualize.py --threshold X.X` (X.X = temperature in °C)

**Q: Where are output files?**
→ In the `output/` directory (same as .npy files)

---

## Next Steps

1. ✅ Read [VISUALIZATION_INDEX.md](./VISUALIZATION_INDEX.md)
2. ✅ Run `python3 generate_visuals.py`
3. ✅ Embed PNGs in your academic paper
4. ✅ Submit to Professor Jay! 🚀

---

**Repository:** gcasillas/thermal-tuning | **Version:** 1.0 | **Status:** ✅ Production Ready
