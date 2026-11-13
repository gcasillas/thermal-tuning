"""Batch processing pipelines for thermal imagery."""

import json
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np

from thermal_tuning.extractor import ThermalExtractor
from thermal_tuning.geotiff import GeoTIFFWriter
from thermal_tuning.utils import get_thermal_files


class BatchProcessor:
    """Batch process folders of thermal images with automated pipelines.
    
    Supports:
    - Batch extraction of temperature matrices to NumPy arrays
    - Statistical analysis and reports
    - GeoTIFF export with GPS metadata preservation
    - Manifest-based processing with configurable parameters
    """

    def __init__(self, skip_validation: bool = False):
        """Initialize batch processor.
        
        Args:
            skip_validation: If True, skip exiftool validation (for testing).
        """
        self.extractor = ThermalExtractor(strict_mode=False, skip_validation=skip_validation)
        self.geotiff_writer = GeoTIFFWriter(strict_mode=False)
        self.processing_log = []

    def process_directory(
        self,
        input_dir: Path,
        output_dir: Path,
        format: str = "npy",
        threshold_c: Optional[float] = None,
        params: Optional[dict] = None,
        manifest_path: Optional[Path] = None,
        verbose: bool = True,
    ) -> Dict[str, list]:
        """Batch process all thermal images in a directory.
        
        Args:
            input_dir: Source directory with thermal images
            output_dir: Destination for processed data
            format: Output format ('npy', 'geotiff', 'both')
            threshold_c: Optional temperature threshold (only include pixels >= this)
            params: Optional override parameters (emissivity, distance, etc.)
            manifest_path: Optional path to write processing manifest
            verbose: Print progress messages
            
        Returns:
            Dictionary with processing results and statistics
        """
        input_dir = Path(input_dir)
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        thermal_files = get_thermal_files(input_dir)
        
        if verbose:
            print(f"Found {len(thermal_files)} thermal images in {input_dir}")
        
        results = {
            "processed": [],
            "failed": [],
            "statistics": [],
        }
        
        for i, image_file in enumerate(thermal_files, 1):
            try:
                if verbose:
                    print(f"[{i}/{len(thermal_files)}] Processing {image_file.name}")
                
                # Extract temperature matrix
                temp_matrix, metadata = self.extractor.extract_temperature_matrix(
                    image_file,
                    params=params,
                )
                
                # Apply threshold if specified
                if threshold_c is not None:
                    mask = self.extractor.isolate_threshold_regions(
                        temp_matrix,
                        min_temp=threshold_c,
                    )
                    # Mask out non-conforming pixels
                    temp_matrix[~mask] = np.nan
                
                # Compute statistics
                stats = self.extractor.extract_statistics(temp_matrix)
                stats["filename"] = image_file.name
                
                # Save outputs
                output_stem = image_file.stem
                
                if format in ("npy", "both"):
                    npy_path = output_dir / f"{output_stem}.npy"
                    np.save(npy_path, temp_matrix)
                    results["processed"].append(str(npy_path))
                
                if format in ("geotiff", "both"):
                    geotiff_path = output_dir / f"{output_stem}.tif"
                    self.geotiff_writer.write(
                        geotiff_path,
                        temp_matrix,
                        metadata=metadata,
                    )
                    results["processed"].append(str(geotiff_path))
                
                # Save metadata JSON
                json_path = output_dir / f"{output_stem}_metadata.json"
                self._save_metadata(json_path, metadata, stats)
                
                results["statistics"].append(stats)
                
            except Exception as e:
                if verbose:
                    print(f"  ERROR: {e}")
                results["failed"].append({
                    "filename": image_file.name,
                    "error": str(e),
                })
        
        # Save processing manifest
        if manifest_path:
            self._write_manifest(manifest_path, results)
        
        if verbose:
            print(f"\nProcessing complete: {len(results['processed'])} succeeded, "
                  f"{len(results['failed'])} failed")
        
        return results

    def _save_metadata(
        self,
        path: Path,
        metadata: dict,
        stats: dict,
    ) -> None:
        """Save metadata and statistics to JSON file."""
        output = {
            "metadata": metadata,
            "statistics": stats,
        }
        
        # Make JSON serializable
        def serialize(obj):
            if isinstance(obj, np.ndarray):
                return obj.tolist()
            elif isinstance(obj, (np.integer, np.floating)):
                return float(obj)
            elif isinstance(obj, bytes):
                return obj.hex()
            # Handle PIL IFDRational and other PIL types
            elif hasattr(obj, 'numerator') and hasattr(obj, 'denominator'):
                # PIL IFDRational - guard against zero denominator
                try:
                    denom = float(obj.denominator)
                    if denom != 0:
                        return float(obj.numerator) / denom
                    else:
                        return str(obj)  # Return as string if division would fail
                except (ValueError, TypeError):
                    return str(obj)
            elif hasattr(obj, '__float__'):
                # Any object that can be converted to float
                try:
                    return float(obj)
                except (ValueError, TypeError):
                    pass
            elif hasattr(obj, '__str__') and type(obj).__module__.startswith('PIL'):
                # Other PIL types - convert to string
                return str(obj)
            raise TypeError(f"Object of type {type(obj)} not JSON serializable")
        
        with open(path, "w") as f:
            json.dump(output, f, indent=2, default=serialize)

    def _write_manifest(
        self,
        path: Path,
        results: Dict[str, list],
    ) -> None:
        """Write processing manifest to JSON file."""
        manifest = {
            "total_processed": len(results["processed"]),
            "total_failed": len(results["failed"]),
            "output_files": results["processed"],
            "failed_files": results["failed"],
            "aggregate_statistics": self._aggregate_stats(results["statistics"]),
        }
        
        with open(path, "w") as f:
            json.dump(manifest, f, indent=2)

    def _aggregate_stats(self, stats_list: List[dict]) -> dict:
        """Aggregate statistics across all processed images."""
        if not stats_list:
            return {}
        
        temps = []
        for stats in stats_list:
            if "mean_temp" in stats and stats["mean_temp"] is not None:
                temps.append(stats["mean_temp"])
        
        if not temps:
            return {}
        
        temps = np.array(temps)
        return {
            "total_images": len(stats_list),
            "global_min_temp": float(np.min(temps)),
            "global_max_temp": float(np.max(temps)),
            "global_mean_temp": float(np.mean(temps)),
            "global_std_temp": float(np.std(temps)),
        }
