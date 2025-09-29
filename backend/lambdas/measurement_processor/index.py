import json
import boto3
import cv2
import numpy as np
from keypoint_detector import KeypointDetector
from body_measurement import BodyMeasurementCalculator

s3_client = boto3.client('s3')
dynamodb = boto3.resource('dynamodb')
lambda_client = boto3.client('lambda')

SIZE_RECOMMENDER_LAMBDA = 'size-recommender'

def get_cors_headers():
    """
    Returns standard CORS headers for all responses
    """
    return {
        'Content-Type': 'application/json',
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Methods': 'GET, POST, PUT, DELETE, OPTIONS',
        'Access-Control-Allow-Headers': 'Content-Type, Authorization, X-Requested-With, Accept',
        'Access-Control-Max-Age': '86400'
    }

def lambda_handler(event, context):
    """
    Process image to extract measurements and handle OPTIONS preflight requests
    """
    # Handle OPTIONS preflight request
    if event.get('httpMethod') == 'OPTIONS':
        return {
            'statusCode': 200,
            'headers': get_cors_headers(),
            'body': json.dumps({'message': 'CORS preflight successful'})
        }

    try:
        bucket = event['bucket']
        key = event['key']
        user_height = event['user_height']
        user_id = event['user_id']
        
        # Download image from S3
        response = s3_client.get_object(Bucket=bucket, Key=key)
        image_bytes = response['Body'].read()
        
        # Convert to OpenCV format
        nparr = np.frombuffer(image_bytes, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        # Detect keypoints
        detector = KeypointDetector()
        keypoints = detector.detect_keypoints(image)
        
        if not keypoints:
            return {
                'statusCode': 400,
                'headers': get_cors_headers(),
                'body': json.dumps({'error': 'No body detected in image'})
            }
        
        # Calculate pixel to cm ratio
        pixel_to_cm = detector.calculate_pixel_to_cm_ratio(keypoints, user_height)
        
        # Calculate measurements
        calculator = BodyMeasurementCalculator(keypoints, pixel_to_cm)
        measurements = calculator.estimate_measurements()
        confidence = calculator.calculate_confidence()
        
        # Store measurements
        table = dynamodb.Table('user-measurements')
        table.put_item(
            Item={
                'user_id': user_id,
                'timestamp': context.aws_request_id,
                'measurements': measurements,
                'confidence': confidence,
                'image_key': key
            }
        )
        
        # Trigger size recommendation
        recommender_payload = {
            'measurements': measurements,
            'confidence': confidence,
            'user_id': user_id
        }
        
        response = lambda_client.invoke(
            FunctionName=SIZE_RECOMMENDER_LAMBDA,
            InvocationType='RequestResponse',
            Payload=json.dumps(recommender_payload)
        )
        
        result = json.loads(response['Payload'].read())
        
        return {
            'statusCode': 200,
            'headers': get_cors_headers(),
            'body': json.dumps({
                'measurements': measurements,
                'confidence': confidence,
                'recommendation': result
            })
        }

    except Exception as e:
        return {
            'statusCode': 500,
            'headers': get_cors_headers(),
            'body': json.dumps({'error': str(e)})
        }