#!/bin/bash

# Mammography Pipeline Runner Script
# This script runs the complete pipeline or individual steps

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}[✓]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[!]${NC} $1"
}

print_error() {
    echo -e "${RED}[✗]${NC} $1"
}

# Function to show usage
show_usage() {
    echo "Usage: $0 [command] [options]"
    echo ""
    echo "Commands:"
    echo "  all           Run the complete pipeline"
    echo "  download      Download datasets from Kaggle"
    echo "  explore       Explore dataset structures"
    echo "  standardize   Standardize images to 2048x2048 16-bit PNG"
    echo "  catalog       Create unified catalog with splits"
    echo "  test          Run test suite"
    echo "  sample        Run pipeline with sample data (100 images per dataset)"
    echo ""
    echo "Options:"
    echo "  --dataset NAME    Process specific dataset only"
    echo "  --force          Force re-download/re-process"
    echo "  --help           Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0 all                    # Run complete pipeline"
    echo "  $0 sample                 # Test with sample data"
    echo "  $0 download               # Just download datasets"
    echo "  $0 standardize --dataset cbis_ddsm  # Process specific dataset"
}

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    print_warning "Virtual environment not found. Creating..."
    python -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
    pip install pytest
else
    source venv/bin/activate
fi

# Parse command
COMMAND=${1:-help}
shift || true

case $COMMAND in
    all)
        print_status "Running complete pipeline..."
        
        print_status "Step 1: Downloading datasets..."
        python src/01_download.py "$@"
        
        print_status "Step 2: Exploring dataset structures..."
        python src/02_explore.py "$@"
        
        print_status "Step 3: Standardizing images..."
        python src/03_standardize.py "$@"
        
        print_status "Step 4: Creating unified catalog..."
        python src/04_create_catalog.py "$@"
        
        print_status "Pipeline completed successfully!"
        ;;
        
    download)
        print_status "Downloading datasets..."
        python src/01_download.py "$@"
        ;;
        
    explore)
        print_status "Exploring dataset structures..."
        python src/02_explore.py "$@"
        ;;
        
    standardize)
        print_status "Standardizing images..."
        python src/03_standardize.py "$@"
        ;;
        
    catalog)
        print_status "Creating unified catalog..."
        python src/04_create_catalog.py "$@"
        ;;
        
    test)
        print_status "Running test suite..."
        pytest tests/ -v "$@"
        ;;
        
    sample)
        print_status "Running pipeline with sample data (100 images per dataset)..."
        
        print_status "Step 1: Downloading datasets..."
        python src/01_download.py
        
        print_status "Step 2: Exploring dataset structures..."
        python src/02_explore.py
        
        print_status "Step 3: Standardizing sample images..."
        python src/03_standardize.py --sample --sample-size 100
        
        print_status "Step 4: Creating unified catalog..."
        python src/04_create_catalog.py
        
        print_status "Sample pipeline completed successfully!"
        ;;
        
    help|--help|-h)
        show_usage
        ;;
        
    *)
        print_error "Unknown command: $COMMAND"
        echo ""
        show_usage
        exit 1
        ;;
esac