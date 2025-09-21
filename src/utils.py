"""
Utility functions for mammography pipeline
"""

import os
import logging
from pathlib import Path
from typing import Optional, Tuple, Dict, Any, Union
import numpy as np
from PIL import Image
import cv2
import pydicom
import yaml
from tqdm import tqdm
import hashlib
import json


def setup_logging(log_dir: str = "logs") -> logging.Logger:
    """Setup logging configuration"""
    Path(log_dir).mkdir(exist_ok=True)
    
    logger = logging.getLogger("mammography_pipeline")
    logger.setLevel(logging.INFO)
    
    # File handler
    fh = logging.FileHandler(f"{log_dir}/pipeline.log")
    fh.setLevel(logging.INFO)
    
    # Console handler
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    
    # Formatter
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    fh.setFormatter(formatter)
    ch.setFormatter(formatter)
    
    logger.addHandler(fh)
    logger.addHandler(ch)
    
    return logger


def load_config(config_path: str = "config.yaml") -> Dict[str, Any]:
    """Load configuration from YAML file"""
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)


def load_image(path: Union[str, Path]) -> Optional[np.ndarray]:
    """
    Load image from various formats (JPG, PNG, DICOM)
    Returns image as numpy array in uint16 format
    """
    path = Path(path)
    
    if not path.exists():
        return None
    
    try:
        if path.suffix.lower() in ['.dcm', '.dicom']:
            # Load DICOM
            ds = pydicom.dcmread(str(path))
            image = ds.pixel_array
            
            # Apply DICOM windowing if available
            if hasattr(ds, 'WindowCenter') and hasattr(ds, 'WindowWidth'):
                window_center = float(ds.WindowCenter[0] if isinstance(ds.WindowCenter, pydicom.multival.MultiValue) else ds.WindowCenter)
                window_width = float(ds.WindowWidth[0] if isinstance(ds.WindowWidth, pydicom.multival.MultiValue) else ds.WindowWidth)
                image = apply_dicom_window(image, window_center, window_width)
            else:
                # For mammography without window settings, apply adaptive normalization
                # This helps with INbreast and similar datasets that appear very dark
                if image.dtype == np.uint16 and image.max() < 10000:
                    # Image is using only lower portion of 16-bit range
                    # Apply percentile-based normalization to use full range
                    p1 = np.percentile(image[image > 0], 1) if np.any(image > 0) else 0
                    p99 = np.percentile(image[image > 0], 99) if np.any(image > 0) else image.max()
                    if p99 > p1:
                        image = np.clip(image, p1, p99)
                        image = ((image - p1) / (p99 - p1) * 65535).astype(np.uint16)
            
            # Normalize to uint16
            if image.dtype != np.uint16:
                image = normalize_to_uint16(image)
                
        elif path.suffix.lower() in ['.jpg', '.jpeg', '.png', '.tif', '.tiff', '.bmp', '.pgm']:
            # Load regular image
            image = np.array(Image.open(str(path)))
            
            # Convert to grayscale if needed
            if len(image.shape) == 3:
                image = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
            
            # Convert to uint16 if needed
            if image.dtype == np.uint8:
                image = image.astype(np.uint16) * 257  # Scale 8-bit to 16-bit
            elif image.dtype != np.uint16:
                image = normalize_to_uint16(image)
                
        else:
            return None
            
        return image
        
    except Exception as e:
        logging.error(f"Error loading image {path}: {e}")
        return None


def apply_dicom_window(image: np.ndarray, window_center: float, window_width: float) -> np.ndarray:
    """Apply DICOM windowing to image"""
    window_min = window_center - window_width / 2
    window_max = window_center + window_width / 2
    
    image = np.clip(image, window_min, window_max)
    image = ((image - window_min) / (window_max - window_min)) * 65535
    
    return image.astype(np.uint16)


def normalize_to_uint16(image: np.ndarray) -> np.ndarray:
    """Normalize any image array to uint16 range"""
    # Get min and max values
    min_val = image.min()
    max_val = image.max()
    
    if max_val == min_val:
        return np.zeros_like(image, dtype=np.uint16)
    
    # Normalize to 0-65535 range
    normalized = (image - min_val) / (max_val - min_val) * 65535
    
    return normalized.astype(np.uint16)


def save_image_as_png16(image: np.ndarray, path: Union[str, Path]) -> bool:
    """Save image as 16-bit PNG with validation"""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    
    try:
        # Ensure uint16
        if image.dtype != np.uint16:
            image = normalize_to_uint16(image)
        
        # Save using PIL
        img_pil = Image.fromarray(image, mode='I;16')
        img_pil.save(str(path), 'PNG')
        
        return True
        
    except Exception as e:
        logging.error(f"Error saving image to {path}: {e}")
        return False


