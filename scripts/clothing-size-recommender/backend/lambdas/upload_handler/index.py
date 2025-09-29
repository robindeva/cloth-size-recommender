import json
import boto3
import uuid
import base64
from datetime import datetime

s3_client = boto3.client('s3')
lambda_client = boto3.client('lambda')

BUCKET_NAME = 'clothing-size-images'
PROCESSOR_LAMBDA = 'measurement-processor'

def lambda_handler(event, context):
    try:
        body = json.loads(event['body'])
        image_data = body['image']
        user_height = body.get('height_cm', 170)
        user_id = body.get('user_id', 'anonymous')
        
        image_bytes = base64.b64decode(image_data)
        
        image_id = str(uuid.uuid4())
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        image_key = f"uploads/{user_id}/{timestamp}_{image_id}.jpg"
        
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
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'message': 'Image uploaded successfully',
                'image_id': image_id,
                'status': 'processing'
            })
        }
        
    except Exception as e:
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }
