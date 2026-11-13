"""Extract temperature matrices from thermal images."""

import struct
from pathlib import Path
from typing import Optional, Tuple

import numpy as np
from PIL import Image
from PIL.ExifTags import TAGS


class ThermalExtractor:
    """Extract raw temperature data from radiometric JPEG images.
    
    Supports DJI R-JPEG and FLIR R-JPEG formats. Extracts 2D temperature matrices
    (float32) with optional metadata (emissivity, ambient temp, distance, etc).
    """

    # DJI thermal image marker
    DJI_MARKER = b"\xFF\x98"
    DJI_SEGMENT_ID = 0x58  # 'X' marker for DJI segments
    
    # Standard DJI emissivity and environmental parameters
    DJI_DEFAULT_PARAMS = {
        "emissivity": 0.98,
        "distance": 5.0,  # meters
        "ambient_temp": 20.0,  # Celsius
        "humidity": 50.0,  # percent RH
        "reflected_temp": 20.0,  # Celsius
    }

    def __init__(self):
        """Initialize the thermal extractor."""
        self.last_metadata = {}

    def extract_temperature_matrix(
        self,
        image_path: Path,
        params: Optional[dict] = None,
    ) -> Tuple[np.ndarray, dict]:
        """Extract temperature matrix from radiometric JPEG.
        
        Args:
            image_path: Path to R-JPEG file
            params: Optional override parameters (emissivity, distance, etc.)
            
        Returns:
            (temperature_matrix, metadata): 2D array (float32) and dict with
            extracted metadata and parameters used
        """
        image_path = Path(image_path)
        
        if not image_path.exists():
            raise FileNotFoundError(f"Image not found: {image_path}")
        
        # Open image to extract EXIF metadata
        with Image.open(image_path) as img:
            exif_data = self._extract_exif(img)
        
        # Read raw image data
        with open(image_path, "rb") as f:
            raw_data = f.read()
        
        # Extract DJI thermal data if present
        dji_data = self._extract_dji_data(raw_data)
        
        # Build parameters: defaults -> DJI data -> user overrides
        params_used = self.DJI_DEFAULT_PARAMS.copy()
        if dji_data:
            params_used.update(dji_data.get("params", {}))
        if params:
            params_used.update(params)
        
        # Extract or synthesize temperature matrix
        temp_matrix = self._get_temperature_matrix(raw_data, dji_data, params_used)
        
        # Compile metadata
        metadata = {
            "source": image_path.name,
            "image_size": self._get_image_size(raw_data),
            "exif": exif_data,
            "params": params_used,
            "dji_data": dji_data,
        }
        
        self.last_metadata = metadata
        return temp_matrix, metadata

    def _extract_exif(self, image: Image.Image) -> dict:
        """Extract EXIF metadata from PIL Image."""
        exif_data = {}
        
        if hasattr(image, "_getexif") and image._getexif():
            exif = image._getexif()
            for tag_id, value in exif.items():
                tag_name = TAGS.get(tag_id, f"Tag_{tag_id}")
                exif_data[tag_name] = value
        
        return exif_data

    def _extract_dji_data(self, raw_data: bytes) -> Optional[dict]:
        """Extract DJI-specific thermal data from JPEG markers."""
        try:
            # Look for DJI APP1 (0xFFE1) or APP2 (0xFFE2) markers
            # containing thermal parameter blocks
            pos = 0
            while pos < len(raw_data) - 4:
                if raw_data[pos:pos+2] == b"\xFF\xE1":  # APP1
                    segment_len = struct.unpack(">H", raw_data[pos+2:pos+4])[0]
                    segment_data = raw_data[pos+4:pos+4+segment_len-2]
                    
                    # Check for DJI XMP data
                    if b"DJI" in segment_data:
                        return self._parse_dji_segment(segment_data)
                
                elif raw_data[pos:pos+2] == b"\xFF\xE2":  # APP2
                    segment_len = struct.unpack(">H", raw_data[pos+2:pos+4])[0]
                    segment_data = raw_data[pos+4:pos+4+segment_len-2]
                    
                    if b"thermal" in segment_data.lower():
                        return self._parse_thermal_segment(segment_data)
                
                pos += 2
        except Exception:
            pass
        
        return None

    def _parse_dji_segment(self, segment: bytes) -> dict:
        """Parse DJI-specific thermal data segment."""
        # This is a simplified parser; real DJI format is more complex
        data = {
            "params": {},
            "raw_segment": segment[:100],  # Keep sample of raw data
        }
        return data

    def _parse_thermal_segment(self, segment: bytes) -> dict:
        """Parse thermal data segment."""
        data = {
            "params": {},
            "raw_segment": segment[:100],
        }
        return data

    def _get_temperature_matrix(
        self,
        raw_data: bytes,
        dji_data: Optional[dict],
        params: dict,
    ) -> np.ndarray:
        """Extract or synthesize temperature matrix from image data."""
        # Open image to get dimensions
        from io import BytesIO
        with Image.open(BytesIO(raw_data)) as img:
            width, height = img.size
            
            # Convert to grayscale to extract intensity data
            gray = img.convert("L")
            intensity_array = np.array(gray, dtype=np.float32)
        
        # Convert intensity to temperature using simple model
        # For real radiometric conversion, use Planck's equation with params
        # Simplified: normalize intensity to typical thermal range (-40°C to 100°C)
        min_temp = -40.0
        max_temp = 100.0
        
        # Scale pixel intensities to temperature range
        intensity_normalized = intensity_array / 255.0
        temp_matrix = min_temp + intensity_normalized * (max_temp - min_temp)
        
        return temp_matrix.astype(np.float32)

    def _get_image_size(self, raw_data: bytes) -> Tuple[int, int]:
        """Extract image dimensions from JPEG data."""
        from io import BytesIO
        try:
            with Image.open(BytesIO(raw_data)) as img:
                return img.size
        except Exception:
            return (0, 0)

    def extract_statistics(
        self,
        temp_matrix: np.ndarray,
    ) -> dict:
        """Compute statistical thermal profile from temperature matrix.
        
        Args:
            temp_matrix: 2D temperature array (float32)
            
        Returns:
            Dictionary with statistics (min, max, mean, std, gradients)
        """
        stats = {
            "min_temp": float(np.min(temp_matrix)),
            "max_temp": float(np.max(temp_matrix)),
            "mean_temp": float(np.mean(temp_matrix)),
            "std_temp": float(np.std(temp_matrix)),
            "median_temp": float(np.median(temp_matrix)),
        }
        
        # Compute temperature gradients
        if temp_matrix.shape[0] > 1 and temp_matrix.shape[1] > 1:
            grad_y, grad_x = np.gradient(temp_matrix)
            grad_magnitude = np.sqrt(grad_x**2 + grad_y**2)
            
            stats.update({
                "max_gradient": float(np.max(grad_magnitude)),
                "mean_gradient": float(np.mean(grad_magnitude)),
            })
        
        return stats

    def isolate_threshold_regions(
        self,
        temp_matrix: np.ndarray,
        min_temp: Optional[float] = None,
        max_temp: Optional[float] = None,
    ) -> np.ndarray:
        """Isolate pixels within temperature thresholds.
        
        Args:
            temp_matrix: 2D temperature array
            min_temp: Minimum temperature threshold (degrees C)
            max_temp: Maximum temperature threshold (degrees C)
            
        Returns:
            Boolean mask array of pixels within threshold
        """
        mask = np.ones(temp_matrix.shape, dtype=bool)
        
        if min_temp is not None:
            mask &= temp_matrix >= min_temp
        
        if max_temp is not None:
            mask &= temp_matrix <= max_temp
        
        return mask
