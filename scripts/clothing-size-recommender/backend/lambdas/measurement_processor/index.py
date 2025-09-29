import json
import boto3
import random

s3_client = boto3.client('s3')
dynamodb = boto3.resource('dynamodb')
lambda_client = boto3.client('lambda')

SIZE_RECOMMENDER_LAMBDA = 'size-recommender'

def lambda_handler(event, context):
    try:
        bucket = event['bucket']
        key = event['key']
        user_height = event['user_height']
        user_id = event['user_id']
        
        # For POC: Generate simulated measurements
        # In production, this would use actual computer vision
        measurements = simulate_measurements(user_height)
        confidence = random.uniform(75, 95)
        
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
            'body': json.dumps({
                'measurements': measurements,
                'confidence': confidence,
                'recommendation': result
            })
        }
        
    except Exception as e:
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }

def simulate_measurements(height_cm):
    """Simulate measurements based on height (POC only)"""
    # Basic proportions based on height
    height_factor = height_cm / 170  # Normalize to average height
    
    return {
        'chest': round(95 * height_factor + random.uniform(-5, 5), 1),
        'waist': round(80 * height_factor + random.uniform(-5, 5), 1),
        'hips': round(95 * height_factor + random.uniform(-5, 5), 1),
        'shoulder': round(45 * height_factor + random.uniform(-2, 2), 1),
        'inseam': round(80 * height_factor + random.uniform(-3, 3), 1),
        'arm_length': round(60 * height_factor + random.uniform(-2, 2), 1)
    }
