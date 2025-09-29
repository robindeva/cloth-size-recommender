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
        # Parse request body
        body = json.loads(event['body'])
        image_data = body['image']  # Base64 encoded image
        user_height = body.get('height_cm', 170)  # User's height for scale
        user_id = body.get('user_id', 'anonymous')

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
                'height_cm': str(user_height),
                'upload_time': timestamp
            }
        )

        # Trigger measurement processor
        processor_payload = {
            'bucket': BUCKET_NAME,
            'key': image_key,
            'user_height': user_height,
            'user_id': user_id
        }

        lambda_client.invoke(
            FunctionName=PROCESSOR_LAMBDA,
            InvocationType='Event',
            Payload=json.dumps(processor_payload)
        )

        return {
            'statusCode': 200,
            'headers': get_cors_headers(),
            'body': json.dumps({
                'message': 'Image uploaded successfully',
                'image_id': image_id,
                'status': 'processing'
            })
        }

    except Exception as e:
        return {
            'statusCode': 500,
            'headers': get_cors_headers(),
            'body': json.dumps({'error': str(e)})
        }