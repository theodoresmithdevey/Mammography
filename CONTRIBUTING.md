# Contributing to MammoNet Data Pipeline

We welcome contributions to the MammoNet Data Pipeline project! This document provides guidelines for contributing to the project.

## Getting Started

1. Fork the repository
2. Clone your fork locally
3. Create a new branch for your feature or bug fix
4. Make your changes
5. Submit a pull request

## Development Setup

1. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Configure Kaggle API credentials if working with data downloading

## Code Style

- Follow PEP 8 guidelines
- Use meaningful variable and function names
- Add docstrings to all functions and classes
- Keep functions focused and single-purpose
- Add type hints where appropriate

## Testing

Before submitting a pull request:

1. Run existing tests:
   ```bash
   pytest tests/
   ```

2. Add tests for new functionality
3. Ensure all tests pass
4. Test with sample data first before processing full datasets

## Pull Request Process

1. Update the README.md with details of changes if applicable
2. Ensure your code follows the existing style and conventions
3. Update documentation as needed
4. Include a clear description of the changes in your PR
5. Reference any related issues

## Reporting Issues

When reporting issues, please include:
- Python version
- Operating system
- Complete error messages
- Steps to reproduce the issue
- Relevant configuration details

## Adding New Datasets

To add support for a new dataset:

1. Add dataset configuration to `config.yaml`
2. Implement dataset-specific extraction logic in `src/03_standardize.py`
3. Add patient ID extraction pattern in `src/utils.py`
4. Update documentation with dataset details
5. Add tests for the new dataset processing

## Documentation

- Update inline comments for complex logic
- Maintain docstrings for all public functions
- Update README for user-facing changes
- Document any new configuration options

## Questions?

Feel free to open an issue for any questions about contributing.