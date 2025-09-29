# Clothing Size Recommender

A serverless AI-powered clothing size recommendation system that analyzes body measurements from photos and provides personalized size recommendations.

## 🏗️ Architecture Overview

This application uses a serverless architecture on AWS with the following components:

```
Frontend (HTML/JS) → API Gateway → Lambda Functions → S3 + DynamoDB
```

### Core Components

- **Frontend**: Single-page web application with drag-and-drop photo upload
- **API Gateway**: RESTful API with CORS support for web clients
- **Lambda Functions**: Serverless compute for image processing and size recommendation
- **S3**: Object storage for uploaded images
- **DynamoDB**: NoSQL database for storing measurements and user data

## 📊 Data Flow

### 1. Image Upload Flow
```
User uploads photo → Frontend (base64 encode) → API Gateway → Upload Handler Lambda
→ S3 Storage → Trigger Measurement Processor → DynamoDB (store measurements)
→ Size Recommender → Return recommendations
```

### 2. Detailed Process Flow

1. **Photo Upload** (`upload_handler/index.py`)
   - Receives base64-encoded image from frontend
   - Validates and decodes image data
   - Generates unique filename with timestamp
   - Uploads to S3 bucket with metadata
   - Triggers measurement processor asynchronously

2. **Measurement Processing** (`measurement_processor/index.py`)
   - Downloads image from S3
   - Processes image to extract body measurements (POC uses simulated data)
   - Calculates pixel-to-cm ratio using user's height
   - Stores measurements in DynamoDB
   - Triggers size recommender

3. **Size Recommendation** (`size_recommender/index.py`)
   - Analyzes body measurements against size charts
   - Calculates best-fit size using scoring algorithm
   - Provides confidence scores and alternative sizes
   - Returns structured recommendation data

## 🛠️ Technical Implementation

### Backend Lambda Functions

#### Upload Handler (`backend/lambdas/upload_handler/index.py`)

**Purpose**: Handles image upload and initiates processing pipeline

**Key Features**:
- ✅ CORS support for web browsers
- ✅ Base64 image decoding and validation
- ✅ S3 upload with metadata
- ✅ Asynchronous Lambda invocation
- ✅ Environment variable configuration

**Environment Variables**:
- `BUCKET_NAME`: S3 bucket for image storage

**API Endpoints**:
- `POST /upload`: Upload image for size analysis
- `OPTIONS /upload`: CORS preflight support

#### Measurement Processor (`backend/lambdas/measurement_processor/index.py`)

**Purpose**: Extracts body measurements from uploaded images

**Key Features**:
- ✅ CORS headers in all responses
- ✅ S3 image retrieval
- ✅ Measurement calculation (simulated for POC)
- ✅ DynamoDB storage
- ✅ Confidence scoring

**Current Implementation**:
- Uses simulated measurements based on height for POC
- Production version would integrate computer vision (MediaPipe/OpenCV)

#### Size Recommender (`backend/lambdas/size_recommender/index.py`)

**Purpose**: Provides size recommendations based on measurements

**Key Features**:
- ✅ CORS support
- ✅ Size chart matching algorithm
- ✅ Confidence calculation
- ✅ Alternative size suggestions

**Size Chart**: Supports standard sizes (XS, S, M, L, XL, XXL)

### Frontend (`frontend/index.html`)

**Purpose**: User interface for photo upload and results display

**Key Features**:
- ✅ Responsive design with modern UI
- ✅ Drag-and-drop photo upload
- ✅ Base64 image encoding
- ✅ CORS-compatible API requests
- ✅ Real-time progress indicators
- ✅ Results visualization

**API Integration**:
- Communicates with `https://ja4u6vg1a5.execute-api.us-east-1.amazonaws.com/prod/upload`
- Includes proper CORS headers
- Handles preflight OPTIONS requests

### Infrastructure (`infrastructure/cloudformation/template.yaml`)

**Purpose**: AWS infrastructure as code

**Resources Created**:
- S3 bucket with CORS configuration
- DynamoDB tables for measurements
- Lambda functions with IAM roles
- API Gateway with CORS support
- Lambda permissions and triggers

## 🔧 CORS Configuration

### Lambda Functions
All Lambda functions include comprehensive CORS headers:

```javascript
{
  'Content-Type': 'application/json',
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Methods': 'GET, POST, PUT, DELETE, OPTIONS',
  'Access-Control-Allow-Headers': 'Content-Type, Authorization, X-Requested-With, Accept',
  'Access-Control-Max-Age': '86400'
}
```

### API Gateway
- OPTIONS method configured for preflight requests
- Gateway responses include CORS headers for 4xx/5xx errors
- Regional endpoint configuration

## 📝 API Documentation

### Upload Endpoint

