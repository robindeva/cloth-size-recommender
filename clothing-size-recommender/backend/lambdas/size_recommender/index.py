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
