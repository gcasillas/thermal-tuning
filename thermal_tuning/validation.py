"""Validation and detection of thermal image formats with proper error handling.

CRITICAL: This module ensures we NEVER silently fallback to fake temperature
calculations. DJI R-JPEG files contain 16-bit embedded thermal data in proprietary
APP3/APP4 JPEG markers that ONLY the official DJI Thermal SDK (libdirp.so on Linux)
can correctly decode.
"""

import subprocess
from pathlib import Path
from typing import Dict, Optional, List


class ThermalImageValidationError(Exception):
    """Raised when image validation fails or required tools are missing."""
    pass


class DJISDKNotFoundError(ThermalImageValidationError):
    """Raised when DJI SDK binaries cannot be located."""
    pass


class ImageFormatDetector:
    """Detect thermal image format and validate required dependencies.
    
    IMPORTANT: This module enforces strict validation - it will raise explicit
    errors rather than silently falling back to approximate temperature calculations.
    """

    # DJI Thermal SDK required files
    DJI_SDK_REQUIRED_FILES = {
        "libdirp.so": "Core radiometric decoder (REQUIRED)",
        "libv_dirp.so": "DJI radiometric processor",
        "libv_girp.so": "DJI image processing",
        "libv_iirp.so": "DJI infrared processing",
        "libv_list.ini": "DJI library configuration",
    }

    def __init__(self, dji_sdk_path: Optional[Path] = None, strict_mode: bool = True, skip_exiftool: bool = False):
        """Initialize format detector.
        
        Args:
            dji_sdk_path: Optional path to DJI Thermal SDK binaries.
                         If not provided, searches standard locations.
            strict_mode: If True, raises error if dependencies missing.
            skip_exiftool: If True, skips exiftool check (for testing).
        """
        self.dji_sdk_path = dji_sdk_path
        self._skip_exiftool = skip_exiftool
        self._validate_dependencies()

    def _validate_dependencies(self) -> None:
        """Validate that required tools and libraries are available.
        
        Raises:
            ThermalImageValidationError: If critical dependencies are missing.
        """
        if self._skip_exiftool:
            return
            
        # Check for exiftool (needed for metadata validation)
        try:
            subprocess.run(
                ["exiftool", "-ver"],
                capture_output=True,
                check=True,
            )
        except (subprocess.CalledProcessError, FileNotFoundError):
            raise ThermalImageValidationError(
                "exiftool not found. Required for validating DJI R-JPEG format.\n"
                "Install: sudo apt-get install libimage-exiftool-perl"
            )

    def detect_image_type(self, image_path: Path) -> Dict[str, any]:
        """Detect thermal image type and return capabilities.
        
        Args:
            image_path: Path to image file
            
        Returns:
            Dictionary with format info and capabilities
            
        Raises:
            ThermalImageValidationError: If image type cannot be validated
        """
        image_path = Path(image_path)

        if not image_path.exists():
            raise FileNotFoundError(f"Image not found: {image_path}")

        # Get EXIF data using exiftool
        try:
            result = subprocess.run(
                ["exiftool", "-j", str(image_path)],
                capture_output=True,
                text=True,
                check=True,
            )
        except subprocess.CalledProcessError as e:
            raise ThermalImageValidationError(
                f"Failed to read EXIF from {image_path}: {e.stderr}"
            )

        import json
        try:
            exif_data = json.loads(result.stdout)[0]
        except (json.JSONDecodeError, IndexError):
            raise ThermalImageValidationError(
                f"Could not parse EXIF data from {image_path}"
            )

        # Detect format based on EXIF tags
        image_type = self._detect_from_exif(exif_data)

        if not image_type:
            raise ThermalImageValidationError(
                f"Could not determine thermal image type for {image_path}.\n"
                f"Supported formats: DJI R-JPEG (.RJPG), FLIR R-JPEG (.jpg), "
                f"radiometric TIFF.\n"
                f"EXIF data: {json.dumps(exif_data, indent=2)[:500]}"
            )

        return image_type

    def _detect_from_exif(self, exif_data: dict) -> Optional[dict]:
        """Detect image format from EXIF tags.
        
        Args:
            exif_data: EXIF metadata dictionary
            
        Returns:
            Format info or None if not detected
        """
        # DJI detection markers
        dji_markers = {
            "Model": "DJI",
            "Make": "DJI",
            "Software": ["DJI", "Zenmuse"],
        }

        # Check for DJI markers
        for key, value in dji_markers.items():
            if key in exif_data:
                exif_val = str(exif_data[key])
                if isinstance(value, str):
                    if value in exif_val:
                        return {
                            "type": "DJI_R_JPEG",
                            "format": "DJI R-JPEG (16-bit embedded thermal data)",
                            "requires_sdk": True,
                            "exif": exif_data,
                        }
                elif isinstance(value, list):
                    if any(v in exif_val for v in value):
                        return {
                            "type": "DJI_R_JPEG",
                            "format": "DJI R-JPEG (16-bit embedded thermal data)",
                            "requires_sdk": True,
                            "exif": exif_data,
                        }

        # FLIR detection markers
        if exif_data.get("Make") == "FLIR":
            return {
                "type": "FLIR_R_JPEG",
                "format": "FLIR R-JPEG (radiometric JPEG)",
                "requires_sdk": False,
                "exif": exif_data,
            }

        # Check for APP3/APP4 markers (DJI thermal markers)
        if "InteropIndex" in exif_data or "RawFile" in exif_data:
            return {
                "type": "DJI_R_JPEG",
                "format": "DJI R-JPEG (via APP markers)",
                "requires_sdk": True,
                "exif": exif_data,
            }

        return None

    def validate_dji_sdk_available(self) -> Path:
        """Validate that DJI Thermal SDK is available.
        
        Returns:
            Path to DJI SDK directory
            
        Raises:
            DJISDKNotFoundError: If SDK cannot be located or is incomplete
        """
        # Check provided path
        if self.dji_sdk_path:
            return self._verify_sdk_path(self.dji_sdk_path)

        # Search standard locations
        standard_paths = [
            Path("/usr/local/lib"),
            Path("/usr/lib"),
            Path("/opt/dji/thermal_sdk"),
            Path.home() / "dji_thermal_sdk" / "lib" / "linux",
            Path.cwd() / "libs" / "dji_sdk",
        ]

        for path in standard_paths:
            if path.exists():
                try:
                    return self._verify_sdk_path(path)
                except DJISDKNotFoundError:
                    continue

        # Not found - provide helpful error
        raise DJISDKNotFoundError(
            "DJI Thermal SDK binaries not found. This is REQUIRED for "
            "accurate temperature extraction from DJI R-JPEG files.\n\n"
            "The DJI Thermal SDK contains libdirp.so and companion libraries that "
            "decode the 16-bit embedded thermal sensor data in DJI R-JPEG files. "
            "WITHOUT these libraries, temperature values will be COMPLETELY FABRICATED.\n\n"
            "Setup Instructions:\n"
            "1. Download DJI Thermal SDK from DJI's download center\n"
            "2. Extract the Linux package\n"
            "3. Copy .so files to one of these locations:\n"
            f"   {chr(10).join(f'   - {p}' for p in standard_paths)}\n"
            "4. OR pass SDK path via: "
            "ThermalExtractor(dji_sdk_path=Path('/path/to/sdk'))\n\n"
            "Without DJI SDK, this tool CANNOT safely process DJI R-JPEG files."
        )

    def _verify_sdk_path(self, sdk_path: Path) -> Path:
        """Verify SDK path contains required files.
        
        Args:
            sdk_path: Path to DJI SDK directory
            
        Returns:
            Verified SDK path
            
        Raises:
            DJISDKNotFoundError: If required files are missing
        """
        sdk_path = Path(sdk_path)

        if not sdk_path.exists():
            raise DJISDKNotFoundError(f"SDK path does not exist: {sdk_path}")

        # Check for at least libdirp.so (the critical one)
        if not (sdk_path / "libdirp.so").exists():
            missing = [f for f in self.DJI_SDK_REQUIRED_FILES if not (sdk_path / f).exists()]
            raise DJISDKNotFoundError(
                f"DJI SDK incomplete at {sdk_path}. Missing files:\n"
                f"{chr(10).join(f'  - {f}' for f in missing)}\n\n"
                f"Download DJI Thermal SDK Linux package and ensure all .so files are present."
            )

        return sdk_path

    def validate_gdal_available(self) -> None:
        """Validate that GDAL is installed for proper GeoTIFF export.
        
        Raises:
            ThermalImageValidationError: If GDAL is not available
        """
        try:
            from osgeo import gdal
        except ImportError:
            raise ThermalImageValidationError(
                "GDAL not installed. This is REQUIRED for proper GeoTIFF export "
                "with GPS georeferencing.\n\n"
                "Without GDAL, GeoTIFF output will lose all geographic coordinates, "
                "making it impossible to use in QGIS or ArcGIS.\n\n"
                "Install GDAL:\n"
                "  Ubuntu/Debian: sudo apt-get install gdal-bin libgdal-dev\n"
                "  macOS: brew install gdal\n"
                "  Then: pip install gdal\n\n"
                "This is a HARD requirement for GIS workflows."
            )


