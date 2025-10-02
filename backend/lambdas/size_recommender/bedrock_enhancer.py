import json
import boto3
from typing import Dict, Any, Tuple
import logging
from brand_size_charts import BrandSizeCharts

logger = logging.getLogger(__name__)

class BedrockSizeEnhancer:
    """
    Enhanced size prediction using AWS Bedrock foundation models
    """

    def __init__(self):
        self.bedrock_client = boto3.client('bedrock-runtime', region_name='us-east-1')
        self.model_id = "amazon.nova-lite-v1:0"
        self.brand_charts = BrandSizeCharts()

    def enhanced_size_prediction(self, measurements: Dict, user_context: Dict = None) -> Dict[str, Any]:
        """
        Use Bedrock to enhance size prediction with intelligent analysis

        Args:
            measurements: Body measurements dict
            user_context: Additional context (preferences, history, etc.)

        Returns:
            Enhanced prediction with confidence, explanation, and alternatives
        """
        try:
            # Prepare prompt for Bedrock
            prompt = self._build_prediction_prompt(measurements, user_context)

            # Call Bedrock
            response = self._call_bedrock(prompt)

            # Parse and validate response
            prediction = self._parse_bedrock_response(response)

            return prediction

        except Exception as e:
            logger.error(f"Bedrock enhancement failed: {e}")
            # No fallback - pure AI system
            raise Exception(f"AI size prediction failed: {str(e)}")

    def _build_prediction_prompt(self, measurements: Dict, user_context: Dict = None) -> str:
        """
        Build intelligent prompt for size prediction
        """
        prompt = f"""
You are an expert clothing size advisor with deep knowledge of body measurements, fit preferences, and real-world sizing variations.

CRITICAL SIZING PRINCIPLES:
1. Prioritize the LARGEST measurement for each garment type
2. Consider fit tolerance and stretch fabric allowances
3. Account for seasonal layering and comfort preferences
4. Apply gender-specific fitting standards

Body Measurements:
- Chest/Bust: {measurements.get('chest', 'N/A')} cm
- Waist: {measurements.get('waist', 'N/A')} cm
- Hips: {measurements.get('hips', 'N/A')} cm
- Shoulder Width: {measurements.get('shoulder_width', 'N/A')} cm
- Inseam: {measurements.get('inseam', 'N/A')} cm
- Arm Length: {measurements.get('arm_length', 'N/A')} cm

{self.brand_charts.build_multi_brand_prompt_section()}

SIZING RULES:
1. SHIRTS: Use the larger of (chest measurement + 5-10cm ease) or (shoulder-based calculation)
2. PANTS: Use the larger of (waist + 2-5cm ease) or (hip measurement consideration)
3. If measurements span multiple sizes, size up for comfort unless "fitted" preference specified
4. Consider body proportions - athletic builds may need different shirt vs pant sizes

{self._build_context_section(user_context)}

Please analyze these measurements and provide BRAND-SPECIFIC recommendations:

1. **Universal Size**: Best overall size recommendation
2. **Brand-Specific Sizes**: Recommendations for Zara, H&M, Nike, Uniqlo
3. **Confidence Scores**: For both shirt and pant recommendations
4. **Detailed Analysis**: Explanation considering brand characteristics
5. **Alternative Options**: Alternative sizes with brand-specific notes

Respond in JSON format:
{{
    "shirt_size": "universal_size",
    "pant_size": "universal_size",
    "shirt_confidence": number,
    "pant_confidence": number,
    "overall_confidence": number,
    "brand_recommendations": {{
        "zara": {{"shirt": "size", "pant": "size", "note": "sizing note"}},
        "h&m": {{"shirt": "size", "pant": "size", "note": "sizing note"}},
        "nike": {{"shirt": "size", "pant": "size", "note": "sizing note"}},
        "uniqlo": {{"shirt": "size", "pant": "size", "note": "sizing note"}}
    }},
    "fit_analysis": {{
        "shirt": {{
            "chest": "chest fit analysis",
            "shoulders": "shoulder fit analysis",
            "arms": "arm length analysis",
            "recommendation": "universal shirt size reasoning"
        }},
        "pants": {{
            "waist": "waist fit analysis",
            "hips": "hip fit analysis",
            "inseam": "inseam analysis",
            "recommendation": "universal pant size reasoning"
        }},
        "overall": "summary with brand considerations"
    }},
    "alternative_sizes": {{
        "shirt_alternatives": ["size1", "size2"],
        "pant_alternatives": ["size1", "size2"]
    }},
    "special_considerations": "brand-specific sizing notes and recommendations"
}}
"""
        return prompt

    def _build_context_section(self, user_context: Dict = None) -> str:
        """
        Build context section of prompt based on user information
        """
        if not user_context:
            return ""

        context_parts = []

        if user_context.get('gender'):
            context_parts.append(f"Gender: {user_context['gender']}")

        if user_context.get('fit_preference'):
            context_parts.append(f"Preferred Fit: {user_context['fit_preference']}")

        if user_context.get('previous_sizes'):
            context_parts.append(f"Previously Purchased Sizes: {user_context['previous_sizes']}")

        if user_context.get('body_type'):
            context_parts.append(f"Body Type: {user_context['body_type']}")

        if context_parts:
            return f"\nAdditional Context:\n" + "\n".join(f"- {part}" for part in context_parts) + "\n"

        return ""

    def _call_bedrock(self, prompt: str) -> str:
        """
        Make API call to Bedrock using Amazon Nova Lite format
        """
        try:
            body = {
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "text": prompt
                            }
                        ]
                    }
                ],
                "inferenceConfig": {
                    "max_new_tokens": 1000,
                    "temperature": 0.1  # Low temperature for consistent recommendations
                }
            }

            response = self.bedrock_client.invoke_model(
                modelId=self.model_id,
                body=json.dumps(body)
            )

            response_body = json.loads(response['body'].read())
            return response_body['output']['message']['content'][0]['text']

        except Exception as e:
            logger.error(f"Bedrock API call failed: {e}")
            raise

    def _parse_bedrock_response(self, response_text: str) -> Dict[str, Any]:
        """
        Parse and validate Bedrock response
        """
        try:
            # Extract JSON from response
            if "```json" in response_text:
                json_start = response_text.find("```json") + 7
                json_end = response_text.find("```", json_start)
                json_text = response_text[json_start:json_end]
            elif "{" in response_text:
                json_start = response_text.find("{")
                json_end = response_text.rfind("}") + 1
                json_text = response_text[json_start:json_end]
            else:
                raise ValueError("No JSON found in response")

            parsed = json.loads(json_text)

            # Validate required fields - updated for new format
            required_fields = ['shirt_size', 'pant_size', 'fit_analysis']
            for field in required_fields:
                if field not in parsed:
                    raise ValueError(f"Missing required field: {field}")

            # Ensure we have confidence scores
            if 'overall_confidence' not in parsed and 'shirt_confidence' not in parsed:
                raise ValueError("Missing confidence information")

            return parsed

        except Exception as e:
            logger.error(f"Failed to parse Bedrock response: {e}")
            raise

# Fallback method removed - pure AI system

    def analyze_fit_patterns(self, user_measurements: Dict, fit_feedback: Dict) -> Dict[str, Any]:
        """
        Analyze fit patterns and preferences to improve future recommendations
        """
        prompt = f"""
Analyze this fit feedback to improve future size recommendations:

User Measurements: {json.dumps(user_measurements, indent=2)}
Fit Feedback: {json.dumps(fit_feedback, indent=2)}

Based on this feedback, what adjustments should be made to future size recommendations for similar body types?

Provide insights on:
1. Measurement priority (which measurements are most important for this user)
2. Fit preference patterns
3. Size adjustment recommendations
4. Body type classification

Respond in JSON format with actionable insights.
"""

        try:
            response = self._call_bedrock(prompt)
            return self._parse_bedrock_response(response)
        except Exception as e:
            logger.error(f"Fit pattern analysis failed: {e}")
            return {"status": "analysis_failed", "error": str(e)}