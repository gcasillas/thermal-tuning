"""Unit tests for thermal_tuning package."""

import tempfile
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from thermal_tuning import BatchProcessor, ThermalExtractor
from thermal_tuning.utils import (
    apply_colormap,
    compute_thermal_gradient,
    extract_region_of_interest,
    get_thermal_files,
    normalize_temperature,
)


class TestThermalExtractor:
    """Test ThermalExtractor class."""

    def test_initialization(self):
        """Test extractor initialization."""
        # Use skip_validation=True for testing (exiftool not available in test env)
        extractor = ThermalExtractor(strict_mode=False, skip_validation=True)
        assert extractor is not None
        assert hasattr(extractor, "extract_temperature_matrix")

    def test_extract_statistics(self):
        """Test statistics extraction from temperature matrix."""
        # Use skip_validation=True for testing (exiftool not available in test env)
        extractor = ThermalExtractor(strict_mode=False, skip_validation=True)
        
        # Create mock temperature data
        temp_matrix = np.array([
            [20.0, 25.0, 30.0],
            [22.0, 28.0, 35.0],
            [24.0, 26.0, 32.0],
        ], dtype=np.float32)
        
        stats = extractor.extract_statistics(temp_matrix)
        
        assert "min_temp" in stats
        assert "max_temp" in stats
        assert "mean_temp" in stats
        assert "std_temp" in stats
        assert stats["min_temp"] == 20.0
        assert stats["max_temp"] == 35.0

    def test_isolate_threshold_regions(self):
        """Test threshold-based region isolation."""
        extractor = ThermalExtractor(strict_mode=False, skip_validation=True)
        
        temp_matrix = np.array([
            [10.0, 20.0, 30.0],
            [40.0, 50.0, 60.0],
            [70.0, 80.0, 90.0],
        ], dtype=np.float32)
        
        # Test min threshold (50, 60, 70, 80, 90 = 5 pixels >= 50)
        mask = extractor.isolate_threshold_regions(temp_matrix, min_temp=50.0)
        assert np.sum(mask) == 5
        
        # Test max threshold (10, 20, 30, 40 = 4 pixels <= 40)
        mask = extractor.isolate_threshold_regions(temp_matrix, max_temp=40.0)
        assert np.sum(mask) == 4

    def test_extract_from_image(self):
        """Test extraction from actual JPEG image."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)
            
            # Create a test image
            img_data = np.random.randint(0, 256, (100, 100, 3), dtype=np.uint8)
            img = Image.fromarray(img_data, mode="RGB")
            img_path = tmpdir / "test.jpg"
            img.save(img_path)
            
            extractor = ThermalExtractor(strict_mode=False, skip_validation=True)
            temp_matrix, metadata = extractor.extract_temperature_matrix(img_path)
            
            # Check dimensions match input
            assert temp_matrix.shape == (100, 100)
            assert temp_matrix.dtype == np.float32
            
            # Check metadata
            assert "source" in metadata
            assert metadata["source"] == "test.jpg"


class TestBatchProcessor:
    """Test BatchProcessor class."""

    def test_initialization(self):
        """Test batch processor initialization."""
        processor = BatchProcessor(skip_validation=True)
        assert processor is not None
        assert hasattr(processor, "process_directory")

    def test_process_empty_directory(self):
        """Test processing empty directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            input_dir = Path(tmpdir) / "input"
            output_dir = Path(tmpdir) / "output"
            input_dir.mkdir()
            
            processor = BatchProcessor(skip_validation=True)
            results = processor.process_directory(
                input_dir=input_dir,
                output_dir=output_dir,
                verbose=False,
            )
            
            assert len(results["processed"]) == 0
            assert output_dir.exists()

    def test_process_with_test_images(self):
        """Test processing directory with test images."""
        with tempfile.TemporaryDirectory() as tmpdir:
            input_dir = Path(tmpdir) / "input"
            output_dir = Path(tmpdir) / "output"
            input_dir.mkdir()
            
            # Create test images
            for i in range(2):
                img_data = np.random.randint(0, 256, (50, 50, 3), dtype=np.uint8)
                img = Image.fromarray(img_data, mode="RGB")
                img.save(input_dir / f"thermal_{i}.jpg")
            
            processor = BatchProcessor(skip_validation=True)
            results = processor.process_directory(
                input_dir=input_dir,
                output_dir=output_dir,
                format="npy",
                verbose=False,
            )
            
            # Check results
            assert len(results["processed"]) == 2
            assert len(results["statistics"]) == 2
            
            # Verify output files exist
            for npy_file in output_dir.glob("*.npy"):
                data = np.load(npy_file)
                assert data.shape == (50, 50)
                assert data.dtype == np.float32


