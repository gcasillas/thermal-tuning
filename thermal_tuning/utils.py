"""Utility functions for thermal image processing."""

from pathlib import Path
from typing import List

import numpy as np
from PIL import Image


def get_thermal_files(
    directory: Path,
    recursive: bool = True,
) -> List[Path]:
    """Find all thermal image files in directory.
    
    Supports:
    - DJI R-JPEG files (.RJPG, .rjpeg)
    - FLIR R-JPEG files (.JPEG with radiometric data)
    - Standard JPEG files (.JPG, .JPEG)
    
    Args:
        directory: Path to search
        recursive: Search subdirectories
        
    Returns:
        List of thermal image file paths
    """
    directory = Path(directory)
    
    if not directory.is_dir():
        raise ValueError(f"Not a directory: {directory}")
    
    thermal_extensions = {
        ".rjpg", ".rjpeg",  # DJI R-JPEG
        ".jpg", ".jpeg",  # FLIR/Standard JPEG
        ".tiff", ".tif",  # TIFF (some thermal cameras)
    }
    
    pattern = "**/*" if recursive else "*"
    files = []
    
    for ext in thermal_extensions:
        for file in directory.glob(f"{pattern}{ext}"):
            if file.is_file():
                files.append(file)
        
        # Case-insensitive search
        for file in directory.glob(f"{pattern}{ext.upper()}"):
            if file.is_file() and file not in files:
                files.append(file)
    
    return sorted(files)


def load_thermal_image(
    image_path: Path,
) -> tuple:
    """Load thermal image and extract basic properties.
    
    Args:
        image_path: Path to thermal image file
        
    Returns:
        (pil_image, dimensions, file_size_bytes)
    """
    image_path = Path(image_path)
    
    if not image_path.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")
    
    img = Image.open(image_path)
    dimensions = img.size
    file_size = image_path.stat().st_size
    
    return img, dimensions, file_size


def normalize_temperature(
    temp_array: np.ndarray,
    output_range: tuple = (0, 255),
) -> np.ndarray:
    """Normalize temperature array to output range.
    
    Args:
        temp_array: Temperature matrix (float32)
        output_range: (min, max) for output
        
    Returns:
        Normalized array as uint8 or uint16
    """
    min_val = np.nanmin(temp_array)
    max_val = np.nanmax(temp_array)
    
    if min_val == max_val:
        return np.zeros_like(temp_array, dtype=np.uint8)
    
    out_min, out_max = output_range
    normalized = (temp_array - min_val) / (max_val - min_val) * (out_max - out_min) + out_min
    
    # Determine output type based on range
    if out_max <= 255:
        return normalized.astype(np.uint8)
    else:
        return normalized.astype(np.uint16)


def apply_colormap(
    temp_array: np.ndarray,
    colormap: str = "turbo",
    min_temp: float = -40,
    max_temp: float = 100,
) -> np.ndarray:
    """Apply color palette to temperature data.
    
    Args:
        temp_array: Temperature matrix
        colormap: Matplotlib colormap name ('turbo', 'hot', 'cool', etc.)
        min_temp: Temperature value for colormap minimum
        max_temp: Temperature value for colormap maximum
        
    Returns:
        RGB array (height x width x 3) with values 0-255
    """
    try:
        import matplotlib.pyplot as plt
        import matplotlib.cm as cm
    except ImportError:
        raise ImportError("Colormap requires matplotlib: pip install matplotlib")
    
    # Normalize to [0, 1]
    normalized = (temp_array - min_temp) / (max_temp - min_temp)
    normalized = np.clip(normalized, 0, 1)
    
    # Apply colormap
    cmap = cm.get_cmap(colormap)
    colored = cmap(normalized)
    
    # Convert to 0-255 RGB (drop alpha channel)
    rgb = (colored[:, :, :3] * 255).astype(np.uint8)
    
    return rgb


def extract_region_of_interest(
    temp_array: np.ndarray,
    bounds: tuple,
) -> np.ndarray:
    """Extract rectangular region from temperature matrix.
    
    Args:
        temp_array: Temperature matrix
        bounds: (x_min, y_min, x_max, y_max) in pixel coordinates
        
    Returns:
        Sub-region of temperature matrix
    """
    x_min, y_min, x_max, y_max = bounds
    return temp_array[y_min:y_max, x_min:x_max]


def compute_thermal_gradient(
    temp_array: np.ndarray,
    direction: str = "both",
) -> np.ndarray:
    """Compute spatial temperature gradient.
    
    Args:
        temp_array: Temperature matrix
        direction: 'x', 'y', or 'both' (returns magnitude)
        
    Returns:
        Gradient array (same shape as input)
    """
    grad_y, grad_x = np.gradient(temp_array)
    
    if direction == "x":
        return np.abs(grad_x)
    elif direction == "y":
        return np.abs(grad_y)
    elif direction == "both":
        return np.sqrt(grad_x**2 + grad_y**2)
    else:
        raise ValueError(f"Unknown direction: {direction}")
