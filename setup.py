"""Setup configuration for thermal-tuning package."""

from setuptools import find_packages, setup

with open("README.md", "r", encoding="utf-8") as f:
    long_description = f.read()

setup(
    name="thermal-tuning",
    version="0.1.0",
    author="Thermal Tuning Contributors",
    description="Automated batch processing for thermal imagery: extract matrices, compute statistics, export GeoTIFFs",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/gcasillas/thermal-tuning",
    packages=find_packages(),
    python_requires=">=3.8",
    install_requires=[
        "numpy>=1.19.0",
        "Pillow>=8.0.0",
    ],
    extras_require={
        "geotiff": ["gdal>=3.0"],
        "visualization": ["matplotlib>=3.3.0"],
        "dev": [
            "pytest>=6.0",
            "pytest-cov>=2.10.0",
            "black>=21.0",
            "flake8>=3.9.0",
            "mypy>=0.900",
        ],
    },
    entry_points={
        "console_scripts": [
            "thermal-tuning=thermal_tuning.cli:main",
        ],
    },
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Science/Research",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Scientific/Engineering :: Image Processing",
    ],
)
