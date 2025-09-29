import json
from size_mapper import SizeMapper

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
    Recommend size based on measurements and handle OPTIONS preflight requests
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
        
        # Initialize size mapper
        mapper = SizeMapper()
        
        # Get size recommendation
        recommended_size, fit_confidence, explanation = mapper.find_best_size(
            measurements, gender
        )
        
        # Calculate overall confidence
        overall_confidence = (confidence * 0.6 + fit_confidence * 0.4)
        
        response = {
            'recommended_size': recommended_size,
            'confidence': round(overall_confidence, 1),
            'fit_confidence': round(fit_confidence, 1),
            'explanation': explanation,
            'measurements': measurements,
            'alternative_sizes': get_alternative_sizes(recommended_size)
        }
        
        return {
            'statusCode': 200,
            'headers': get_cors_headers(),
            'body': json.dumps(response)
        }

    except Exception as e:
        return {
            'statusCode': 500,
            'headers': get_cors_headers(),
            'body': json.dumps({'error': str(e)})
        }

def get_alternative_sizes(primary_size: str) -> list:
    """
    Suggest alternative sizes
    """
    size_order = ['XS', 'S', 'M', 'L', 'XL', 'XXL']
    idx = size_order.index(primary_size)
    
    alternatives = []
    if idx > 0:
        alternatives.append(size_order[idx - 1])
    if idx < len(size_order) - 1:
        alternatives.append(size_order[idx + 1])
    
    return alternatives