import json
import os
import logging
from bedrock_enhancer import BedrockSizeEnhancer

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Pure Bedrock AI system - no traditional methods
logger.info("Size recommender using pure AWS Bedrock AI")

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
    Pure AWS Bedrock AI size recommendation - no traditional fallback
    """
    # Handle OPTIONS preflight request
    if event.get('httpMethod') == 'OPTIONS':
        return {
            'statusCode': 200,
            'headers': get_cors_headers(),
            'body': json.dumps({'message': 'CORS preflight successful'})
        }

    try:
        measurements = event['measurements']
        confidence = event.get('confidence', 0)
        gender = event.get('gender', 'unisex')
        user_context = event.get('user_context', {})
        user_id = event.get('user_id')

        logger.info(f"Processing AI size recommendation for user {user_id}")

        # Use pure AWS Bedrock AI for size prediction
        enhancer = BedrockSizeEnhancer()

        # Add gender to user context
        if gender != 'unisex':
            user_context['gender'] = gender

        enhanced_result = enhancer.enhanced_size_prediction(measurements, user_context)

        # Calculate overall confidence combining measurement confidence and AI confidence
        overall_confidence = (confidence * 0.4 + enhanced_result.get('overall_confidence', 80) * 0.6)

        response = {
            'shirt_size': enhanced_result.get('shirt_size', 'M'),
            'pant_size': enhanced_result.get('pant_size', 'M'),
            'confidence': round(overall_confidence, 1),
            'shirt_confidence': round(enhanced_result.get('shirt_confidence', 80), 1),
            'pant_confidence': round(enhanced_result.get('pant_confidence', 80), 1),
            'fit_confidence': round(enhanced_result.get('overall_confidence', 80), 1),
            'explanation': enhanced_result['fit_analysis'].get('overall', 'AI-powered size recommendation based on your measurements.'),
            'fit_analysis': enhanced_result.get('fit_analysis', {}),
            'detailed_analysis': enhanced_result['fit_analysis'],  # Keep for backward compatibility
            'measurements': measurements,
            'alternative_sizes': enhanced_result.get('alternative_sizes', {}).get('shirt_alternatives', []),
            'alternative_reasoning': enhanced_result.get('alternative_sizes', {}),
            'fit_recommendations': enhanced_result.get('fit_recommendations', {}),
            'special_considerations': enhanced_result.get('special_considerations', ''),
            'brand_recommendations': enhanced_result.get('brand_recommendations', {}),
            'method': 'bedrock_ai_only'
        }

        return {
            'statusCode': 200,
            'headers': get_cors_headers(),
            'body': json.dumps(response)
        }

    except Exception as e:
        logger.error(f"Bedrock AI recommendation failed: {str(e)}")
        return {
            'statusCode': 500,
            'headers': get_cors_headers(),
            'body': json.dumps({
                'error': 'AI recommendation failed',
                'message': str(e),
                'note': 'Pure AI system requires valid measurements and AI service availability'
            })
        }

# All traditional functions removed - pure AWS Bedrock AI system