def resize_with_padding(image: np.ndarray, target_size: int = 2048, 
                       padding_color: int = 0) -> np.ndarray:
    """
    Resize image to target size with padding to maintain aspect ratio
    Uses high-quality Lanczos interpolation
    """
    h, w = image.shape[:2]
    
    # Calculate scale to fit within target size
    scale = min(target_size / h, target_size / w)
    
    # Calculate new dimensions
    new_h = int(h * scale)
    new_w = int(w * scale)
    
    # Resize image
    resized = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_LANCZOS4)
    
    # Create padded image
    padded = np.full((target_size, target_size), padding_color, dtype=image.dtype)
    
    # Calculate padding offsets (center the image)
    y_offset = (target_size - new_h) // 2
    x_offset = (target_size - new_w) // 2
    
    # Place resized image in center
    padded[y_offset:y_offset + new_h, x_offset:x_offset + new_w] = resized
    
    return padded


def extract_patient_id_from_filename(filename: str, dataset_name: str) -> str:
    """
    Extract patient ID from filename based on dataset-specific patterns
    """
    filename = Path(filename).stem  # Remove extension
    
    if dataset_name == "cbis_ddsm":
        # For CBIS-DDSM, files are like "1-232.jpg" 
        # Just use the filename without extension as ID
        return filename
            
    elif dataset_name == "mini_mias":
        # Pattern: mdb001.pgm -> extract just the number part
        # Each patient typically has 2 views (e.g., mdb001 and mdb002 might be same patient)
        # But Mini-MIAS doesn't have clear patient grouping, so use full name
        return filename
        
    elif dataset_name == "vindr":
        # VinDr uses study_id as patient ID, but that's in metadata
        # The filename is a hash, not the patient ID
        # This should be handled via metadata, not filename
        # For now, return the hash, but this needs metadata lookup
        return filename
            
    elif dataset_name == "dmid":
        # DMID files are like IMG001.png - each number is a unique patient
        # Some patients have multiple views
        base = filename.upper()  # Normalize to uppercase
        # Remove any suffix like _L or _R if present
        if '_' in base:
            base = base.split('_')[0]
        return base
        
    elif dataset_name == "kau_bcmd":
        # KAU-BCMD: Extract patient ID without view/laterality
        # Pattern: "2018_BC004221_ CC_L" -> "2018_BC004221"
        # Note: There's a space after the patient ID before the view type
        # First remove the extension if present
        base = filename
        if '.' in base:
            base = base.rsplit('.', 1)[0]
        
        # The patient ID is year_BCnumber (e.g., "2018_BC004221")
        # It's followed by "_ " (underscore and space) then view and laterality
        if '_ ' in base:
            # Split on the underscore-space pattern
            patient_id = base.split('_ ')[0]
            return patient_id
        
        # Fallback: try the old method
        parts = filename.split('_')
        if len(parts) >= 2:
            return '_'.join(parts[:2])
        return filename
        
    elif dataset_name == "cmmd":
        # CMMD files are like "1-1.dcm", "1-2.dcm" - just use as is
        # The real patient ID will be extracted from the path
        return filename
        
    elif dataset_name == "inbreast":
        # INbreast DICOM files start with patient ID
        # e.g., "22670301_98429c0bdf78c0c7_MG_L_CC_ANON.dcm" -> "22670301"
        parts = filename.split('_')
        if len(parts) > 0:
            return parts[0]
    
    # Default: use filename without extension
    return filename


def extract_patient_id_from_path(file_path: Path, dataset_name: str) -> str:
    """
    Extract patient ID from full file path based on dataset-specific patterns
    """
    if dataset_name == "cmmd":
        # CMMD: Extract D1-#### or D2-#### from path
        # Path like: cmmd/TheChineseMammographyDatabase/CMMD/D1-0689/...
        for part in file_path.parts:
            if part.startswith('D1-') or part.startswith('D2-'):
                return part
        # Fallback to filename
        return file_path.stem
        
    elif dataset_name == "cbis_ddsm":
        # Use just the filename for CBIS-DDSM
        return file_path.stem
        
    elif dataset_name == "vindr":
        # VinDr: Patient ID is the parent directory name
        # Path structure: images_png/{patient_id}/{image_hash}.png
        # The parent directory IS the patient_id
        return file_path.parent.name
        
    else:
        # For other datasets, use the filename-based extraction
        return extract_patient_id_from_filename(file_path.name, dataset_name)


