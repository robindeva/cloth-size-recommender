from typing import Dict, Tuple
import json

class SizeMapper:
    def __init__(self):
        # Default size charts (can be loaded from DynamoDB)
        self.mens_size_chart = {
            'XS': {'chest': (86, 91), 'waist': (71, 76), 'hips': (86, 91)},
            'S': {'chest': (91, 97), 'waist': (76, 81), 'hips': (91, 97)},
            'M': {'chest': (97, 102), 'waist': (81, 86), 'hips': (97, 102)},
            'L': {'chest': (102, 107), 'waist': (86, 91), 'hips': (102, 107)},
            'XL': {'chest': (107, 112), 'waist': (91, 97), 'hips': (107, 112)},
            'XXL': {'chest': (112, 117), 'waist': (97, 102), 'hips': (112, 117)}
        }
        
        self.womens_size_chart = {
            'XS': {'chest': (81, 84), 'waist': (61, 64), 'hips': (86, 89)},
            'S': {'chest': (84, 89), 'waist': (64, 69), 'hips': (89, 94)},
            'M': {'chest': (89, 94), 'waist': (69, 74), 'hips': (94, 99)},
            'L': {'chest': (94, 99), 'waist': (74, 79), 'hips': (99, 104)},
            'XL': {'chest': (99, 104), 'waist': (79, 84), 'hips': (104, 109)},
            'XXL': {'chest': (104, 109), 'waist': (84, 89), 'hips': (109, 114)}
        }
    
    def find_best_size(self, measurements: Dict, gender: str = 'unisex') -> Tuple[str, float, str]:
        """
        Find the best matching size based on measurements
        """
        size_chart = self.mens_size_chart if gender == 'male' else self.womens_size_chart
        
        best_size = None
        best_score = float('inf')
        size_scores = {}
        
        for size, ranges in size_chart.items():
            score = 0
            matches = 0
            
            # Check chest
            if 'chest' in measurements and 'chest' in ranges:
                chest = measurements['chest']
                min_chest, max_chest = ranges['chest']
                if min_chest <= chest <= max_chest:
                    matches += 1
                else:
                    score += min(abs(chest - min_chest), abs(chest - max_chest))
            
            # Check waist
            if 'waist' in measurements and 'waist' in ranges:
                waist = measurements['waist']
                min_waist, max_waist = ranges['waist']
                if min_waist <= waist <= max_waist:
                    matches += 1
                else:
                    score += min(abs(waist - min_waist), abs(waist - max_waist))
            
            # Check hips
            if 'hips' in measurements and 'hips' in ranges:
                hips = measurements['hips']
                min_hips, max_hips = ranges['hips']
                if min_hips <= hips <= max_hips:
                    matches += 1
                else:
                    score += min(abs(hips - min_hips), abs(hips - max_hips))
            
            size_scores[size] = (score, matches)
            
            if score < best_score:
                best_score = score
                best_size = size
        
        # Calculate fit confidence
        _, matches = size_scores[best_size]
        fit_confidence = (matches / 3) * 100  # Percentage of measurements that fit
        
        # Generate explanation
        explanation = self.generate_explanation(measurements, best_size, size_chart[best_size])
        
        return best_size, fit_confidence, explanation
    
    def generate_explanation(self, measurements: Dict, size: str, size_ranges: Dict) -> str:
        """
        Generate explanation for size recommendation
        """
        explanations = []
        
        for measure_type in ['chest', 'waist', 'hips']:
            if measure_type in measurements and measure_type in size_ranges:
                value = measurements[measure_type]
                min_val, max_val = size_ranges[measure_type]
                
                if min_val <= value <= max_val:
                    explanations.append(f"Your {measure_type} ({value}cm) fits well in size {size}")
                elif value < min_val:
                    explanations.append(f"Your {measure_type} ({value}cm) is slightly smaller than size {size}")
                else:
                    explanations.append(f"Your {measure_type} ({value}cm) is slightly larger than size {size}")
        
        return ". ".join(explanations[:2])  # Return top 2 explanations