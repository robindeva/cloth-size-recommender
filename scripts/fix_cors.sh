# 1. Create a file with the fixed Lambda code
cat > fix_lambda.py << 'EOF'
import json
import base64

def lambda_handler(event, context):
    # CORS headers - MUST be on every response
    headers = {
        'Content-Type': 'application/json',
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Headers': '*',
        'Access-Control-Allow-Methods': 'GET,POST,OPTIONS'
    }
    
    # Handle OPTIONS request (CORS preflight)
    if event.get('httpMethod') == 'OPTIONS':
        return {
            'statusCode': 200,
            'headers': headers,
            'body': json.dumps({'message': 'OK'})
        }
    
    try:
        body = json.loads(event.get('body', '{}'))
        height = body.get('height_cm', 170)
        
        # Mock response for POC
        response_data = {
            'status': 'success',
            'measurements': {
                'chest': 95 + (height - 170) * 0.5,
                'waist': 80 + (height - 170) * 0.4,
                'hips': 95 + (height - 170) * 0.45,
                'shoulder': 45 + (height - 170) * 0.2,
                'inseam': 80 + (height - 170) * 0.6,
                'arm_length': 60 + (height - 170) * 0.3
            },
            'recommendation': {
                'recommended_size': 'L' if height > 175 else 'M',
                'confidence': 87.5,
                'explanation': 'Size recommendation based on your measurements',
                'alternative_sizes': ['M', 'XL'] if height > 175 else ['S', 'L']
            }
        }
        
        return {
            'statusCode': 200,
            'headers': headers,
            'body': json.dumps(response_data)
        }
    except Exception as e:
        return {
            'statusCode': 500,
            'headers': headers,
            'body': json.dumps({'error': str(e)})
        }
EOF

# 2. Zip and update the Lambda
zip fix.zip fix_lambda.py
aws lambda update-function-code --function-name arn:aws:lambda:us-east-1:120569604641:function:upload-handler --zip-file fileb://fix.zip

# 3. Wait 5 seconds for deployment
sleep 5
