import numpy as np
from typing import Dict
import math

class BodyMeasurementCalculator:
    def __init__(self, keypoints: Dict, pixel_to_cm_ratio: float):
        self.keypoints = keypoints
        self.pixel_to_cm = pixel_to_cm_ratio
        
    def calculate_distance(self, point1: str, point2: str) -> float:
        """Calculate distance between two keypoints in cm"""
        if point1 not in self.keypoints or point2 not in self.keypoints:
            return None
            
        p1 = self.keypoints[point1]
        p2 = self.keypoints[point2]
        
        distance_pixels = math.sqrt(
            (p1['x'] - p2['x'])**2 + 
            (p1['y'] - p2['y'])**2
        )
        
        return distance_pixels * self.pixel_to_cm
    
    def estimate_measurements(self) -> Dict:
        """
        Estimate body measurements from keypoints
        """
        measurements = {}
        
        # Shoulder width
        shoulder_width = self.calculate_distance('left_shoulder', 'right_shoulder')
        if shoulder_width:
            measurements['shoulder'] = round(shoulder_width * 1.1, 1)  # Add margin
        
        # Chest (approximate using shoulder width)
        if shoulder_width:
            measurements['chest'] = round(shoulder_width * 2.8, 1)  # Empirical ratio
        
        # Waist (approximate using hip width)
        hip_width = self.calculate_distance('left_hip', 'right_hip')
        if hip_width:
            measurements['waist'] = round(hip_width * 2.5, 1)  # Empirical ratio
            measurements['hips'] = round(hip_width * 3.0, 1)   # Empirical ratio
        
        # Inseam (hip to ankle)
        inseam = self.calculate_distance('left_hip', 'left_ankle')
        if inseam:
            measurements['inseam'] = round(inseam, 1)
        
        # Arm length (shoulder to wrist)
        arm_length = self.calculate_distance('left_shoulder', 'left_wrist')
        if arm_length:
            measurements['arm_length'] = round(arm_length, 1)
        
        return measurements
    
    def calculate_confidence(self) -> float:
        """
        Calculate confidence score based on keypoint visibility
        """
        visibilities = [kp['visibility'] for kp in self.keypoints.values()]
        avg_visibility = np.mean(visibilities)
        
        # Scale to 0-100
        confidence = min(avg_visibility * 100, 100)
        return round(confidence, 1)