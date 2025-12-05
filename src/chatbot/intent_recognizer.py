"""
Intent Recognition Module
Local intent classification without external APIs
"""

import re
import logging
from typing import Dict, List, Tuple

logger = logging.getLogger(__name__)


class IntentRecognizer:
    """
    Local intent recognition for VTON chatbot
    Uses pattern matching and keyword analysis
    """

    def __init__(self):
        self.intents = {
            'try_on': {
                'patterns': [
                    r'try.*on',
                    r'wear',
                    r'show.*me.*wearing',
                    r'how.*look.*in',
                    r'virtual.*try',
                    r'test.*garment'
                ],
                'keywords': ['try', 'wear', 'tryon', 'fit', 'wearing']
            },
            'classify_garment': {
                'patterns': [
                    r'what.*garment',
                    r'identify.*clothing',
                    r'type.*of.*garment',
                    r'what.*is.*this',
                    r'classify',
                    r'recognize.*garment'
                ],
                'keywords': ['identify', 'classify', 'recognize', 'type', 'what']
            },
            'garment_info': {
                'patterns': [
                    r'tell.*about.*garment',
                    r'information.*garment',
                    r'details.*clothing',
                    r'describe.*garment',
                    r'features.*of'
                ],
                'keywords': ['information', 'details', 'describe', 'tell', 'about']
            },
            'pose_extraction': {
                'patterns': [
                    r'extract.*pose',
                    r'detect.*pose',
                    r'find.*keypoints',
                    r'body.*position',
                    r'analyze.*pose'
                ],
                'keywords': ['pose', 'keypoints', 'skeleton', 'position']
            },
            'batch_tryon': {
                'patterns': [
                    r'try.*multiple',
                    r'batch.*try',
                    r'several.*garments',
                    r'compare.*garments',
                    r'all.*garments'
                ],
                'keywords': ['multiple', 'batch', 'several', 'all', 'compare']
            },
            'help': {
                'patterns': [
                    r'help',
                    r'how.*use',
                    r'what.*can.*do',
                    r'features',
                    r'capabilities'
                ],
                'keywords': ['help', 'how', 'what', 'features', 'capabilities']
            },
            'greeting': {
                'patterns': [
                    r'^hi$',
                    r'^hello',
                    r'^hey',
                    r'good\s+(morning|afternoon|evening)',
                    r'greetings'
                ],
                'keywords': ['hi', 'hello', 'hey', 'greetings']
            },
            'status': {
                'patterns': [
                    r'status',
                    r'ready',
                    r'working',
                    r'available',
                    r'system.*check'
                ],
                'keywords': ['status', 'ready', 'working', 'available', 'check']
            },
            'supported_garments': {
                'patterns': [
                    r'supported.*garments',
                    r'what.*garments',
                    r'types.*of.*clothing',
                    r'which.*garments',
                    r'list.*garments'
                ],
                'keywords': ['supported', 'list', 'types', 'which', 'garments']
            }
        }

    def recognize(self, user_input: str) -> Tuple[str, float]:
        """
        Recognize intent from user input
        Args:
            user_input: User's message
        Returns:
            (intent, confidence_score)
        """
        user_input_lower = user_input.lower().strip()

        # Check for empty input
        if not user_input_lower:
            return 'unknown', 0.0

        intent_scores = {}

        for intent_name, intent_data in self.intents.items():
            score = 0.0

            # Pattern matching
            for pattern in intent_data['patterns']:
                if re.search(pattern, user_input_lower):
                    score += 0.6

            # Keyword matching
            for keyword in intent_data['keywords']:
                if keyword in user_input_lower:
                    score += 0.4

            intent_scores[intent_name] = min(score, 1.0)

        # Get best match
        if intent_scores:
            best_intent = max(intent_scores.items(), key=lambda x: x[1])
            if best_intent[1] > 0.3:  # Confidence threshold
                logger.info(f"Recognized intent: {best_intent[0]} (confidence: {best_intent[1]:.2f})")
                return best_intent[0], best_intent[1]

        logger.info("No clear intent recognized")
        return 'unknown', 0.0

    def extract_entities(self, user_input: str) -> Dict[str, any]:
        """
        Extract entities from user input
        Args:
            user_input: User's message
        Returns:
            Dictionary of extracted entities
        """
        entities = {}

        # Extract quality preference
        quality_patterns = {
            'fast': r'\b(fast|quick|rapid)\b',
            'balanced': r'\b(balanced|normal|medium)\b',
            'high': r'\b(high|best|maximum|detailed)\b'
        }

        for quality, pattern in quality_patterns.items():
            if re.search(pattern, user_input.lower()):
                entities['quality'] = quality
                break

        # Extract garment types
        garment_types = [
            'saree', 'lehenga', 'kurta', 'salwar', 'kimono', 'yukata',
            'hanbok', 'cheongsam', 'qipao', 'ao dai', 'kaftan', 'abaya'
        ]

        for garment in garment_types:
            if garment in user_input.lower():
                entities['garment_type'] = garment
                break

        # Extract numbers (for batch operations)
        numbers = re.findall(r'\b\d+\b', user_input)
        if numbers:
            entities['count'] = int(numbers[0])

        return entities

    def get_intent_info(self, intent: str) -> Dict[str, any]:
        """
        Get information about an intent
        Args:
            intent: Intent name
        Returns:
            Intent information
        """
        if intent in self.intents:
            return {
                'name': intent,
                'patterns': self.intents[intent]['patterns'],
                'keywords': self.intents[intent]['keywords']
            }
        return {}
