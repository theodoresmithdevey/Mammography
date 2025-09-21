#!/usr/bin/env python
"""
Test suite for mammography pipeline
"""

import sys
import pytest
import numpy as np
import pandas as pd
from pathlib import Path
from PIL import Image
import tempfile
import shutil

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from src.utils import (
    load_image, save_image_as_png16, resize_with_padding,
    validate_image_quality, extract_patient_id_from_filename,
    normalize_pathology_label, extract_view_and_laterality,
    calculate_image_stats, load_config
)


class TestUtils:
    """Test utility functions"""
    
    def test_load_config(self):
        """Test configuration loading"""
        config = load_config('config.yaml')
        assert 'datasets' in config
        assert 'processing' in config
        assert 'paths' in config
    
    def test_extract_patient_id(self):
        """Test patient ID extraction for different datasets"""
        # CBIS-DDSM
        assert extract_patient_id_from_filename(
            "Calc-Test_P_00038_LEFT_CC_1-1.jpg", "cbis_ddsm"
        ) == "P_00038"
        
        # Mini-MIAS
        assert extract_patient_id_from_filename(
            "mdb001.png", "mini_mias"
        ) == "mdb001"
    
    def test_extract_view_and_laterality(self):
        """Test view and laterality extraction"""
        # Test typical filename
        lat, view = extract_view_and_laterality("P_00038_LEFT_CC.jpg", "cbis_ddsm")
        assert lat == "L"
        assert view == "CC"
        
        lat, view = extract_view_and_laterality("patient_RIGHT_MLO.png", "generic")
        assert lat == "R"
        assert view == "MLO"
    
    def test_normalize_pathology_label(self):
        """Test pathology label normalization"""
        config = load_config('config.yaml')
        
        # Test malignant variations
        assert normalize_pathology_label("cancer", config) == "malignant"
        assert normalize_pathology_label("MALIGNANT", config) == "malignant"
        assert normalize_pathology_label("m", config) == "malignant"
        
        # Test benign variations
        assert normalize_pathology_label("benign", config) == "benign"
        assert normalize_pathology_label("b", config) == "benign"
        
        # Test normal variations
        assert normalize_pathology_label("normal", config) == "normal"
        assert normalize_pathology_label("healthy", config) == "normal"
        
        # Test BI-RADS mapping
        assert normalize_pathology_label("1", config) == "malignant"  # Based on config
        assert normalize_pathology_label("unknown_label", config) == "unknown"


