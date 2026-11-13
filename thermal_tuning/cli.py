"""Command-line interface for thermal image batch processing."""

import argparse
import json
import sys
from pathlib import Path

from thermal_tuning import BatchProcessor, ThermalExtractor
from thermal_tuning.utils import get_thermal_files


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Batch process thermal images: extract temperature matrices, "
                    "compute statistics, and export GeoTIFFs.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Process all images in a directory, save as NumPy arrays
  python -m thermal_tuning.cli input_dir/ output_dir/

  # Export as GeoTIFF with GPS preservation
  python -m thermal_tuning.cli input_dir/ output_dir/ --format geotiff

  # Process with temperature threshold (only pixels >= 40°C)
  python -m thermal_tuning.cli input_dir/ output_dir/ --threshold-c 40

  # Generate processing manifest
  python -m thermal_tuning.cli input_dir/ output_dir/ --manifest results.json

  # Process with custom parameters
  python -m thermal_tuning.cli input_dir/ output_dir/ \\
    --emissivity 0.95 --distance 10 --ambient-temp 25
        """,
    )
    
    parser.add_argument(
        "input_dir",
        type=Path,
        help="Input directory containing thermal images (.RJPG, .JPG, etc.)",
    )
    
    parser.add_argument(
        "output_dir",
        type=Path,
        help="Output directory for processed data",
    )
    
    parser.add_argument(
        "--format",
        choices=["npy", "geotiff", "both"],
        default="npy",
        help="Output format (default: npy)",
    )
    
    parser.add_argument(
        "--threshold-c",
        type=float,
        default=None,
        help="Temperature threshold (°C): only include pixels >= this value",
    )
    
    parser.add_argument(
        "--manifest",
        type=Path,
        default=None,
        help="Write processing manifest to this file",
    )
    
    parser.add_argument(
        "--emissivity",
        type=float,
        default=0.98,
        help="Material emissivity (0.0-1.0, default: 0.98)",
    )
    
    parser.add_argument(
        "--distance",
        type=float,
        default=5.0,
        help="Object distance in meters (default: 5.0)",
    )
    
    parser.add_argument(
        "--ambient-temp",
        type=float,
        default=20.0,
        help="Ambient temperature in Celsius (default: 20.0)",
    )
    
    parser.add_argument(
        "--humidity",
        type=float,
        default=50.0,
        help="Relative humidity in percent (default: 50.0)",
    )
    
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress verbose output",
    )
    
    parser.add_argument(
        "--list",
        action="store_true",
        help="List thermal files in input directory and exit",
    )
    
    args = parser.parse_args()
    
    # Validate input directory
    if not args.input_dir.is_dir():
        print(f"Error: Input directory not found: {args.input_dir}", file=sys.stderr)
        return 1
    
    # List mode
    if args.list:
        files = get_thermal_files(args.input_dir)
        print(f"Found {len(files)} thermal images in {args.input_dir}")
        for f in files:
            size_mb = f.stat().st_size / (1024 * 1024)
            print(f"  {f.name:50s} ({size_mb:7.2f} MB)")
        return 0
    
    # Build parameters from arguments
    params = {
        "emissivity": args.emissivity,
        "distance": args.distance,
        "ambient_temp": args.ambient_temp,
        "humidity": args.humidity,
    }
    
    # Process directory
    processor = BatchProcessor()
    
    try:
        results = processor.process_directory(
            input_dir=args.input_dir,
            output_dir=args.output_dir,
            format=args.format,
            threshold_c=args.threshold_c,
            params=params,
            manifest_path=args.manifest,
            verbose=not args.quiet,
        )
        
        # Print summary
        if not args.quiet:
            print("\n" + "="*60)
            print("PROCESSING SUMMARY")
            print("="*60)
            print(f"Total processed: {len(results['processed'])}")
            print(f"Total failed: {len(results['failed'])}")
            
            if results["statistics"]:
                print("\nTemperature Statistics (across all images):")
                all_means = [s["mean_temp"] for s in results["statistics"] if "mean_temp" in s]
                if all_means:
                    print(f"  Global mean: {sum(all_means)/len(all_means):.2f}°C")
                    print(f"  Min observed: {min(all_means):.2f}°C")
                    print(f"  Max observed: {max(all_means):.2f}°C")
            
            if args.manifest:
                print(f"\nManifest written to: {args.manifest}")
        
        return 0
    
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
