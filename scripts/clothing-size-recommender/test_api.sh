#!/bin/bash
# Test script for the API

API_URL="https://ja4u6vg1a5.execute-api.us-east-1.amazonaws.com/prod/upload"

echo "Testing API at: $API_URL"

# Sample base64 image (1x1 pixel)
IMAGE_DATA="/9j/4AAQSkZJRgABAQEAYABgAAD/2wBDAP/bAEMACAYGBwYFCAcHBwkJCAoMFA0MCwsMGRITDxQdGh8eHRocHCAkLicgIiwjHBwoNyksMDE0NDQfJzk9ODI8LjM0Mv/AABEIAAEAAQMBIgACEQEDEQH/xAAVAAEBAAAAAAAAAAAAAAAAAAAAB//EABQQAQAAAAAAAAAAAAAAAAAAAAD/2gAIAQEAAD8AJf//"

curl -X POST "$API_URL" \
  -H "Content-Type: application/json" \
  -d '{
    "image": "'$IMAGE_DATA'",
    "height_cm": 175,
    "user_id": "test_user_001"
  }'

echo ""
echo "Test complete!"
