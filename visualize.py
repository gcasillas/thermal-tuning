#!/usr/bin/env python3
"""
CLI wrapper for thermal visualization pipeline.
Provides flexible command-line access to generate publication-ready thermal analytics.
"""

import argparse
import sys
from pathlib import Path
from generate_visuals import generate_all_visuals


def main():
    parser = argparse.ArgumentParser(
        description='Generate publication-ready thermal analysis visualizations',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Generate all visuals using default settings (sample frame 22)
  python3 visualize.py
  
  # Use a different sample frame (e.g., frame 10)
  python3 visualize.py --sample-frame 10
  
  # Specify custom output directory
  python3 visualize.py --output-dir ./thermal_output
  
  # Custom hotspot threshold (e.g., isolate temps above 4.5°C)
  python3 visualize.py --threshold 4.5
        """
    )
    
    parser.add_argument(
        '--output-dir',
        type=Path,
        default=Path('output'),
        help='Directory containing .npy and _metadata.json files (default: output)'
    )
    
    parser.add_argument(
        '--sample-frame',
        type=int,
        default=22,
        help='Frame index for single-frame analysis (default: 22)'
    )
    
    parser.add_argument(
        '--threshold',
        type=float,
        default=None,
        help='Temperature threshold (°C) for hotspot detection. If not specified, '
             'uses adaptive threshold: mean + 1.5σ'
    )
    
    parser.add_argument(
        '--no-flight-map',
        action='store_true',
        help='Skip GPS flight path map generation'
    )
    
    args = parser.parse_args()
    
    # Validate output directory
    if not args.output_dir.exists():
        print(f"Error: Output directory '{args.output_dir}' not found.", file=sys.stderr)
        sys.exit(1)
    
    # Run visualization pipeline
    try:
        results = generate_all_visuals(
            output_dir=args.output_dir,
            sample_frame=args.sample_frame,
            threshold_c=args.threshold
        )
        
        if not results:
            sys.exit(1)
        
        sys.exit(0)
        
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
