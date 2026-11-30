# MicroCell AI Dataset Manager

A modular Python toolkit for managing biomedical microscopy datasets.

## Main Features

- Image scanning and registration
- LabelMe JSON parsing
- YOLO TXT parsing
- Annotation normalization
- Category mapping
- Dataset validation
- JSON/TXT duplicate detection
- Annotation review
- Dataset format conversion
- Dataset statistics and splitting

## Development Environment

- Python 3.11
- PyCharm
- pip
- macOS / Windows

## Installation

Create a virtual environment:

    python3.11 -m venv .venv

Activate it:

    source .venv/bin/activate

Install the project:

    python -m pip install -e ".[dev]"

## Run

    microcell-dataset info

Or:

    python -m microcell_dataset info

## Tests

    pytest

## Code Quality

    ruff check .