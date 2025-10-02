import json
import boto3
import os
import logging
from decimal import Decimal

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Using Amazon Rekognition for real computer vision analysis
logger.info("Using Amazon Rekognition for body measurement analysis")

# Import Amazon Rekognition analyzer
try:
    from rekognition_analyzer import RekognitionBodyAnalyzer
    logger.info("Amazon Rekognition analyzer loaded successfully")
except ImportError as e:
    logger.error(f"Rekognition analyzer not available: {e}")
    raise Exception("Amazon Rekognition analyzer is required for the system to function")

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
    Process image to extract measurements using MediaPipe and handle OPTIONS preflight requests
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
        gender = event.get('gender', 'unisex')
        user_context = event.get('user_context', {})

        logger.info(f"Processing image for user {user_id}: {key}")
        logger.info(f"User context: gender={gender}, context={user_context}")

        # Download image for processing
        response = s3_client.get_object(Bucket=bucket, Key=key)
        image_bytes = response['Body'].read()

        # Use Amazon Rekognition for computer vision analysis
        logger.info("Processing image with Amazon Rekognition computer vision")

        analyzer = RekognitionBodyAnalyzer()
        rekognition_result = analyzer.analyze_body_measurements(
            image_bytes, user_height, gender
        )

        measurements = rekognition_result['measurements']
        confidence = rekognition_result['confidence']
        quality_info = {
            'method': 'rekognition_analysis',
            'scale_factor': rekognition_result['scale_factor'],
            'analysis_metadata': rekognition_result['analysis_metadata'],
            'user_context': user_context,
            'note': 'Pure Amazon Rekognition computer vision analysis'
        }

        logger.info(f"Rekognition analysis completed: confidence={confidence}%")

        logger.info(f"Final measurements: {measurements}")
        logger.info(f"Confidence score: {confidence}")

        # Convert measurements to Decimal for DynamoDB
        def convert_to_decimal(obj):
            if isinstance(obj, dict):
                return {k: convert_to_decimal(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_to_decimal(v) for v in obj]
            elif isinstance(obj, float):
                return Decimal(str(obj))
            else:
                return obj

        # Store measurements in DynamoDB
        table = dynamodb.Table('user-measurements')
        table.put_item(
            Item={
                'user_id': user_id,
                'timestamp': context.aws_request_id,
                'measurements': convert_to_decimal(measurements),
                'confidence': Decimal(str(confidence)),
                'image_key': key,
                'processing_method': quality_info.get('method', 'unknown'),
                'quality_info': convert_to_decimal(quality_info)
            }
        )

        # Trigger size recommendation
        recommender_payload = {
            'measurements': measurements,
            'confidence': confidence,
            'user_id': user_id,
            'gender': gender,
            'user_context': user_context,
            'quality_info': quality_info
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
                'recommendation': result,
                'quality_info': quality_info
            })
        }

    except Exception as e:
        logger.error(f"Error processing image: {str(e)}")

        # Provide helpful error messages for common issues
        error_message = str(e)
        if "Unable to detect a person" in error_message:
            error_message = {
                'error': 'Person not detected',
                'message': error_message,
                'suggestions': [
                    'Ensure the photo shows a clear, full-body view of a person',
                    'Use good lighting with the person clearly visible',
                    'Avoid photos with multiple people or cluttered backgrounds',
                    'Make sure the person is facing the camera'
                ]
            }
        elif "Rekognition analyzer not available" in error_message:
            error_message = {
                'error': 'Computer vision service unavailable',
                'message': 'The image analysis service is currently unavailable',
                'suggestions': ['Please try again later']
            }
        else:
            error_message = {
                'error': 'Image processing failed',
                'message': str(e),
                'suggestions': ['Please check the image quality and try again']
            }

        return {
            'statusCode': 400,  # Use 400 for client errors, 500 for server errors
            'headers': get_cors_headers(),
            'body': json.dumps(error_message)
        }


# Simulation functions removed - using pure Amazon Rekognition computer vision