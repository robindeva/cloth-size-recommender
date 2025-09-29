#!/bin/bash
# ================================================
# ONE-CLICK DEPLOYMENT SCRIPT
# Automated setup and deployment for AWS
# ================================================

set -e  # Exit on error

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Configuration
PROJECT_NAME="clothing-size-recommender"
AWS_REGION="${AWS_REGION:-us-east-1}"
TIMESTAMP=$(date +%Y%m%d%H%M%S)

echo -e "${BLUE}════════════════════════════════════════════════════${NC}"
echo -e "${BLUE}   Clothing Size Recommender - Automated Deployment${NC}"
echo -e "${BLUE}════════════════════════════════════════════════════${NC}"
echo ""

# ================================================
# STEP 1: Environment Check
# ================================================
echo -e "${YELLOW}[1/7] Checking environment...${NC}"

check_command() {
    if ! command -v $1 &> /dev/null; then
        echo -e "${RED}✗ $1 is not installed${NC}"
        return 1
    else
        echo -e "${GREEN}✓ $1 is installed${NC}"
        return 0
    fi
}

# Check required tools
MISSING_TOOLS=0
check_command python3 || MISSING_TOOLS=1
check_command pip3 || check_command pip || MISSING_TOOLS=1
check_command aws || MISSING_TOOLS=1
check_command git || MISSING_TOOLS=1

if [ $MISSING_TOOLS -eq 1 ]; then
    echo -e "${RED}Some tools are missing. Installing...${NC}"
    
    # Try to install missing tools
    if [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS
        if ! command -v brew &> /dev/null; then
            echo "Installing Homebrew..."
            /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
        fi
        brew install python@3.11 awscli git
    elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
        # Linux
        sudo apt-get update
        sudo apt-get install -y python3 python3-pip python3-venv awscli git
    fi
fi

# ================================================
# STEP 2: AWS Configuration Check
# ================================================
echo -e "${YELLOW}[2/7] Checking AWS configuration...${NC}"

if ! aws sts get-caller-identity &> /dev/null; then
    echo -e "${RED}AWS credentials not configured${NC}"
    echo "Please run: aws configure"
    echo "You'll need:"
    echo "  - AWS Access Key ID"
    echo "  - AWS Secret Access Key"
    echo "  - Default region (e.g., us-east-1)"
    exit 1
else
    AWS_ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
    echo -e "${GREEN}✓ AWS Account: $AWS_ACCOUNT${NC}"
    echo -e "${GREEN}✓ Region: $AWS_REGION${NC}"
fi

# ================================================
# STEP 3: Create Project Structure
# ================================================
echo -e "${YELLOW}[3/7] Creating project structure...${NC}"

# Create all directories
mkdir -p $PROJECT_NAME/{backend,infrastructure,data,tests,scripts}
mkdir -p $PROJECT_NAME/backend/lambdas/{upload_handler,measurement_processor,size_recommender}
mkdir -p $PROJECT_NAME/backend/{models,utils}
mkdir -p $PROJECT_NAME/infrastructure/{cloudformation,scripts}

cd $PROJECT_NAME

# ================================================
# STEP 4: Create Lambda Functions
# ================================================
echo -e "${YELLOW}[4/7] Creating Lambda function code...${NC}"

# Create all Python files from the original artifact
cat > backend/lambdas/upload_handler/index.py << 'EOFILE'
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
EOFILE

# Simplified measurement processor for POC (without MediaPipe for easier deployment)
cat > backend/lambdas/measurement_processor/index.py << 'EOFILE'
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
EOFILE

cat > backend/lambdas/size_recommender/index.py << 'EOFILE'
import json

def lambda_handler(event, context):
    try:
        measurements = event['measurements']
        confidence = event.get('confidence', 0)
        
        # Size charts
        size_chart = {
            'XS': {'chest': (86, 91), 'waist': (71, 76), 'hips': (86, 91)},
            'S': {'chest': (91, 97), 'waist': (76, 81), 'hips': (91, 97)},
            'M': {'chest': (97, 102), 'waist': (81, 86), 'hips': (97, 102)},
            'L': {'chest': (102, 107), 'waist': (86, 91), 'hips': (102, 107)},
            'XL': {'chest': (107, 112), 'waist': (91, 97), 'hips': (107, 112)},
            'XXL': {'chest': (112, 117), 'waist': (97, 102), 'hips': (112, 117)}
        }
        
        # Find best size
        best_size = 'M'  # Default
        best_score = float('inf')
        
        for size, ranges in size_chart.items():
            score = 0
            for measure in ['chest', 'waist', 'hips']:
                if measure in measurements:
                    value = measurements[measure]
                    min_val, max_val = ranges[measure]
                    if not (min_val <= value <= max_val):
                        score += min(abs(value - min_val), abs(value - max_val))
            
            if score < best_score:
                best_score = score
                best_size = size
        
        # Generate response
        response = {
            'recommended_size': best_size,
            'confidence': round(confidence, 1),
            'explanation': f"Based on your measurements, size {best_size} is recommended",
            'measurements': measurements,
            'alternative_sizes': get_alternative_sizes(best_size)
        }
        
        return {
            'statusCode': 200,
            'body': json.dumps(response)
        }
        
    except Exception as e:
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }

