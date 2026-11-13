# Contributing to thermal-tuning

Thank you for your interest in contributing to thermal-tuning! This guide will help you get started.

## Development Setup

### 1. Clone and Install

```bash
git clone https://github.com/gcasillas/thermal-tuning.git
cd thermal-tuning

# Install in development mode with all dependencies
pip install -e ".[geotiff,visualization,dev]"
```

### 2. Verify Installation

```bash
# Run tests
pytest tests/ -v

# Run CLI
python -m thermal_tuning.cli --help
```

## Code Style & Quality

This project follows:
- **PEP 8** code style (via `black` and `flake8`)
- **Type hints** for better IDE support
- **Docstrings** for public APIs (Google format)
- **Comments** only for complex logic

### Code Quality Tools

```bash
# Format code
black thermal_tuning/ tests/

# Check style
flake8 thermal_tuning/ tests/

# Type checking
mypy thermal_tuning/

# Run all checks
black thermal_tuning/ && flake8 thermal_tuning/ && pytest tests/
```

## Adding Features

### Workflow

1. **Create a branch**: `git checkout -b feature/my-feature`
2. **Write code** following the style guide above
3. **Add tests** in `tests/test_thermal_tuning.py`
4. **Run tests**: `pytest tests/ -v`
5. **Document** in README.md or EXAMPLES.md if needed
6. **Commit**: Use clear, descriptive messages

### File Structure

```
thermal_tuning/
├── __init__.py           # Public API
├── extractor.py          # ThermalExtractor class
├── processor.py          # BatchProcessor class
├── geotiff.py            # GeoTIFF export
├── utils.py              # Utility functions
└── cli.py                # Command-line interface

tests/
└── test_thermal_tuning.py  # Unit tests
```

## Testing Guidelines

- Write focused tests that verify specific behavior
- Use temporary directories for file I/O tests
- Test both success and failure cases
- Aim for meaningful coverage, not 100% line coverage

Example test structure:

```python
def test_my_feature():
    """Test description."""
    # Setup
    temp_matrix = np.array([[20, 30], [40, 50]], dtype=np.float32)
    
    # Execute
    result = my_function(temp_matrix)
    
    # Verify
    assert result is not None
    assert result.shape == temp_matrix.shape
```

## Commit Message Format

```
Short, imperative title (50 chars max)

Longer description explaining the *why* behind changes,
wrapped at 72 characters. Reference issues with #number.

- Bullet points for multiple changes
- Keep it clear and concise
```

Example:
```
Add temperature gradient computation

Implement spatial gradient calculation for anomaly detection.
Computes magnitude of temperature changes between adjacent pixels.
Useful for identifying thermal hotspots and defects.

Fixes #15
```

## Pull Request Process

1. **Update documentation** if you change APIs
2. **Add tests** for new functionality
3. **Run full test suite**: `pytest tests/ -v`
4. **Push branch** and create PR
5. **Link related issues** in PR description
6. **Respond to review feedback** promptly

## Documentation

### README.md Updates

When adding major features, update:
- Quick Start section
- Features list
- API documentation with examples

### Code Comments

Comment sparingly—code should be self-documenting:
- ✓ Explain *why*, not *what*
- ✓ Clarify non-obvious algorithms
- ✗ Avoid obvious comments like `x = x + 1  # increment x`

### Examples

Add examples to `EXAMPLES.md` when:
- Implementing a significant new workflow
- Adding a major new function
- Demonstrating non-obvious usage

## Architecture Principles

1. **Single Responsibility**: Each class/function does one thing well
2. **Reusability**: Functions should work with various input types
3. **Testing**: Code must be testable in isolation
4. **Documentation**: Public APIs must be documented
5. **Backward Compatibility**: Avoid breaking existing APIs

## Performance Considerations

- Avoid loading entire batches into memory
- Use NumPy operations over Python loops
- Consider streaming for large files
- Profile before optimizing

## Adding New Functionality

### New Image Format

To add support for a new thermal image format:

1. Extend `ThermalExtractor._extract_*()` methods
2. Add file detection to `get_thermal_files()` utility
3. Add tests for format detection and extraction
4. Document in README.md

### New Processing Pipeline

To add a new batch processing feature:

1. Implement in `BatchProcessor` or create new class
2. Add CLI arguments in `cli.py`
3. Update command-line help text
4. Add integration tests
5. Document with examples in EXAMPLES.md

### New Utility Function

To add utility functions:

1. Implement in `utils.py`
2. Add docstring with examples
3. Export from `__init__.py`
4. Add unit tests
5. Document usage in EXAMPLES.md

## Troubleshooting Development

### GDAL Installation Issues

On Ubuntu:
```bash
sudo apt-get install gdal-bin libgdal-dev
python -m pip install --force-reinstall gdal
```

On macOS:
```bash
brew install gdal
pip install gdal
```

### Import Errors

```bash
# Reinstall in development mode
pip install -e .
```

### Test Failures

```bash
# Run with verbose output
pytest tests/ -vv -s

# Run specific test
pytest tests/test_thermal_tuning.py::TestClass::test_method -vv
```

## Getting Help

- **Issues**: Check existing GitHub issues
- **Discussions**: Start a discussion for design questions
- **Slack/Chat**: Refer to project community channels

## Code Review Expectations

- Be open to feedback
- Suggest improvements constructively
- Focus on code, not person
- Reference best practices or standards

## License

By contributing, you agree that your contributions will be licensed under the MIT License.

## Questions?

Feel free to:
1. Open an issue with `[question]` prefix
2. Start a discussion
3. Comment on relevant PRs

Thank you for contributing to thermal-tuning! 🎉