def calculate_image_stats(image: np.ndarray) -> Dict[str, float]:
    """Calculate basic statistics for an image"""
    return {
        'mean': float(np.mean(image)),
        'std': float(np.std(image)),
        'min': float(np.min(image)),
        'max': float(np.max(image)),
        'median': float(np.median(image)),
        'p25': float(np.percentile(image, 25)),
        'p75': float(np.percentile(image, 75)),
        'non_zero_pixels': int(np.count_nonzero(image)),
        'shape': image.shape
    }


def validate_image_quality(image: np.ndarray, min_valid_pixels: int = 1000) -> Tuple[bool, str]:
    """
    Validate image quality
    Returns (is_valid, reason)
    """
    # Check if image is not None
    if image is None:
        return False, "Image is None"
    
    # Check dimensions
    if len(image.shape) != 2:
        return False, f"Invalid dimensions: {image.shape}"
    
    # Check if not all black
    non_zero = np.count_nonzero(image)
    if non_zero < min_valid_pixels:
        return False, f"Too few non-zero pixels: {non_zero}"
    
    # Check if not all white
    if np.all(image == np.max(image)):
        return False, "Image is all white"
    
    # Check for reasonable intensity distribution
    std = np.std(image)
    if std < 1:
        return False, f"No variation in image (std={std})"
    
    return True, "Valid"


def create_progress_bar(total: int, description: str = "") -> tqdm:
    """Create a simple tqdm progress bar"""
    return tqdm(total=total, desc=description, unit='items')


def log_message(message: str, level: str = 'info', logger: Optional[logging.Logger] = None):
    """Simple logging wrapper"""
    if logger is None:
        logger = logging.getLogger("mammography_pipeline")
    
    if level == 'info':
        logger.info(message)
    elif level == 'warning':
        logger.warning(message)
    elif level == 'error':
        logger.error(message)
    elif level == 'debug':
        logger.debug(message)


def compute_file_hash(filepath: Union[str, Path], algorithm: str = 'md5') -> str:
    """Compute hash of a file for verification"""
    path = Path(filepath)
    
    if not path.exists():
        return ""
    
    hash_func = hashlib.md5() if algorithm == 'md5' else hashlib.sha256()
    
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_func.update(chunk)
    
    return hash_func.hexdigest()


def save_json(data: Any, filepath: Union[str, Path]):
    """Save data to JSON file"""
    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(path, 'w') as f:
        json.dump(data, f, indent=2, default=str)


def load_json(filepath: Union[str, Path]) -> Any:
    """Load data from JSON file"""
    with open(filepath, 'r') as f:
        return json.load(f)


def get_file_size_mb(filepath: Union[str, Path]) -> float:
    """Get file size in MB"""
    path = Path(filepath)
    if path.exists():
        return path.stat().st_size / (1024 * 1024)
    return 0.0


def ensure_dir_exists(path: Union[str, Path]) -> Path:
    """Ensure directory exists, create if not"""
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    return path


def normalize_pathology_label(label: str, config: Dict[str, Any]) -> str:
    """
    Normalize pathology label to standard format
    Returns: 'malignant', 'benign', 'normal', or 'unknown'
    """
    if not label:
        return 'unknown'
    
    label = str(label).lower().strip()
    
    # Check pathology mapping
    pathology_mapping = config.get('pathology_mapping', {})
    
    for category, patterns in pathology_mapping.items():
        if label in [p.lower() for p in patterns]:
            return category
    
    # Check if it's a BI-RADS score
    birads_mapping = config.get('birads_mapping', {})
    if label in birads_mapping:
        return birads_mapping[label]
    
    return 'unknown'


def extract_view_and_laterality(filename: str, dataset_name: str) -> Tuple[str, str]:
    """
    Extract view (CC/MLO) and laterality (L/R) from filename
    Returns (laterality, view) - both uppercase
    """
    filename = filename.upper()
    
    # Common patterns
    laterality = 'U'  # Unknown
    view = 'U'  # Unknown
    
    # Check for laterality
    if 'LEFT' in filename or '_L_' in filename or '_L.' in filename:
        laterality = 'L'
    elif 'RIGHT' in filename or '_R_' in filename or '_R.' in filename:
        laterality = 'R'
    
    # Check for view
    if 'CC' in filename or '_CC_' in filename or '_CC.' in filename:
        view = 'CC'
    elif 'MLO' in filename or '_MLO_' in filename or '_MLO.' in filename:
        view = 'MLO'
    elif 'ML' in filename and 'MLO' not in filename:
        view = 'ML'
    
    return laterality, view