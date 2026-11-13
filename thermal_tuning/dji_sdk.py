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
            # DJI SDK uses handle-based API:
            # 1. dirp_create_from_rjpeg() - creates handle from R-JPEG data
            # 2. dirp_measure() - extracts temperature matrix
            # 3. dirp_destroy() - releases handle
            
            # Signature: int32_t dirp_create_from_rjpeg(const uint8_t *data, int32_t size, DIRP_HANDLE *ph)
            self.dirp_create_from_rjpeg = self.libdirp.dirp_create_from_rjpeg
            self.dirp_create_from_rjpeg.argtypes = [
                c_char_p,  # R-JPEG data buffer
                c_int32,  # Buffer size
                POINTER(ctypes.c_void_p),  # Output handle pointer
            ]
            self.dirp_create_from_rjpeg.restype = c_int32

            # Signature: int32_t dirp_destroy(DIRP_HANDLE h)
            self.dirp_destroy = self.libdirp.dirp_destroy
            self.dirp_destroy.argtypes = [ctypes.c_void_p]  # Handle
            self.dirp_destroy.restype = c_int32

            # Signature: int32_t dirp_measure(DIRP_HANDLE h, int16_t *temp_image, int32_t size)
            self.dirp_measure = self.libdirp.dirp_measure
            self.dirp_measure.argtypes = [
                ctypes.c_void_p,  # Handle
                POINTER(ctypes.c_int16),  # Output temperature array (int16)
                c_int32,  # Size in int16 elements
            ]
            self.dirp_measure.restype = c_int32

            # Signature: int32_t dirp_get_rjpeg_resolution(DIRP_HANDLE h, dirp_resolution_t *resolution)
            # Note: dirp_resolution_t is a struct with int32_t width; int32_t height;
            self.dirp_get_rjpeg_resolution = self.libdirp.dirp_get_rjpeg_resolution
            self.dirp_get_rjpeg_resolution.argtypes = [
                ctypes.c_void_p,  # Handle
                POINTER(c_int32),  # Output resolution struct (width, height as consecutive int32s)
            ]
            self.dirp_get_rjpeg_resolution.restype = c_int32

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
        
        Uses handle-based API:
        1. dirp_create_from_rjpeg() - creates handle from R-JPEG data
        2. dirp_get_resolution() - gets image dimensions
        3. dirp_measure() - extracts int16 temperature matrix
        4. dirp_destroy() - releases handle
        
        Args:
            jpeg_data: Raw JPEG file bytes
            emissivity: Surface emissivity (0.0-1.0, default 0.98) - unused in basic extraction
            distance: Distance to target in meters (default 5.0) - unused in basic extraction
            ambient_temp: Ambient temperature in Celsius (default 20.0) - unused in basic extraction
            reflected_temp: Reflected temperature in Celsius (default 20.0) - unused in basic extraction
            humidity: Relative humidity % (default 50.0) - unused in basic extraction
            
        Returns:
            (temperature_matrix, metadata): 2D float32 array and extraction metadata
            
        Raises:
            ValueError: If SDK extraction fails or returns invalid data
        """
        handle = None
        
        try:
            # Step 1: Create handle from R-JPEG data
            handle_ptr = ctypes.c_void_p()
            result = self.dirp_create_from_rjpeg(
                jpeg_data,
                len(jpeg_data),
                ctypes.byref(handle_ptr)
            )
            
            if result != 0:
                raise ValueError(
                    f"DJI SDK dirp_create_from_rjpeg() failed with code {result}\n"
                    f"This typically indicates invalid DJI R-JPEG data.\n"
                    f"Error codes: -1=malloc, -2=NULL pointer, -4=invalid RAW, "
                    f"-5=invalid header, -7=parse error"
                )
            
            handle = handle_ptr.value
            if not handle:
                raise ValueError("dirp_create_from_rjpeg returned NULL handle")

            # Step 2: Get image resolution using struct
            # dirp_resolution_t { int32_t width; int32_t height; }
            resolution = (c_int32 * 2)()  # Array of 2 int32s: [width, height]
            result = self.dirp_get_rjpeg_resolution(handle, ctypes.cast(resolution, POINTER(c_int32)))
            
            if result != 0:
                raise ValueError(f"DJI SDK dirp_get_rjpeg_resolution() failed with code {result}")
            
            w = resolution[0]
            h = resolution[1]
            
            if w <= 0 or h <= 0:
                raise ValueError(f"Invalid resolution from SDK: {w}x{h}")

            # Step 3: Allocate buffer for temperature matrix (int16)
            num_pixels = w * h
            temp_buffer = (ctypes.c_int16 * num_pixels)()

            # Step 4: Extract temperature matrix
            # size parameter is in bytes, not number of elements
            buffer_size_bytes = num_pixels * ctypes.sizeof(ctypes.c_int16)
            result = self.dirp_measure(handle, temp_buffer, buffer_size_bytes)
            
            if result != 0:
                raise ValueError(f"DJI SDK dirp_measure() failed with code {result}")

            # Convert to NumPy array and reshape
            temp_array = np.ctypeslib.as_array(temp_buffer)
            # DJI returns int16 as 0.01°C units, convert to float32 Celsius
            temp_matrix = (temp_array.astype(np.float32) / 100.0).reshape((h, w))

            metadata = {
                "extraction_method": "DJI Thermal SDK (libdirp.so) - handle-based API",
                "is_accurate": True,
                "resolution": {"width": w, "height": h},
                "parameters": {
                    "emissivity": emissivity,
                    "distance": distance,
                    "ambient_temp": ambient_temp,
                    "reflected_temp": reflected_temp,
                    "humidity": humidity,
                },
                "sdk_result_code": 0,
            }

            return temp_matrix, metadata

        except Exception as e:
            raise ValueError(f"DJI SDK extraction failed: {e}") from e
        
        finally:
            # Step 5: Clean up handle
            if handle:
                try:
                    self.dirp_destroy(handle)
                except Exception:
                    pass  # Ignore cleanup errors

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
