"""Thermal tuning - Automated batch processing for thermal imagery with DJI SDK integration.

CRITICAL NOTICE:
================
This module requires the official DJI Thermal SDK binaries (libdirp.so on Linux) for
accurate temperature extraction from DJI R-JPEG files. Without these binaries, temperature
values will be completely fabricated using pixel-intensity fallback math.

Similarly, GeoTIFF export requires GDAL for proper geospatial referencing. Without GDAL,
output TIFFs will lose all GPS coordinates and be useless for GIS analysis.

Setup Instructions:
===================
1. DJI Thermal SDK (REQUIRED for DJI R-JPEGs):
   - Download from DJI's official download center
   - Extract Linux package
   - Copy .so files to /usr/local/lib or specify path to ThermalExtractor()

2. GDAL (REQUIRED for GeoTIFF):
   - Ubuntu/Debian: sudo apt-get install gdal-bin libgdal-dev python3-gdal
   - macOS: brew install gdal

3. exiftool (REQUIRED for image validation):
   - Ubuntu/Debian: sudo apt-get install libimage-exiftool-perl

Validation will fail with helpful errors if any dependency is missing.
"""

__version__ = "0.1.0"
__author__ = "Thermal Tuning Contributors"

from thermal_tuning.extractor import ThermalExtractor
from thermal_tuning.processor import BatchProcessor
from thermal_tuning.utils import get_thermal_files, load_thermal_image
from thermal_tuning.validation import (
    ImageFormatDetector,
    ThermalImageValidationError,
    DJISDKNotFoundError,
    validate_before_processing,
)
from thermal_tuning.geotiff import GeoTIFFWriter, GDALRequiredError

__all__ = [
    "ThermalExtractor",
    "BatchProcessor",
    "GeoTIFFWriter",
    "ImageFormatDetector",
    "get_thermal_files",
    "load_thermal_image",
    "ThermalImageValidationError",
    "DJISDKNotFoundError",
    "GDALRequiredError",
    "validate_before_processing",
]