def validate_before_processing(
    image_paths: List[Path],
    dji_sdk_path: Optional[Path] = None,
) -> None:
    """Validate all inputs before batch processing starts.
    
    Args:
        image_paths: List of thermal image files to process
        dji_sdk_path: Optional DJI SDK path
        
    Raises:
        ThermalImageValidationError: If validation fails
    """
    detector = ImageFormatDetector(dji_sdk_path)

    print(f"Validating {len(image_paths)} thermal image(s)...")

    needs_dji_sdk = False

    for i, img_path in enumerate(image_paths, 1):
        print(f"  [{i}/{len(image_paths)}] Checking {img_path.name}...", end=" ")

        try:
            img_type = detector.detect_image_type(img_path)
            print(f"✓ {img_type['type']}")

            if img_type.get("requires_sdk"):
                needs_dji_sdk = True

        except ThermalImageValidationError as e:
            print(f"✗ FAILED")
            raise ThermalImageValidationError(
                f"Image validation failed for {img_path.name}: {e}"
            )

    if needs_dji_sdk:
        print("\nDJI R-JPEG files detected. Validating SDK...")
        detector.validate_dji_sdk_available()
        print("✓ DJI SDK found and verified")

    print("\nValidating GeoTIFF export requirements...")
    detector.validate_gdal_available()
    print("✓ GDAL/GeoTIFF support verified")

    print("\n✓ All validations passed. Ready to process.")
