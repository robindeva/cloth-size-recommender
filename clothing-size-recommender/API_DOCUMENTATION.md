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
