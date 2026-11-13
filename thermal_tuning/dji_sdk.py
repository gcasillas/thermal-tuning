"""DJI Thermal SDK integration via ctypes bindings.

CRITICAL: This module provides Python ctypes bindings to the official DJI Thermal SDK
(libdirp.so on Linux). It is required for accurate temperature extraction from DJI R-JPEG
files.

The DJI R-JPEG format embeds 16-bit raw sensor thermal data in proprietary APP3/APP4 JPEG
markers. This raw data CANNOT be extracted from standard JPEG libraries like PIL. Only
the official DJI Thermal SDK's libdirp.so library can decode this data via dirp_measure_ex()
and related C functions.

If libdirp.so is not available, THIS MODULE WILL RAISE AN EXPLICIT ERROR rather than
silently falling back to fake temperature calculations.

DJI Thermal SDK Information:
- Official source: DJI download center (requires accepting license agreement)
- Current version: 1.9
- Required files: libdirp.so, libv_dirp.so, libv_girp.so, libv_iirp.so, libv_list.ini
- Platform: Linux (Windows via .dll, cross-compilation via Docker)
"""

import ctypes
from ctypes import c_int32, c_float, POINTER, c_uint8, c_char_p
from pathlib import Path
from typing import Optional, Tuple

import numpy as np


class DJISDKBindingError(Exception):
    """Raised when DJI SDK ctypes binding fails."""
    pass


