"""Thermal tuning - Automated batch processing for thermal imagery."""

__version__ = "0.1.0"
__author__ = "Thermal Tuning Contributors"

from thermal_tuning.extractor import ThermalExtractor
from thermal_tuning.processor import BatchProcessor
from thermal_tuning.utils import get_thermal_files, load_thermal_image

__all__ = [
    "ThermalExtractor",
    "BatchProcessor",
    "get_thermal_files",
    "load_thermal_image",
]
