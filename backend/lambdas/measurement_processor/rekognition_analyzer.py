import boto3
import json
import logging
from typing import Dict, List, Tuple, Optional
import math

logger = logging.getLogger(__name__)

class RekognitionBodyAnalyzer:
    """
    Amazon Rekognition-based body measurement analyzer
    Uses face detection for scale reference and person detection for body analysis
    """

    def __init__(self):
        self.rekognition = boto3.client('rekognition')

        # Standard face height in cm (average adult face height)
        self.average_face_height_cm = 18.5

        # Enhanced body proportion ratios with gender variations
        self.body_proportions = {
            'face_to_height': 7.5,  # More conservative ratio for accuracy
            'face_to_chest_width': 1.9,  # Adjusted for better chest measurement
            'face_to_shoulder_width': 2.4,  # More accurate shoulder width
            'height_to_inseam': 0.45,  # Conservative inseam ratio
            'chest_to_waist_ratio_male': 0.85,  # Male waist ratio
            'chest_to_waist_ratio_female': 0.75,  # Female waist ratio
            'waist_to_hip_ratio_male': 1.05,  # Male hip ratio
            'waist_to_hip_ratio_female': 1.15,  # Female hip ratio
            'arm_length_ratio': 0.36  # Arm length from total height
        }

    def analyze_body_measurements(self, image_bytes: bytes, user_height_cm: float = None, gender: str = 'unisex') -> Dict:
        """
        Main method to analyze body measurements from image

        Args:
            image_bytes: Raw image data
            user_height_cm: User-provided height for accuracy (optional)

        Returns:
            Dictionary containing measurements and analysis metadata
        """
        try:
            # Step 1: Detect person and get bounding box
            person_analysis = self._detect_person(image_bytes)

            # Step 2: Detect face for scale reference
            face_analysis = self._analyze_face(image_bytes)

            # Step 3: Calculate scale factor
            scale_factor = self._calculate_scale_factor(
                face_analysis, person_analysis, user_height_cm
            )

            # Step 4: Extract body measurements
            measurements = self._extract_measurements(
                person_analysis, face_analysis, scale_factor, gender
            )

            # Step 5: Validate and adjust measurements
            validated_measurements = self._validate_measurements(measurements)

            return {
                'measurements': validated_measurements,
                'confidence': self._calculate_confidence(person_analysis, face_analysis),
                'method': 'rekognition_analysis',
                'scale_factor': scale_factor,
                'analysis_metadata': {
                    'person_detected': person_analysis is not None,
                    'face_detected': face_analysis is not None,
                    'image_quality': self._assess_image_quality(person_analysis)
                }
            }

        except Exception as e:
            logger.error(f"Rekognition analysis failed: {e}")
            raise Exception(f"Body analysis failed: {str(e)}")

    def _detect_person(self, image_bytes: bytes) -> Optional[Dict]:
        """Detect person in image using Rekognition"""
        try:
            response = self.rekognition.detect_labels(
                Image={'Bytes': image_bytes},
                MinConfidence=70,
                Features=['GENERAL_LABELS']
            )

            # Find person-related labels
            person_labels = []
            for label in response['Labels']:
                if label['Name'].lower() in ['person', 'human', 'people', 'man', 'woman']:
                    person_labels.append(label)

            if not person_labels:
                return None

            # Get the most confident person detection
            best_person = max(person_labels, key=lambda x: x['Confidence'])

            # Get bounding box if available
            if best_person.get('Instances'):
                instance = max(best_person['Instances'], key=lambda x: x['Confidence'])
                return {
                    'confidence': best_person['Confidence'],
                    'bounding_box': instance['BoundingBox'],
                    'label': best_person['Name']
                }

            return {
                'confidence': best_person['Confidence'],
                'bounding_box': None,
                'label': best_person['Name']
            }

        except Exception as e:
            logger.error(f"Person detection failed: {e}")
            return None

    def _analyze_face(self, image_bytes: bytes) -> Optional[Dict]:
        """Analyze face for scale reference"""
        try:
            response = self.rekognition.detect_faces(
                Image={'Bytes': image_bytes},
                Attributes=['ALL']
            )

            if not response['FaceDetails']:
                return None

            # Get the largest face (most likely the main subject)
            faces = response['FaceDetails']
            largest_face = max(faces, key=lambda f: f['BoundingBox']['Width'] * f['BoundingBox']['Height'])

            return {
                'bounding_box': largest_face['BoundingBox'],
                'confidence': largest_face['Confidence'],
                'landmarks': largest_face.get('Landmarks', []),
                'pose': {
                    'roll': largest_face.get('Pose', {}).get('Roll', 0),
                    'yaw': largest_face.get('Pose', {}).get('Yaw', 0),
                    'pitch': largest_face.get('Pose', {}).get('Pitch', 0)
                },
                'quality': largest_face.get('Quality', {})
            }

        except Exception as e:
            logger.error(f"Face analysis failed: {e}")
            return None

    def _calculate_scale_factor(self, face_analysis: Dict, person_analysis: Dict, user_height_cm: float = None) -> float:
        """Calculate pixels-to-cm scale factor"""
        try:
            if not face_analysis:
                # Fallback: estimate based on person bounding box
                if person_analysis and person_analysis.get('bounding_box'):
                    person_height_pixels = person_analysis['bounding_box']['Height'] * 1000  # Assume 1000px image height
                    estimated_height_cm = user_height_cm or 170  # Default height
                    return estimated_height_cm / person_height_pixels
                else:
                    return 0.17  # Default fallback ratio

            # Use face for accurate scale calculation
            face_bbox = face_analysis['bounding_box']
            face_height_pixels = face_bbox['Height'] * 1000  # Assume 1000px image height

            if user_height_cm:
                # Calculate face height from user height
                estimated_face_height_cm = user_height_cm / self.body_proportions['face_to_height']
            else:
                # Use average face height
                estimated_face_height_cm = self.average_face_height_cm

            scale_factor = estimated_face_height_cm / face_height_pixels
            logger.info(f"Calculated scale factor: {scale_factor} cm/pixel")

            return scale_factor

        except Exception as e:
            logger.error(f"Scale calculation failed: {e}")
            return 0.17  # Default fallback

    def _extract_measurements(self, person_analysis: Dict, face_analysis: Dict, scale_factor: float, gender: str = 'unisex') -> Dict:
        """Extract body measurements using proportional analysis"""
        measurements = {}

        try:
            if face_analysis:
                face_bbox = face_analysis['bounding_box']
                face_height_pixels = face_bbox['Height'] * 1000
                face_width_pixels = face_bbox['Width'] * 1000

                # Calculate measurements based on face proportions
                face_height_cm = face_height_pixels * scale_factor

                # Estimate total height
                estimated_height = face_height_cm * self.body_proportions['face_to_height']

                # Calculate body measurements with gender-specific proportions
                measurements['chest'] = face_height_cm * self.body_proportions['face_to_chest_width'] * 2.8
                measurements['shoulder_width'] = face_height_cm * self.body_proportions['face_to_shoulder_width']

                # Gender-specific waist and hip calculations
                if gender.lower() == 'female':
                    measurements['waist'] = measurements['chest'] * self.body_proportions['chest_to_waist_ratio_female']
                    measurements['hips'] = measurements['waist'] * self.body_proportions['waist_to_hip_ratio_female']
                else:  # male or unisex
                    measurements['waist'] = measurements['chest'] * self.body_proportions['chest_to_waist_ratio_male']
                    measurements['hips'] = measurements['waist'] * self.body_proportions['waist_to_hip_ratio_male']

                measurements['inseam'] = estimated_height * self.body_proportions['height_to_inseam']
                measurements['arm_length'] = estimated_height * self.body_proportions['arm_length_ratio']

                logger.info(f"Extracted measurements from face analysis: {measurements}")

            elif person_analysis and person_analysis.get('bounding_box'):
                # Fallback: use person bounding box
                person_bbox = person_analysis['bounding_box']
                person_height_pixels = person_bbox['Height'] * 1000
                person_width_pixels = person_bbox['Width'] * 1000

                estimated_height = person_height_pixels * scale_factor
                estimated_width = person_width_pixels * scale_factor

                # Rough estimates based on person dimensions
                measurements['chest'] = estimated_width * 0.85
                measurements['waist'] = estimated_width * 0.72
                measurements['hips'] = estimated_width * 0.88
                measurements['shoulder_width'] = estimated_width * 0.45
                measurements['inseam'] = estimated_height * 0.47
                measurements['arm_length'] = estimated_height * 0.35

                logger.info(f"Extracted measurements from person analysis: {measurements}")

            else:
                # If no person or face detected, provide informative error
                error_msg = "Unable to detect a person in the image. Please ensure the photo shows a clear, full-body view of a person with good lighting."
                if not person_analysis:
                    error_msg += " No person was detected in the image."
                if not face_analysis:
                    error_msg += " No face was detected for scale reference."

                raise Exception(error_msg)

            return measurements

        except Exception as e:
            logger.error(f"Measurement extraction failed: {e}")
            raise

    def _validate_measurements(self, measurements: Dict) -> Dict:
        """Validate and adjust measurements to realistic ranges"""
        # Define realistic human measurement ranges (in cm)
        valid_ranges = {
            'chest': (70, 150),
            'waist': (60, 130),
            'hips': (75, 140),
            'shoulder_width': (35, 60),
            'inseam': (65, 95),
            'arm_length': (50, 80)
        }

        validated = {}
        for measurement, value in measurements.items():
            if measurement in valid_ranges:
                min_val, max_val = valid_ranges[measurement]
                # Clamp to valid range
                validated[measurement] = max(min_val, min(max_val, round(value, 1)))
            else:
                validated[measurement] = round(value, 1)

        logger.info(f"Validated measurements: {validated}")
        return validated

    def _calculate_confidence(self, person_analysis: Dict, face_analysis: Dict) -> float:
        """Calculate overall confidence score"""
        confidence_factors = []

        # Person detection confidence
        if person_analysis:
            confidence_factors.append(person_analysis['confidence'] / 100.0)

        # Face detection confidence
        if face_analysis:
            confidence_factors.append(face_analysis['confidence'] / 100.0)

            # Image quality factors
            quality = face_analysis.get('quality', {})
            if quality:
                brightness = quality.get('Brightness', 50) / 100.0
                sharpness = quality.get('Sharpness', 50) / 100.0
                confidence_factors.extend([brightness, sharpness])

        if not confidence_factors:
            return 50.0  # Low confidence fallback

        # Calculate weighted average
        overall_confidence = sum(confidence_factors) / len(confidence_factors) * 100

        # Boost confidence if both person and face are detected
        if person_analysis and face_analysis:
            overall_confidence = min(95.0, overall_confidence * 1.15)

        return round(overall_confidence, 1)

    def _assess_image_quality(self, person_analysis: Dict) -> Dict:
        """Assess image quality for measurement accuracy"""
        quality_assessment = {
            'person_detected': person_analysis is not None,
            'has_bounding_box': person_analysis and person_analysis.get('bounding_box') is not None,
            'detection_confidence': person_analysis['confidence'] if person_analysis else 0,
            'quality_score': 'good' if person_analysis and person_analysis['confidence'] > 80 else 'fair'
        }

        return quality_assessment