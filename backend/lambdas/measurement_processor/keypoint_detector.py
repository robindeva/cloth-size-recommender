import cv2
import numpy as np
import mediapipe as mp
from typing import Dict, List, Tuple

class KeypointDetector:
    def __init__(self):
        self.mp_pose = mp.solutions.pose
        self.pose = self.mp_pose.Pose(
            static_image_mode=True,
            min_detection_confidence=0.5,
            model_complexity=2
        )
        
    def detect_keypoints(self, image: np.ndarray) -> Dict:
        """
        Detect body keypoints using MediaPipe
        """
        # Convert BGR to RGB
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        results = self.pose.process(image_rgb)
        
        if not results.pose_landmarks:
            return None
            
        # Extract keypoints
        keypoints = {}
        h, w = image.shape[:2]
        
        landmark_names = {
            11: 'left_shoulder',
            12: 'right_shoulder',
            23: 'left_hip',
            24: 'right_hip',
            25: 'left_knee',
            26: 'right_knee',
            27: 'left_ankle',
            28: 'right_ankle',
            13: 'left_elbow',
            14: 'right_elbow',
            15: 'left_wrist',
            16: 'right_wrist'
        }
        
        for idx, name in landmark_names.items():
            landmark = results.pose_landmarks.landmark[idx]
            keypoints[name] = {
                'x': landmark.x * w,
                'y': landmark.y * h,
                'z': landmark.z,
                'visibility': landmark.visibility
            }
            
        return keypoints
    
    def calculate_pixel_to_cm_ratio(self, keypoints: Dict, user_height_cm: float) -> float:
        """
        Calculate pixel to cm conversion ratio using user's height
        """
        # Calculate body height in pixels (from head to ankle)
        if 'left_ankle' in keypoints and 'left_shoulder' in keypoints:
            # Estimate head position (above shoulder)
            shoulder_y = keypoints['left_shoulder']['y']
            ankle_y = keypoints['left_ankle']['y']
            
            # Add estimated head height (shoulder to top of head ~25cm)
            body_height_pixels = abs(ankle_y - shoulder_y) * 1.15
            
            # Calculate ratio
            pixel_to_cm = user_height_cm / body_height_pixels
            return pixel_to_cm
            
        return None