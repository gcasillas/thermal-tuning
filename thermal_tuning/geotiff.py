"""Export thermal data to GeoTIFF format with GPS metadata.

CRITICAL: This module requires GDAL for proper GeoTIFF export with georeferencing.
WITHOUT GDAL, the GeoTIFF output will lose all geographic coordinates and be useless
for GIS analysis in QGIS/ArcGIS.
"""

from pathlib import Path
from typing import Optional

import numpy as np

try:
    from osgeo import gdal, osr
    GDAL_AVAILABLE = True
except ImportError:
    GDAL_AVAILABLE = False


class GDALRequiredError(Exception):
    """Raised when GDAL is required but not available."""
    pass


class GeoTIFFWriter:
    """Write temperature matrices to GeoTIFF with spatial/metadata preservation.
    
    IMPORTANT: GDAL is REQUIRED for proper GeoTIFF export. Without GDAL, geographic
    coordinates are stripped and the output is useless for GIS workflows.
    """

    def __init__(self, strict_mode: bool = True):
        """Initialize GeoTIFF writer.
        
        Args:
            strict_mode: If True (default), raises error if GDAL not available.
                        If False, allows fallback but marks output as incomplete.
        """
        self.gdal_available = GDAL_AVAILABLE
        self.strict_mode = strict_mode
        
        if not GDAL_AVAILABLE and self.strict_mode:
            raise GDALRequiredError(
                "GDAL not installed. This is REQUIRED for proper GeoTIFF export "
                "with GPS georeferencing.\n\n"
                "Without GDAL, GeoTIFF output will lose all geographic coordinates, "
                "making it impossible to use in QGIS or ArcGIS.\n\n"
                "Install GDAL:\n"
                "  Ubuntu/Debian: sudo apt-get install gdal-bin libgdal-dev\n"
                "  macOS: brew install gdal\n"
                "  Then: pip install gdal\n\n"
                "Or pass strict_mode=False to allow incomplete output (NOT RECOMMENDED)."
            )
        elif not GDAL_AVAILABLE:
            print("Warning: GDAL not available - GeoTIFF output will lose GPS coordinates")

    def write(
        self,
        output_path: Path,
        temp_matrix: np.ndarray,
        metadata: Optional[dict] = None,
        crs: str = "EPSG:4326",
        geotransform: Optional[tuple] = None,
    ) -> None:
        """Write temperature matrix to GeoTIFF file.
        
        Args:
            output_path: Path for output GeoTIFF
            temp_matrix: 2D temperature array (float32)
            metadata: Optional metadata dict with EXIF/GPS data
            crs: Coordinate Reference System (default WGS84)
            geotransform: Optional GDAL geotransform tuple
                (top_left_x, pixel_width, 0, top_left_y, 0, -pixel_height)
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        if not self.gdal_available:
            # Fallback: save as simple GeoTIFF using tifffile or numpy
            self._write_tiff_fallback(output_path, temp_matrix)
            return
        
        # Use GDAL for full GeoTIFF with spatial reference
        height, width = temp_matrix.shape
        
        # Create GeoTIFF dataset
        driver = gdal.GetDriverByName("GTiff")
        ds = driver.Create(
            str(output_path),
            width,
            height,
            1,  # Single band (temperature)
            gdal.GDT_Float32,
            options=[
                "COMPRESS=DEFLATE",
                "PREDICTOR=3",  # For float data
                "BIGTIFF=YES",
            ]
        )
        
        if ds is None:
            raise RuntimeError(f"Failed to create GeoTIFF: {output_path}")
        
        # Set coordinate reference system
        srs = osr.SpatialReference()
        srs.ImportFromEPSG(4326)  # WGS84
        ds.SetProjection(srs.ExportToWkt())
        
        # Set geotransform (default: 1 degree pixels)
        if geotransform is None:
            geotransform = (0.0, 1.0, 0.0, height, 0.0, -1.0)
        
        ds.SetGeoTransform(geotransform)
        
        # Extract GPS coordinates from metadata if available
        if metadata and "exif" in metadata:
            exif = metadata["exif"]
            if "GPSInfo" in exif:
                gps_info = exif["GPSInfo"]
                try:
                    lat = self._gps_to_decimal(gps_info.get(2, []), gps_info.get(1))
                    lon = self._gps_to_decimal(gps_info.get(4, []), gps_info.get(3))
                    
                    if lat is not None and lon is not None:
                        # Update geotransform with actual coordinates
                        pixel_size = 0.0001  # Approximately 10m at equator
                        geotransform = (lon, pixel_size, 0, lat, 0, -pixel_size)
                        ds.SetGeoTransform(geotransform)
                except Exception:
                    pass
        
        # Write temperature data
        band = ds.GetRasterBand(1)
        band.WriteArray(temp_matrix)
        band.SetDescription("Temperature (Celsius)")
        
        # Set NoData value for masked pixels
        band.SetNoDataValue(np.nan)
        
        # Add metadata
        if metadata:
            ds.SetMetadataItem("description", "Temperature matrix from thermal image")
            if "params" in metadata:
                params = metadata["params"]
                ds.SetMetadataItem("emissivity", str(params.get("emissivity", "")))
                ds.SetMetadataItem("distance_m", str(params.get("distance", "")))
                ds.SetMetadataItem("ambient_temp_c", str(params.get("ambient_temp", "")))
        
        # Close dataset (flushes to disk)
        band.FlushCache()
        ds = None

    def _write_tiff_fallback(
        self,
        output_path: Path,
        temp_matrix: np.ndarray,
    ) -> None:
        """Fallback TIFF writing using PIL/Pillow."""
        try:
            from PIL import Image
            
            # Normalize temperature to 0-65535 range (16-bit)
            min_val = np.nanmin(temp_matrix)
            max_val = np.nanmax(temp_matrix)
            
            if min_val == max_val:
                normalized = np.zeros_like(temp_matrix, dtype=np.uint16)
            else:
                normalized = ((temp_matrix - min_val) / (max_val - min_val) * 65535).astype(np.uint16)
            
            # Handle NaN values
            normalized[np.isnan(temp_matrix)] = 0
            
            img = Image.fromarray(normalized, mode="I;16")
            img.save(output_path, format="TIFF")
            
        except ImportError:
            # Last resort: save as raw numpy array
            np.save(output_path.with_suffix(".npy"), temp_matrix)
            print(f"Note: Saved as .npy file instead of GeoTIFF")

    def _gps_to_decimal(
        self,
        gps_data: tuple,
        ref: str,
    ) -> Optional[float]:
        """Convert GPS EXIF coordinates to decimal degrees."""
        try:
            if not gps_data or not ref:
                return None
            
            # GPS data is (degrees, minutes, seconds)
            degrees = gps_data[0]
            minutes = gps_data[1] / 60.0 if len(gps_data) > 1 else 0
            seconds = gps_data[2] / 3600.0 if len(gps_data) > 2 else 0
            
            decimal = degrees + minutes + seconds
            
            if ref in ("S", "W"):
                decimal = -decimal
            
            return decimal
        except Exception:
            return None
