#!/bin/bash

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${GREEN}Deploying Clothing Size Recommender to AWS${NC}"

# Set variables
REGION="us-east-1"
STACK_NAME="clothing-size-recommender"
S3_DEPLOYMENT_BUCKET="sam-deployment-bucket-$(uuidgen | tr '[:upper:]' '[:lower:]' | head -c 8)"

# Create deployment bucket
echo -e "${YELLOW}Creating deployment bucket: ${S3_DEPLOYMENT_BUCKET}${NC}"
aws s3 mb s3://${S3_DEPLOYMENT_BUCKET} --region ${REGION}

# Install Python dependencies in Lambda layers
echo -e "${YELLOW}Building MediaPipe layer...${NC}"
mkdir -p layers/mediapipe/python
pip install mediapipe opencv-python-headless numpy -t layers/mediapipe/python/

# Package and deploy SAM application
echo -e "${YELLOW}Packaging SAM application...${NC}"
sam package \
    --template-file infrastructure/cloudformation/template.yaml \
    --s3-bucket ${S3_DEPLOYMENT_BUCKET} \
    --output-template-file packaged.yaml \
    --region ${REGION}

echo -e "${YELLOW}Deploying SAM application...${NC}"
sam deploy \
    --template-file packaged.yaml \
    --stack-name ${STACK_NAME} \
    --capabilities CAPABILITY_IAM \
    --region ${REGION} \
    --no-fail-on-empty-changeset

# Get outputs
echo -e "${GREEN}Getting stack outputs...${NC}"
aws cloudformation describe-stacks \
    --stack-name ${STACK_NAME} \
    --region ${REGION} \
    --query 'Stacks[0].Outputs' \
    --output table

echo -e "${GREEN}Deployment complete!${NC}"