class TestUtilityFunctions:
    """Test utility functions."""

    def test_get_thermal_files_empty(self):
        """Test file discovery in empty directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            files = get_thermal_files(Path(tmpdir))
            assert len(files) == 0

    def test_get_thermal_files_with_images(self):
        """Test file discovery with images."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)
            
            # Create test images (PIL can only save these formats)
            for ext in [".jpg", ".tiff"]:
                img_data = np.random.randint(0, 256, (10, 10, 3), dtype=np.uint8)
                img = Image.fromarray(img_data, mode="RGB")
                img.save(tmpdir / f"test{ext}")
            
            # Create RJPG by copying a JPG (since PIL can't save .rjpg)
            img_data = np.random.randint(0, 256, (10, 10, 3), dtype=np.uint8)
            img = Image.fromarray(img_data, mode="RGB")
            img.save(tmpdir / "thermal.jpg")
            (tmpdir / "thermal.jpg").rename(tmpdir / "thermal.RJPG")
            
            files = get_thermal_files(tmpdir)
            assert len(files) == 3  # jpg, tiff, RJPG

    def test_normalize_temperature(self):
        """Test temperature normalization."""
        temp_array = np.array([
            [0, 25, 50],
            [75, 100, 125],
        ], dtype=np.float32)
        
        normalized = normalize_temperature(temp_array, output_range=(0, 255))
        
        assert normalized.min() == 0
        assert normalized.max() == 255
        assert normalized.dtype == np.uint8

    def test_compute_thermal_gradient(self):
        """Test gradient computation."""
        # Create gradient field
        temp_array = np.array([
            [10, 20, 30],
            [20, 30, 40],
            [30, 40, 50],
        ], dtype=np.float32)
        
        grad_x = compute_thermal_gradient(temp_array, direction="x")
        grad_y = compute_thermal_gradient(temp_array, direction="y")
        grad_both = compute_thermal_gradient(temp_array, direction="both")
        
        assert grad_x.shape == temp_array.shape
        assert grad_y.shape == temp_array.shape
        assert grad_both.shape == temp_array.shape

    def test_extract_region_of_interest(self):
        """Test ROI extraction."""
        temp_array = np.arange(36, dtype=np.float32).reshape(6, 6)
        
        roi = extract_region_of_interest(temp_array, bounds=(1, 1, 4, 4))
        
        assert roi.shape == (3, 3)
        # Verify it's the correct region
        assert roi[0, 0] == temp_array[1, 1]

    def test_apply_colormap(self):
        """Test colormap application."""
        pytest.importorskip("matplotlib")
        
        temp_array = np.linspace(-40, 100, 25, dtype=np.float32).reshape(5, 5)
        
        rgb = apply_colormap(temp_array, colormap="turbo", min_temp=-40, max_temp=100)
        
        assert rgb.shape == (5, 5, 3)
        assert rgb.dtype == np.uint8
        assert rgb.min() >= 0
        assert rgb.max() <= 255


@pytest.fixture
def temp_test_image():
    """Create a temporary test thermal image."""
    with tempfile.TemporaryDirectory() as tmpdir:
        img_data = np.random.randint(0, 256, (100, 100, 3), dtype=np.uint8)
        img = Image.fromarray(img_data, mode="RGB")
        img_path = Path(tmpdir) / "test_thermal.jpg"
        img.save(img_path)
        yield img_path


def test_full_workflow(temp_test_image):
    """Integration test: full extraction + statistics + threshold workflow."""
    extractor = ThermalExtractor(strict_mode=False, skip_validation=True)
    
    # Extract temperature
    temp_matrix, metadata = extractor.extract_temperature_matrix(temp_test_image)
    assert temp_matrix.shape == (100, 100)
    
    # Compute statistics
    stats = extractor.extract_statistics(temp_matrix)
    assert "mean_temp" in stats
    assert "max_gradient" in stats
    
    # Apply threshold
    mask = extractor.isolate_threshold_regions(temp_matrix, min_temp=50.0)
    assert mask.dtype == bool
    assert mask.shape == temp_matrix.shape


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
