"""
Enhanced brand-specific size charts for more accurate recommendations
"""

class BrandSizeCharts:
    """Multi-brand size chart system for realistic recommendations"""

    def __init__(self):
        self.size_charts = {
            'universal': {
                'XS': {'chest': (86, 91), 'waist': (71, 76), 'hips': (86, 91)},
                'S': {'chest': (91, 97), 'waist': (76, 81), 'hips': (91, 97)},
                'M': {'chest': (97, 102), 'waist': (81, 86), 'hips': (97, 102)},
                'L': {'chest': (102, 107), 'waist': (86, 91), 'hips': (102, 107)},
                'XL': {'chest': (107, 112), 'waist': (91, 97), 'hips': (107, 112)},
                'XXL': {'chest': (112, 117), 'waist': (97, 102), 'hips': (112, 117)}
            },
            'zara': {
                # Zara typically runs smaller
                'XS': {'chest': (82, 87), 'waist': (68, 73), 'hips': (84, 89)},
                'S': {'chest': (87, 93), 'waist': (73, 78), 'hips': (89, 95)},
                'M': {'chest': (93, 98), 'waist': (78, 83), 'hips': (95, 100)},
                'L': {'chest': (98, 103), 'waist': (83, 88), 'hips': (100, 105)},
                'XL': {'chest': (103, 108), 'waist': (88, 93), 'hips': (105, 110)},
                'XXL': {'chest': (108, 113), 'waist': (93, 98), 'hips': (110, 115)}
            },
            'h&m': {
                # H&M standard European sizing
                'XS': {'chest': (84, 88), 'waist': (68, 72), 'hips': (88, 92)},
                'S': {'chest': (88, 94), 'waist': (72, 78), 'hips': (92, 98)},
                'M': {'chest': (94, 100), 'waist': (78, 84), 'hips': (98, 104)},
                'L': {'chest': (100, 106), 'waist': (84, 90), 'hips': (104, 110)},
                'XL': {'chest': (106, 112), 'waist': (90, 96), 'hips': (110, 116)},
                'XXL': {'chest': (112, 118), 'waist': (96, 102), 'hips': (116, 122)}
            },
            'nike': {
                # Athletic fit - more room for movement
                'XS': {'chest': (86, 91), 'waist': (73, 78), 'hips': (88, 93)},
                'S': {'chest': (91, 97), 'waist': (78, 83), 'hips': (93, 99)},
                'M': {'chest': (97, 103), 'waist': (83, 88), 'hips': (99, 105)},
                'L': {'chest': (103, 109), 'waist': (88, 93), 'hips': (105, 111)},
                'XL': {'chest': (109, 115), 'waist': (93, 98), 'hips': (111, 117)},
                'XXL': {'chest': (115, 121), 'waist': (98, 103), 'hips': (117, 123)}
            },
            'uniqlo': {
                # Japanese sizing - typically smaller
                'XS': {'chest': (80, 86), 'waist': (66, 72), 'hips': (84, 90)},
                'S': {'chest': (86, 92), 'waist': (72, 78), 'hips': (90, 96)},
                'M': {'chest': (92, 98), 'waist': (78, 84), 'hips': (96, 102)},
                'L': {'chest': (98, 104), 'waist': (84, 90), 'hips': (102, 108)},
                'XL': {'chest': (104, 110), 'waist': (90, 96), 'hips': (108, 114)},
                'XXL': {'chest': (110, 116), 'waist': (96, 102), 'hips': (114, 120)}
            }
        }

        # Brand characteristics for AI recommendations
        self.brand_characteristics = {
            'universal': {'fit': 'standard', 'notes': 'Standard international sizing'},
            'zara': {'fit': 'fitted', 'notes': 'Runs small, size up for comfort'},
            'h&m': {'fit': 'standard', 'notes': 'European standard sizing'},
            'nike': {'fit': 'athletic', 'notes': 'Athletic fit with stretch'},
            'uniqlo': {'fit': 'minimal', 'notes': 'Minimalist Japanese sizing, runs small'}
        }

    def get_brand_chart(self, brand: str = 'universal') -> dict:
        """Get size chart for specific brand"""
        return self.size_charts.get(brand.lower(), self.size_charts['universal'])

    def get_brand_characteristics(self, brand: str = 'universal') -> dict:
        """Get brand-specific fitting characteristics"""
        return self.brand_characteristics.get(brand.lower(), self.brand_characteristics['universal'])

    def build_multi_brand_prompt_section(self) -> str:
        """Build prompt section for multiple brand recommendations"""
        prompt_section = "\nBRAND-SPECIFIC SIZE CHARTS:\n"

        for brand, chart in self.size_charts.items():
            characteristics = self.brand_characteristics[brand]
            prompt_section += f"\n{brand.upper()} ({characteristics['fit']} fit - {characteristics['notes']}):\n"

            for size, measurements in chart.items():
                chest_range = f"{measurements['chest'][0]}-{measurements['chest'][1]}cm"
                waist_range = f"{measurements['waist'][0]}-{measurements['waist'][1]}cm"
                hips_range = f"{measurements['hips'][0]}-{measurements['hips'][1]}cm"
                prompt_section += f"- {size}: Chest {chest_range}, Waist {waist_range}, Hips {hips_range}\n"

        return prompt_section