**URL**: `POST https://ja4u6vg1a5.execute-api.us-east-1.amazonaws.com/prod/upload`

**Request Body**:
```json
{
  "image": "base64_encoded_image_string",
  "height_cm": 175,
  "user_id": "optional_user_identifier"
}
```

**Response (Success - 200)**:
```json
{
  "message": "Image uploaded successfully",
  "image_id": "unique_image_id",
  "status": "processing"
}
```

**Response (Error - 500)**:
```json
{
  "error": "Error description"
}
```

**CORS Headers**: All responses include proper CORS headers for browser compatibility.

### OPTIONS Endpoint

**URL**: `OPTIONS https://ja4u6vg1a5.execute-api.us-east-1.amazonaws.com/prod/upload`

**Response (200)**:
```json
{
  "message": "CORS preflight successful"
}
```

## 🗃️ Data Models

### User Measurements (DynamoDB)
```json
{
  "user_id": "string",
  "timestamp": "string",
  "measurements": {
    "chest": 102.5,
    "waist": 85.3,
    "hips": 98.7,
    "shoulder": 45.2,
    "inseam": 81.4,
    "arm_length": 62.1
  },
  "confidence": 87.5,
  "image_key": "s3_object_key"
}
```

### Size Recommendation Response
```json
{
  "recommended_size": "L",
  "confidence": 87.5,
  "fit_confidence": 85.2,
  "explanation": "Based on your measurements, size L provides the best fit.",
  "measurements": { /* measurement object */ },
  "alternative_sizes": ["M", "XL"]
}
```

## 🚀 Deployment

### Prerequisites
- AWS CLI configured with appropriate permissions
- Python 3.9+ for local development
- Bash shell for deployment scripts

### Quick Deployment
```bash
# Run automated deployment
./scripts/deploy_all.sh

# Or manual deployment
./scripts/deploy.sh
```

### Manual Lambda Updates
```bash
# Update specific function
cd backend/lambdas/upload_handler
zip -r ../../../upload_handler.zip index.py
aws lambda update-function-code --function-name upload-handler --zip-file fileb://upload_handler.zip
```

## 🧪 Testing

### API Testing
```bash
# Test upload endpoint
curl -X POST https://ja4u6vg1a5.execute-api.us-east-1.amazonaws.com/prod/upload \
  -H "Content-Type: application/json" \
  -d '{"image": "base64_image_data", "height_cm": 175, "user_id": "test_user"}'

# Test CORS preflight
curl -X OPTIONS https://ja4u6vg1a5.execute-api.us-east-1.amazonaws.com/prod/upload \
  -H "Origin: http://localhost:3000" \
  -H "Access-Control-Request-Method: POST"
```

### Frontend Testing
1. Open `frontend/index.html` in a web browser
2. Upload a test image
3. Verify CORS headers in browser developer tools
4. Check S3 bucket for uploaded files

## 🔍 Monitoring & Debugging

### CloudWatch Logs
- `/aws/lambda/upload-handler`
- `/aws/lambda/measurement-processor`
- `/aws/lambda/size-recommender`

### Common Issues & Solutions

1. **CORS Errors**
   - ✅ Fixed: All functions now include proper CORS headers
   - ✅ Fixed: OPTIONS method configured for preflight requests

2. **S3 Bucket Not Found**
   - ✅ Fixed: Lambda uses environment variable for bucket name
   - ✅ Fixed: Bucket name matches CloudFormation output

3. **Lambda Timeout**
   - Increase timeout in CloudFormation template
   - Optimize image processing logic

## 🏷️ AWS Resources

### Current Deployment
- **Stack Name**: `clothing-size-recommender-stack`
- **Region**: `us-east-1`
- **API Endpoint**: `https://ja4u6vg1a5.execute-api.us-east-1.amazonaws.com/prod`
- **S3 Bucket**: `clothing-size-recommender-images-120569604641`

### Resource Tags
All resources are tagged with:
- `aws:cloudformation:stack-name: clothing-size-recommender-stack`
- `aws:cloudformation:logical-id: <resource-name>`

## 🔮 Future Enhancements

### Planned Features
1. **Real Computer Vision**: Replace simulated measurements with actual image analysis
2. **Multiple Size Charts**: Support for different brands and clothing types
3. **User Accounts**: Persistent user profiles and measurement history
4. **Mobile App**: Native iOS/Android applications
5. **Machine Learning**: Improved size prediction with ML models

### Technical Improvements
1. **Caching**: Redis/ElastiCache for frequently accessed size charts
2. **CDN**: CloudFront for faster image delivery
3. **Authentication**: Cognito for user management
4. **Monitoring**: X-Ray tracing and custom metrics
5. **CI/CD**: Automated testing and deployment pipelines

