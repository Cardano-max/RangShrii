"""
Response Generation Module
Local response generation without external LLM APIs
"""

import random
import logging
from typing import Dict, List

logger = logging.getLogger(__name__)


class ResponseGenerator:
    """
    Local response generator for VTON chatbot
    Uses template-based generation with context awareness
    """

    def __init__(self):
        self.response_templates = {
            'greeting': [
                "Hello! I'm your Eastern-Clothing Virtual Try-On assistant. How can I help you today?",
                "Hi there! Ready to try on some beautiful Eastern garments? What would you like to do?",
                "Welcome! I specialize in virtual try-on for traditional Eastern clothing. What can I do for you?",
                "Greetings! I can help you virtually try on sarees, kimonos, hanboks, and more. What interests you?"
            ],
            'try_on_request': [
                "I'll help you try on that garment virtually. Please provide both a person image and a garment image.",
                "Great! To perform the virtual try-on, I need two images: one of the person and one of the garment.",
                "Perfect! Upload the person's photo and the garment you'd like to try on, and I'll generate the result."
            ],
            'try_on_processing': [
                "Processing your virtual try-on request... This may take a moment.",
                "Generating your virtual try-on result. Please wait while I work my magic!",
                "Creating your personalized try-on result. Processing images now..."
            ],
            'try_on_complete': [
                "Here's your virtual try-on result! The {garment_type} looks great.",
                "Your try-on is complete! Here's how the {garment_type} looks on you.",
                "Done! Check out how you look in this beautiful {garment_type}."
            ],
            'classify_request': [
                "I'll identify the garment type for you. Please provide the garment image.",
                "Sure! Send me the garment image and I'll tell you what type it is.",
                "I can classify that for you. Upload the garment image."
            ],
            'classify_result': [
                "This is a {garment_type} with {confidence:.1%} confidence.",
                "I've identified this as a {garment_type} (confidence: {confidence:.1%}).",
                "The garment appears to be a {garment_type}. Confidence level: {confidence:.1%}."
            ],
            'garment_info': [
                "Here's what I found about this garment:\n{info}",
                "Garment analysis complete:\n{info}",
                "This garment has the following characteristics:\n{info}"
            ],
            'help': [
                """I can help you with Eastern-Clothing Virtual Try-On! Here's what I can do:

🎯 Virtual Try-On: Upload a person image and garment image to see how it looks
🏷️ Garment Classification: Identify types of Eastern clothing
📊 Garment Analysis: Get detailed information about garment features
🧍 Pose Detection: Extract and analyze body poses
📦 Batch Try-On: Try multiple garments on the same person

Just tell me what you'd like to do!""",
                """Welcome to Eastern-Clothing VTON! I support:

• Try-on for traditional Eastern garments
• Garment type identification
• Detailed garment feature analysis
• Pose and body alignment detection
• Batch processing for multiple garments

What would you like to try?"""
            ],
            'supported_garments': [
                """I support these Eastern garment types:

🇮🇳 Indian: Saree, Lehenga, Kurta, Salwar Kameez, Anarkali, Sherwani
🇯🇵 Japanese: Kimono, Yukata
🇰🇷 Korean: Hanbok
🇨🇳 Chinese: Cheongsam, Qipao
🇻🇳 Vietnamese: Ao Dai
🌍 Middle Eastern: Kaftan, Abaya, Thobe

And many more traditional Eastern garments!""",
                """Supported garment types include:

• Indian traditional wear (Saree, Lehenga, Kurta, etc.)
• Japanese traditional clothing (Kimono, Yukata)
• Korean Hanbok
• Chinese Cheongsam and Qipao
• Vietnamese Ao Dai
• Middle Eastern garments (Kaftan, Abaya, Thobe)
• Various other Eastern traditional clothing

What type interests you?"""
            ],
            'status': [
                "All systems operational! VTON engine is ready with fine-tuned Eastern-clothing models.",
                "System status: ✓ Ready. All models loaded and operational.",
                "I'm fully operational with all fine-tuned models for Eastern clothing loaded!"
            ],
            'error': [
                "I encountered an error: {error}. Please try again.",
                "Sorry, something went wrong: {error}",
                "An error occurred: {error}. Please check your input and try again."
            ],
            'unknown': [
                "I'm not sure what you'd like to do. Try asking about virtual try-on, garment classification, or say 'help' for options.",
                "I didn't quite understand that. You can ask me to try on garments, identify clothing types, or type 'help' for more info.",
                "Could you rephrase that? I can help with try-on, garment classification, and more. Say 'help' to see all options."
            ],
            'missing_images': [
                "I need both images to proceed: a person image and a garment image.",
                "Please provide both the person photo and the garment image.",
                "To perform try-on, I require two images: person and garment."
            ],
            'batch_processing': [
                "Processing {count} garments in batch mode...",
                "Running batch try-on for {count} garments. This will take a bit longer.",
                "Batch processing initiated for {count} garments..."
            ],
            'pose_analysis': [
                "Pose analysis complete! Found {keypoints} keypoints with {orientation} orientation.",
                "I've detected the body pose: {keypoints} keypoints visible, {orientation} orientation.",
                "Pose extraction done. Detected {orientation} pose with {keypoints} visible keypoints."
            ]
        }

        self.garment_descriptions = {
            'saree': "a traditional Indian draped garment, typically 5-9 yards of fabric",
            'lehenga': "a traditional Indian long skirt with elaborate embroidery",
            'kurta': "a loose collarless shirt worn in South Asia",
            'kimono': "a traditional Japanese garment with wide sleeves and a wrap-around design",
            'hanbok': "traditional Korean clothing with vibrant colors and simple lines",
            'cheongsam': "a fitted Chinese dress with a high collar",
            'ao_dai': "Vietnamese national garment consisting of a long split tunic",
            'kaftan': "a flowing, loose-fitting robe or tunic",
            'abaya': "a simple, loose over-garment worn by some women in parts of the Muslim world"
        }

    def generate_response(
        self,
        intent: str,
        context: Dict[str, any] = None
    ) -> str:
        """
        Generate response based on intent and context
        Args:
            intent: Recognized intent
            context: Additional context for response generation
        Returns:
            Generated response text
        """
        if context is None:
            context = {}

        # Get template for intent
        templates = self.response_templates.get(intent, self.response_templates['unknown'])

        # Select random template
        template = random.choice(templates)

        # Fill in context variables
        try:
            response = template.format(**context)
        except KeyError as e:
            logger.warning(f"Missing context key: {e}")
            response = template

        return response

    def generate_garment_info_text(self, garment_info: Dict[str, any]) -> str:
        """
        Generate detailed garment information text
        Args:
            garment_info: Garment features dictionary
        Returns:
            Formatted information text
        """
        info_parts = []

        # Colors
        if 'colors' in garment_info and garment_info['colors']:
            colors_str = ', '.join([f"RGB{c}" for c in garment_info['colors'][:3]])
            info_parts.append(f"• Dominant colors: {colors_str}")

        # Pattern
        if garment_info.get('has_pattern'):
            info_parts.append("• Contains patterns/embroidery")

        # Border
        if garment_info.get('has_border'):
            info_parts.append("• Has decorative borders")

        # Fabric type
        if 'fabric_type' in garment_info:
            info_parts.append(f"• Fabric type: {garment_info['fabric_type']}")

        # Draping
        if garment_info.get('has_drape'):
            info_parts.append("• Features draping elements")

        return '\n'.join(info_parts) if info_parts else "No detailed features detected"

    def generate_classification_response(
        self,
        garment_type: str,
        confidence: float,
        probabilities: Dict[str, float] = None
    ) -> str:
        """
        Generate classification result response
        Args:
            garment_type: Detected garment type
            confidence: Confidence score
            probabilities: All class probabilities
        Returns:
            Response text
        """
        # Main classification
        response = self.generate_response(
            'classify_result',
            {'garment_type': garment_type, 'confidence': confidence}
        )

        # Add description if available
        if garment_type in self.garment_descriptions:
            response += f"\n\n{garment_type.replace('_', ' ').title()} is {self.garment_descriptions[garment_type]}."

        # Add top alternatives if provided
        if probabilities:
            sorted_probs = sorted(probabilities.items(), key=lambda x: x[1], reverse=True)
            top_3 = sorted_probs[:3]

            if len(top_3) > 1 and top_3[1][1] > 0.1:
                alts = ', '.join([f"{name} ({prob:.1%})" for name, prob in top_3[1:]])
                response += f"\n\nOther possibilities: {alts}"

        return response

    def generate_tryon_complete_response(
        self,
        garment_type: str,
        garment_info: Dict[str, any] = None
    ) -> str:
        """
        Generate try-on completion response
        Args:
            garment_type: Type of garment tried on
            garment_info: Additional garment information
        Returns:
            Response text
        """
        response = self.generate_response(
            'try_on_complete',
            {'garment_type': garment_type}
        )

        # Add interesting details if available
        if garment_info:
            details = []
            if garment_info.get('has_pattern'):
                details.append("beautiful patterns")
            if garment_info.get('has_border'):
                details.append("decorative borders")
            if garment_info.get('has_drape'):
                details.append("elegant draping")

            if details:
                response += f"\n\nI've preserved the {', '.join(details)} in the try-on result."

        return response

    def generate_error_response(self, error_message: str) -> str:
        """
        Generate error response
        Args:
            error_message: Error description
        Returns:
            Response text
        """
        return self.generate_response('error', {'error': error_message})

    def get_random_encouragement(self) -> str:
        """Get random encouragement message"""
        encouragements = [
            "Looking good!",
            "That style suits you!",
            "Elegant choice!",
            "Beautiful!",
            "Traditional and stunning!",
            "Perfect fit!",
            "Gorgeous!"
        ]
        return random.choice(encouragements)
