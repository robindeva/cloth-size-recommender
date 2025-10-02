import json
import boto3
import uuid
import base64
import os
from datetime import datetime

s3_client = boto3.client('s3')
lambda_client = boto3.client('lambda')

BUCKET_NAME = os.environ.get('BUCKET_NAME', 'clothing-size-recommender-images-120569604641')
PROCESSOR_LAMBDA = 'measurement-processor'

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
    Handles image upload from mobile app and OPTIONS preflight requests
    """
    # Handle OPTIONS preflight request
    if event.get('httpMethod') == 'OPTIONS':
        return {
            'statusCode': 200,
            'headers': get_cors_headers(),
            'body': json.dumps({'message': 'CORS preflight successful'})
        }

    try:
        # Parse request body - simplified for photo-only upload
        body = json.loads(event['body'])
        image_data = body['image']  # Base64 encoded image
        user_id = body.get('user_id', 'anonymous')

        # Auto-detect height and other parameters from photo analysis
        # Set reasonable defaults that will be refined by image analysis
        estimated_height = 170  # Will be estimated from image proportions
        gender = 'unisex'  # Will be detected from image if possible
        user_context = {'auto_detected': True}

        # Decode base64 image
        image_bytes = base64.b64decode(image_data)

        # Generate unique filename
        image_id = str(uuid.uuid4())
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        image_key = f"uploads/{user_id}/{timestamp}_{image_id}.jpg"

        # Upload to S3
        s3_client.put_object(
            Bucket=BUCKET_NAME,
            Key=image_key,
            Body=image_bytes,
            ContentType='image/jpeg',
            Metadata={
                'user_id': user_id,
                'estimated_height_cm': str(estimated_height),
                'auto_detected': 'true',
                'upload_time': timestamp
            }
        )

        # Trigger measurement processor with auto-detection parameters
        processor_payload = {
            'bucket': BUCKET_NAME,
            'key': image_key,
            'user_height': estimated_height,  # Will be refined by image analysis
            'user_id': user_id,
            'gender': gender,
            'user_context': user_context,
            'auto_detect': True  # Flag to enable auto-detection
        }

        # Invoke measurement processor synchronously to get results
        response = lambda_client.invoke(
            FunctionName=PROCESSOR_LAMBDA,
            InvocationType='RequestResponse',  # Synchronous
            Payload=json.dumps(processor_payload)
        )

        # Parse the measurement processor response
        result = json.loads(response['Payload'].read())

        if result.get('statusCode') == 200:
            # Extract the actual result body
            result_body = json.loads(result['body'])

            # Parse the nested recommendation response
            recommendation_data = result_body.get('recommendation')
            if recommendation_data and recommendation_data.get('body'):
                recommendation_details = json.loads(recommendation_data['body'])
            else:
                recommendation_details = {}

            return {
                'statusCode': 200,
                'headers': get_cors_headers(),
                'body': json.dumps({
                    'message': 'Image processed successfully',
                    'image_id': image_id,
                    'measurements': result_body.get('measurements'),
                    'confidence': result_body.get('confidence'),
                    'recommendation': recommendation_details,  # Flattened recommendation
                    'quality_info': result_body.get('quality_info')
                })
            }
        else:
            # If processing failed, return error
            return {
                'statusCode': 500,
                'headers': get_cors_headers(),
                'body': json.dumps({
                    'error': 'Image processing failed',
                    'details': result
                })
            }

    except Exception as e:
        return {
            'statusCode': 500,
            'headers': get_cors_headers(),
            'body': json.dumps({'error': str(e)})
        }