def get_alternative_sizes(primary_size):
    size_order = ['XS', 'S', 'M', 'L', 'XL', 'XXL']
    idx = size_order.index(primary_size)
    alternatives = []
    if idx > 0:
        alternatives.append(size_order[idx - 1])
    if idx < len(size_order) - 1:
        alternatives.append(size_order[idx + 1])
    return alternatives
EOFILE

# ================================================
# STEP 5: Create CloudFormation Template
# ================================================
echo -e "${YELLOW}[5/7] Creating CloudFormation template...${NC}"

cat > infrastructure/cloudformation/template.yaml << 'EOFILE'
AWSTemplateFormatVersion: '2010-09-09'
Description: 'Clothing Size Recommender - POC Infrastructure'

Parameters:
  ProjectName:
    Type: String
    Default: clothing-size-recommender
    Description: Project name for resource naming

Resources:
  # S3 Bucket for images
  ImageBucket:
    Type: AWS::S3::Bucket
    Properties:
      BucketName: !Sub '${ProjectName}-images-${AWS::AccountId}'
      CorsConfiguration:
        CorsRules:
          - AllowedHeaders: ['*']
            AllowedMethods: [GET, PUT, POST, DELETE]
            AllowedOrigins: ['*']
            MaxAge: 3000

  # DynamoDB Table for measurements
  MeasurementsTable:
    Type: AWS::DynamoDB::Table
    Properties:
      TableName: user-measurements
      AttributeDefinitions:
        - AttributeName: user_id
          AttributeType: S
        - AttributeName: timestamp
          AttributeType: S
      KeySchema:
        - AttributeName: user_id
          KeyType: HASH
        - AttributeName: timestamp
          KeyType: RANGE
      BillingMode: PAY_PER_REQUEST

  # IAM Role for Lambda
  LambdaExecutionRole:
    Type: AWS::IAM::Role
    Properties:
      AssumeRolePolicyDocument:
        Version: '2012-10-17'
        Statement:
          - Effect: Allow
            Principal:
              Service: lambda.amazonaws.com
            Action: sts:AssumeRole
      ManagedPolicyArns:
        - arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
      Policies:
        - PolicyName: LambdaServicePolicy
          PolicyDocument:
            Version: '2012-10-17'
            Statement:
              - Effect: Allow
                Action:
                  - s3:GetObject
                  - s3:PutObject
                Resource: !Sub '${ImageBucket.Arn}/*'
              - Effect: Allow
                Action:
                  - dynamodb:PutItem
                  - dynamodb:GetItem
                  - dynamodb:Query
                Resource: !GetAtt MeasurementsTable.Arn
              - Effect: Allow
                Action:
                  - lambda:InvokeFunction
                Resource: '*'

  # Lambda Functions
  UploadHandlerFunction:
    Type: AWS::Lambda::Function
    Properties:
      FunctionName: upload-handler
      Runtime: python3.9
      Handler: index.lambda_handler
      Code:
        ZipFile: |
          import json
          def lambda_handler(event, context):
              return {'statusCode': 200, 'body': json.dumps('Upload handler')}
      Role: !GetAtt LambdaExecutionRole.Arn
      Timeout: 30
      Environment:
        Variables:
          BUCKET_NAME: !Ref ImageBucket

  MeasurementProcessorFunction:
    Type: AWS::Lambda::Function
    Properties:
      FunctionName: measurement-processor
      Runtime: python3.9
      Handler: index.lambda_handler
      Code:
        ZipFile: |
          import json
          def lambda_handler(event, context):
              return {'statusCode': 200, 'body': json.dumps('Processor')}
      Role: !GetAtt LambdaExecutionRole.Arn
      Timeout: 60
      MemorySize: 1024

  SizeRecommenderFunction:
    Type: AWS::Lambda::Function
    Properties:
      FunctionName: size-recommender
      Runtime: python3.9
      Handler: index.lambda_handler
      Code:
        ZipFile: |
          import json
          def lambda_handler(event, context):
              return {'statusCode': 200, 'body': json.dumps('Recommender')}
      Role: !GetAtt LambdaExecutionRole.Arn
      Timeout: 30

  # API Gateway
  ApiGateway:
    Type: AWS::ApiGateway::RestApi
    Properties:
      Name: !Sub '${ProjectName}-api'
      Description: API for Clothing Size Recommender
      EndpointConfiguration:
        Types:
          - REGIONAL

  UploadResource:
    Type: AWS::ApiGateway::Resource
    Properties:
      ParentId: !GetAtt ApiGateway.RootResourceId
      PathPart: upload
      RestApiId: !Ref ApiGateway

  UploadMethod:
    Type: AWS::ApiGateway::Method
    Properties:
      RestApiId: !Ref ApiGateway
      ResourceId: !Ref UploadResource
      HttpMethod: POST
      AuthorizationType: NONE
      Integration:
        Type: AWS_PROXY
        IntegrationHttpMethod: POST
        Uri: !Sub 'arn:aws:apigateway:${AWS::Region}:lambda:path/2015-03-31/functions/${UploadHandlerFunction.Arn}/invocations'

  ApiGatewayDeployment:
    Type: AWS::ApiGateway::Deployment
    DependsOn: UploadMethod
    Properties:
      RestApiId: !Ref ApiGateway
      StageName: prod

  # Lambda Permissions for API Gateway
  UploadHandlerApiPermission:
    Type: AWS::Lambda::Permission
    Properties:
      FunctionName: !Ref UploadHandlerFunction
      Action: lambda:InvokeFunction
      Principal: apigateway.amazonaws.com
      SourceArn: !Sub 'arn:aws:execute-api:${AWS::Region}:${AWS::AccountId}:${ApiGateway}/*/*'

