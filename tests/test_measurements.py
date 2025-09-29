import unittest
import json
import base64
from unittest.mock import Mock, patch

class TestMeasurementSystem(unittest.TestCase):
    
    def test_keypoint_detection(self):
        """Test keypoint detection accuracy"""
        from backend.lambdas.measurement_processor.keypoint_detector import KeypointDetector
        
        # Load test image
        with open('tests/test_images/person_front.jpg', 'rb') as f:
            image_data = f.read()
        
        detector = KeypointDetector()
        # Test implementation
        
    def test_size_mapping(self):
        """Test size mapping logic"""
        from backend.lambdas.size_recommender.size_mapper import SizeMapper
        
        mapper = SizeMapper()
        
        # Test case 1: Perfect fit
        measurements = {'chest': 100, 'waist': 85, 'hips': 100}
        size, confidence, _ = mapper.find_best_size(measurements, 'male')
        self.assertEqual(size, 'M')
        self.assertGreater(confidence, 90)
        
        # Test case 2: Between sizes
        measurements = {'chest': 105, 'waist': 89, 'hips': 105}
        size, confidence, _ = mapper.find_best_size(measurements, 'male')
        self.assertIn(size, ['M', 'L'])
        
if __name__ == '__main__':
    unittest.main()