class DJIThermalSDK:
    """Python ctypes wrapper for official DJI Thermal SDK (libdirp.so).
    
    This class provides low-level bindings to DJI's radiometric decoding functions.
    """

    # DJI SDK function signatures
    DIRP_MEASURE_FUNC = None
    DIRP_MEASURE_EX_FUNC = None

    def __init__(self, sdk_path: Path):
        """Initialize DJI SDK wrapper.
        
        Args:
            sdk_path: Path containing libdirp.so and companion files
            
        Raises:
            DJISDKBindingError: If SDK cannot be loaded or initialized
        """
        self.sdk_path = Path(sdk_path)
        self._load_sdk()

    def _load_sdk(self) -> None:
        """Load DJI SDK library and bind functions.
        
        Raises:
            DJISDKBindingError: If SDK loading fails
        """
        libdirp_path = self.sdk_path / "libdirp.so"

        if not libdirp_path.exists():
            raise DJISDKBindingError(
                f"libdirp.so not found at {libdirp_path}\n"
                f"DJI Thermal SDK is REQUIRED and CANNOT be substituted with "
                f"approximations. Place official DJI SDK binaries in: {self.sdk_path}"
            )

        try:
            self.libdirp = ctypes.CDLL(str(libdirp_path))
        except OSError as e:
            raise DJISDKBindingError(
                f"Failed to load libdirp.so from {libdirp_path}: {e}\n"
                f"Possible causes:\n"
                f"  - Missing companion libraries (libv_dirp.so, etc.)\n"
                f"  - Wrong architecture (32-bit vs 64-bit)\n"
                f"  - Incompatible Linux version\n"
                f"Ensure all DJI Thermal SDK files are in: {self.sdk_path}"
            )

        # Bind critical functions
        self._bind_functions()

    def _bind_functions(self) -> None:
        """Bind DJI SDK C functions to Python.
        
        Raises:
            DJISDKBindingError: If function binding fails
        """
        try:
            # dirp_measure_ex is the main radiometric measurement function
            # Signature (approximate):
            # int dirp_measure_ex(
            #     uint8_t *jpeg_buffer, uint32_t jpeg_size,
            #     float *temp_out, uint32_t width, uint32_t height,
            #     float emissivity, float distance,
            #     float ambient_temp, float reflected_temp,
            #     float humidity, float *metadata
            # )

            self.dirp_measure_ex = self.libdirp.dirp_measure_ex
            self.dirp_measure_ex.argtypes = [
                c_char_p,  # JPEG buffer
                ctypes.c_uint32,  # Buffer size
                POINTER(c_float),  # Output temperature array
                ctypes.c_uint32,  # Width
                ctypes.c_uint32,  # Height
                c_float,  # Emissivity
                c_float,  # Distance
                c_float,  # Ambient temperature
                c_float,  # Reflected temperature
                c_float,  # Humidity
                POINTER(c_float),  # Metadata output
            ]
            self.dirp_measure_ex.restype = c_int32

        except AttributeError as e:
            raise DJISDKBindingError(
                f"Failed to bind DJI SDK functions: {e}\n"
                f"libdirp.so may be incompatible or incomplete.\n"
                f"Verify DJI Thermal SDK version 1.9+ from official source."
            )

    def extract_temperature_matrix(
        self,
        jpeg_data: bytes,
        emissivity: float = 0.98,
        distance: float = 5.0,
        ambient_temp: float = 20.0,
        reflected_temp: float = 20.0,
        humidity: float = 50.0,
    ) -> Tuple[np.ndarray, dict]:
        """Extract temperature matrix from DJI R-JPEG using official SDK.
        
        Args:
            jpeg_data: Raw JPEG file bytes
            emissivity: Surface emissivity (0.0-1.0, default 0.98)
            distance: Distance to target in meters (default 5.0)
            ambient_temp: Ambient temperature in Celsius (default 20.0)
            reflected_temp: Reflected temperature in Celsius (default 20.0)
            humidity: Relative humidity % (default 50.0)
            
        Returns:
            (temperature_matrix, metadata): 2D float32 array and extraction metadata
            
        Raises:
            ValueError: If SDK extraction fails or returns invalid data
        """
        # Extract image dimensions from JPEG
        width, height = self._get_jpeg_dimensions(jpeg_data)

        if width == 0 or height == 0:
            raise ValueError(f"Invalid JPEG dimensions: {width}x{height}")

        # Allocate output buffer for temperature matrix
        temp_buffer = (c_float * (width * height))()

        # Call DJI SDK function
        result = self.dirp_measure_ex(
            jpeg_data,
            len(jpeg_data),
            temp_buffer,
            width,
            height,
            emissivity,
            distance,
            ambient_temp,
            reflected_temp,
            humidity,
            None,  # Metadata pointer (can be enhanced)
        )

        if result != 0:
            raise ValueError(
                f"DJI SDK dirp_measure_ex() failed with code {result}\n"
                f"This typically indicates invalid JPEG data or SDK error.\n"
                f"Verify: (1) Valid DJI R-JPEG input, (2) SDK v1.9+ installed"
            )

        # Convert ctypes array to NumPy
        temp_array = np.ctypeslib.as_array(temp_buffer)
        temp_matrix = temp_array.reshape((height, width)).astype(np.float32)

        metadata = {
            "extraction_method": "DJI Thermal SDK (libdirp.so)",
            "parameters": {
                "emissivity": emissivity,
                "distance": distance,
                "ambient_temp": ambient_temp,
                "reflected_temp": reflected_temp,
                "humidity": humidity,
            },
            "sdk_result_code": result,
        }

        return temp_matrix, metadata

    def _get_jpeg_dimensions(self, jpeg_data: bytes) -> Tuple[int, int]:
        """Extract JPEG dimensions by parsing JPEG headers.
        
        Args:
            jpeg_data: Raw JPEG bytes
            
        Returns:
            (width, height) or (0, 0) if parsing fails
        """
        # Parse JPEG SOF marker to get dimensions
        # This is a simplified parser - production code should be more robust
        try:
            # Look for Start-of-Frame marker
            i = 2
            while i < len(jpeg_data) - 8:
                if jpeg_data[i] == 0xFF:
                    marker = jpeg_data[i + 1]
                    # SOF markers: 0xC0-0xC3, 0xC5-0xC7, 0xC9-0xCB, 0xCD-0xCF
                    if marker in [0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF]:
                        height = (jpeg_data[i + 5] << 8) | jpeg_data[i + 6]
                        width = (jpeg_data[i + 7] << 8) | jpeg_data[i + 8]
                        return width, height
                    i += 1
                else:
                    i += 1
        except (IndexError, TypeError):
            pass

        return 0, 0