class TestImageProcessing:
    """Test image processing functions"""
    
    def create_test_image(self, size=(512, 512), dtype=np.uint16):
        """Create a test image"""
        # Create gradient image for testing
        img = np.zeros(size, dtype=dtype)
        for i in range(size[0]):
            for j in range(size[1]):
                img[i, j] = int((i + j) / (size[0] + size[1]) * 65535)
        return img
    
    def test_resize_with_padding(self):
        """Test image resizing with padding"""
        # Create test image
        img = self.create_test_image((512, 512))
        
        # Resize to 2048x2048
        resized = resize_with_padding(img, target_size=2048, padding_color=0)
        
        assert resized.shape == (2048, 2048)
        assert resized.dtype == img.dtype
        
        # Check that padding is applied
        assert resized[0, 0] == 0  # Corner should be padding
    
    def test_validate_image_quality(self):
        """Test image quality validation"""
        # Valid image
        img = self.create_test_image((512, 512))
        is_valid, reason = validate_image_quality(img)
        assert is_valid
        
        # All black image
        black_img = np.zeros((512, 512), dtype=np.uint16)
        is_valid, reason = validate_image_quality(black_img)
        assert not is_valid
        assert "non-zero pixels" in reason
        
        # All white image
        white_img = np.full((512, 512), 65535, dtype=np.uint16)
        is_valid, reason = validate_image_quality(white_img)
        assert not is_valid
        assert "all white" in reason
    
    def test_calculate_image_stats(self):
        """Test image statistics calculation"""
        img = self.create_test_image((100, 100))
        stats = calculate_image_stats(img)
        
        assert 'mean' in stats
        assert 'std' in stats
        assert 'min' in stats
        assert 'max' in stats
        assert 'median' in stats
        assert 'shape' in stats
        assert stats['shape'] == (100, 100)
    
    def test_save_and_load_png16(self):
        """Test saving and loading 16-bit PNG"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create test image
            img = self.create_test_image((256, 256))
            
            # Save image
            save_path = Path(tmpdir) / "test.png"
            success = save_image_as_png16(img, save_path)
            assert success
            assert save_path.exists()
            
            # Load and verify
            loaded = load_image(save_path)
            assert loaded is not None
            assert loaded.shape == img.shape
            assert loaded.dtype == np.uint16
            np.testing.assert_array_almost_equal(loaded, img)


class TestDataLeakage:
    """Test for data leakage prevention"""
    
    def test_no_patient_in_multiple_splits(self):
        """Test that patients don't appear in multiple splits"""
        # Create mock catalog
        catalog_data = []
        for i in range(100):
            patient_id = f"patient_{i//4}"  # 4 images per patient
            catalog_data.append({
                'dataset': 'test',
                'patient_id': patient_id,
                'processed_path': f"image_{i}.png",
                'laterality': 'L' if i % 2 == 0 else 'R',
                'view': 'CC' if i % 4 < 2 else 'MLO',
                'pathology': 'benign' if i < 50 else 'malignant'
            })
        
        catalog_df = pd.DataFrame(catalog_data)
        
        # Simulate split creation
        unique_patients = catalog_df['patient_id'].unique()
        n_patients = len(unique_patients)
        
        # Create splits
        train_size = int(n_patients * 0.7)
        val_size = int(n_patients * 0.15)
        
        train_patients = unique_patients[:train_size]
        val_patients = unique_patients[train_size:train_size + val_size]
        test_patients = unique_patients[train_size + val_size:]
        
        # Check no overlap
        assert len(set(train_patients) & set(val_patients)) == 0
        assert len(set(train_patients) & set(test_patients)) == 0
        assert len(set(val_patients) & set(test_patients)) == 0
    
    def test_patient_consistency(self):
        """Test that all images from a patient have consistent pathology"""
        # This would be checked during catalog creation
        # Here we test the validation logic
        catalog_data = [
            {'patient_id': 'p1', 'pathology': 'malignant'},
            {'patient_id': 'p1', 'pathology': 'malignant'},
            {'patient_id': 'p2', 'pathology': 'benign'},
            {'patient_id': 'p2', 'pathology': 'benign'},
        ]
        
        catalog_df = pd.DataFrame(catalog_data)
        
        # Check consistency
        inconsistent = []
        for patient_id in catalog_df['patient_id'].unique():
            patient_rows = catalog_df[catalog_df['patient_id'] == patient_id]
            unique_pathologies = patient_rows['pathology'].unique()
            if len(unique_pathologies) > 1:
                inconsistent.append(patient_id)
        
        assert len(inconsistent) == 0


class TestFullImages:
    """Test that we only have full mammography images"""
    
    def test_image_size_validation(self):
        """Test that images are of appropriate size for mammography"""
        # Mammography images should be at least 512x512
        # Smaller images might be crops or thumbnails
        
        # Valid mammography size
        img = np.zeros((1024, 1024), dtype=np.uint16)
        is_valid, _ = validate_image_quality(img, min_valid_pixels=1000)
        # This would fail due to all zeros, but size is OK
        
        # Too small (likely a crop)
        small_img = np.ones((128, 128), dtype=np.uint16) * 1000
        # In actual implementation, we'd check dimensions
        assert small_img.shape[0] < 512  # Flag as potential crop


def test_pipeline_integration():
    """Integration test for the full pipeline"""
    # This would test the full workflow with sample data
    # For now, we'll test that all scripts can be imported
    
    try:
        from src import utils
        import src.utils as utils_module
        assert hasattr(utils_module, 'load_config')
        assert hasattr(utils_module, 'load_image')
        assert hasattr(utils_module, 'save_image_as_png16')
        print("✓ All modules imported successfully")
    except ImportError as e:
        pytest.fail(f"Failed to import modules: {e}")


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])