Outputs:
  ApiEndpoint:
    Description: API Gateway endpoint URL
    Value: !Sub 'https://${ApiGateway}.execute-api.${AWS::Region}.amazonaws.com/prod'
  BucketName:
    Description: S3 Bucket name
    Value: !Ref ImageBucket
EOFILE

# ================================================
# STEP 6: Package and Deploy Lambda Code
# ================================================
echo -e "${YELLOW}[6/7] Packaging Lambda functions...${NC}"

# Package each Lambda function
for lambda_dir in backend/lambdas/*/; do
    lambda_name=$(basename "$lambda_dir")
    echo "Packaging $lambda_name..."
    
    cd "$lambda_dir"
    zip -r "../../../${lambda_name}.zip" index.py
    cd ../../../
done

# ================================================
# STEP 7: Deploy to AWS
# ================================================
echo -e "${YELLOW}[7/7] Deploying to AWS...${NC}"

STACK_NAME="${PROJECT_NAME}-stack"

# Create/Update CloudFormation stack
echo "Creating CloudFormation stack: $STACK_NAME"
aws cloudformation deploy \
    --template-file infrastructure/cloudformation/template.yaml \
    --stack-name $STACK_NAME \
    --parameter-overrides ProjectName=$PROJECT_NAME \
    --capabilities CAPABILITY_IAM \
    --region $AWS_REGION \
    --no-fail-on-empty-changeset

# Get stack outputs
echo -e "${GREEN}Getting stack outputs...${NC}"
API_ENDPOINT=$(aws cloudformation describe-stacks \
    --stack-name $STACK_NAME \
    --query 'Stacks[0].Outputs[?OutputKey==`ApiEndpoint`].OutputValue' \
    --output text \
    --region $AWS_REGION)

BUCKET_NAME=$(aws cloudformation describe-stacks \
    --stack-name $STACK_NAME \
    --query 'Stacks[0].Outputs[?OutputKey==`BucketName`].OutputValue' \
    --output text \
    --region $AWS_REGION)

# Update Lambda functions with actual code
echo -e "${YELLOW}Updating Lambda functions with actual code...${NC}"

# Update Upload Handler
aws lambda update-function-code \
    --function-name upload-handler \
    --zip-file fileb://upload_handler.zip \
    --region $AWS_REGION

aws lambda update-function-configuration \
    --function-name upload-handler \
    --environment Variables={BUCKET_NAME=$BUCKET_NAME} \
    --region $AWS_REGION

# Update Measurement Processor
aws lambda update-function-code \
    --function-name measurement-processor \
    --zip-file fileb://measurement_processor.zip \
    --region $AWS_REGION

# Update Size Recommender
aws lambda update-function-code \
    --function-name size-recommender \
    --zip-file fileb://size_recommender.zip \
    --region $AWS_REGION

# ================================================
# Create Test Script
# ================================================
echo -e "${YELLOW}Creating test script...${NC}"

cat > test_api.sh << EOTEST
#!/bin/bash
# Test script for the API

API_URL="$API_ENDPOINT/upload"

echo "Testing API at: \$API_URL"

# Sample base64 image (1x1 pixel)
IMAGE_DATA="/9j/4AAQSkZJRgABAQEAYABgAAD/2wBDAP/bAEMACAYGBwYFCAcHBwkJCAoMFA0MCwsMGRITDxQdGh8eHRocHCAkLicgIiwjHBwoNyksMDE0NDQfJzk9ODI8LjM0Mv/AABEIAAEAAQMBIgACEQEDEQH/xAAVAAEBAAAAAAAAAAAAAAAAAAAAB//EABQQAQAAAAAAAAAAAAAAAAAAAAD/2gAIAQEAAD8AJf//"

curl -X POST "\$API_URL" \\
  -H "Content-Type: application/json" \\
  -d '{
    "image": "'\$IMAGE_DATA'",
    "height_cm": 175,
    "user_id": "test_user_001"
  }'

echo ""
echo "Test complete!"
EOTEST

chmod +x test_api.sh

# ================================================
# Final Summary
# ================================================
echo ""
echo -e "${GREEN}════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}         DEPLOYMENT SUCCESSFUL! 🎉${NC}"
echo -e "${GREEN}════════════════════════════════════════════════════${NC}"
echo ""
echo -e "${BLUE}📋 Deployment Summary:${NC}"
echo -e "  • Stack Name: ${YELLOW}$STACK_NAME${NC}"
echo -e "  • Region: ${YELLOW}$AWS_REGION${NC}"
echo -e "  • API Endpoint: ${YELLOW}$API_ENDPOINT${NC}"
echo -e "  • S3 Bucket: ${YELLOW}$BUCKET_NAME${NC}"
echo ""
echo -e "${BLUE}📝 Next Steps:${NC}"
echo -e "  1. Test the API: ${YELLOW}./test_api.sh${NC}"
echo -e "  2. Check Lambda logs: ${YELLOW}aws logs tail /aws/lambda/upload-handler --follow${NC}"
echo -e "  3. View in AWS Console: ${YELLOW}https://console.aws.amazon.com${NC}"
echo ""
echo -e "${BLUE}🔧 Useful Commands:${NC}"
echo -e "  • Delete stack: ${YELLOW}aws cloudformation delete-stack --stack-name $STACK_NAME${NC}"
echo -e "  • Update function: ${YELLOW}aws lambda update-function-code --function-name <name> --zip-file fileb://<file>${NC}"
echo -e "  • View logs: ${YELLOW}aws logs tail /aws/lambda/<function-name> --follow${NC}"
echo ""
echo -e "${GREEN}Your POC is ready to use! 🚀${NC}"

# Create README with API documentation
cat > API_DOCUMENTATION.md << 'EODOC'
# API Documentation

## Base URL
Your API endpoint (check deployment output)

## Endpoints

### Upload Image
**POST** `/upload`

Request Body:
```json
{
  "image": "base64_encoded_image_string",
  "height_cm": 175,
  "user_id": "optional_user_identifier"
}
```

Response:
```json
{
  "message": "Image uploaded successfully",
  "image_id": "unique_image_id",
  "status": "processing"
}
```

## Testing with cURL

```bash
curl -X POST https://your-api-url/prod/upload \
  -H "Content-Type: application/json" \
  -d '{"image": "base64_image", "height_cm": 175}'
```

## Error Codes
- 200: Success
- 400: Bad Request (invalid input)
- 500: Internal Server Error
EODOC

echo -e "${GREEN}Documentation created: API_DOCUMENTATION.md${NC}"