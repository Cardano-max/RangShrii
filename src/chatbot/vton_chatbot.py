"""
VTON Chatbot Module
Main conversational interface for Eastern-Clothing VTON
"""

import logging
from typing import Dict, Optional, List
import json

from .intent_recognizer import IntentRecognizer
from .response_generator import ResponseGenerator
from ..inference import VTONPipeline

logger = logging.getLogger(__name__)


class VTONChatbot:
    """
    Conversational chatbot for Eastern-Clothing VTON
    Operates entirely locally without external API dependencies
    """

    def __init__(self, device: str = 'cpu'):
        """
        Initialize chatbot
        Args:
            device: Device for VTON pipeline ('cuda' or 'cpu')
        """
        logger.info("Initializing VTON Chatbot...")

        # Initialize components
        self.intent_recognizer = IntentRecognizer()
        self.response_generator = ResponseGenerator()
        self.vton_pipeline = VTONPipeline(device=device)

        # Session management
        self.sessions = {}

        logger.info("Chatbot initialized successfully")

    def create_session(self, session_id: str) -> Dict[str, any]:
        """
        Create a new chat session
        Args:
            session_id: Unique session identifier
        Returns:
            Session data
        """
        self.sessions[session_id] = {
            'history': [],
            'context': {},
            'state': 'idle',
            'person_image': None,
            'garment_images': []
        }

        logger.info(f"Created session: {session_id}")
        return self.sessions[session_id]

    def get_session(self, session_id: str) -> Optional[Dict[str, any]]:
        """Get existing session"""
        return self.sessions.get(session_id)

    def process_message(
        self,
        session_id: str,
        message: str,
        person_image: Optional[str] = None,
        garment_image: Optional[str] = None
    ) -> Dict[str, any]:
        """
        Process user message and generate response
        Args:
            session_id: Session identifier
            message: User's message text
            person_image: Optional person image path/data
            garment_image: Optional garment image path/data
        Returns:
            Response dictionary
        """
        # Get or create session
        if session_id not in self.sessions:
            self.create_session(session_id)

        session = self.sessions[session_id]

        # Store images in session if provided
        if person_image:
            session['person_image'] = person_image
        if garment_image:
            if garment_image not in session['garment_images']:
                session['garment_images'].append(garment_image)

        # Add message to history
        session['history'].append({
            'role': 'user',
            'content': message,
            'has_person_image': person_image is not None,
            'has_garment_image': garment_image is not None
        })

        # Recognize intent
        intent, confidence = self.intent_recognizer.recognize(message)

        # Extract entities
        entities = self.intent_recognizer.extract_entities(message)

        logger.info(f"Session {session_id}: Intent={intent}, Confidence={confidence:.2f}, Entities={entities}")

        # Process based on intent
        response = self._handle_intent(
            session_id,
            intent,
            entities,
            person_image,
            garment_image
        )

        # Add response to history
        session['history'].append({
            'role': 'assistant',
            'content': response.get('text', ''),
            'intent': intent
        })

        return response

    def _handle_intent(
        self,
        session_id: str,
        intent: str,
        entities: Dict[str, any],
        person_image: Optional[str],
        garment_image: Optional[str]
    ) -> Dict[str, any]:
        """
        Handle specific intent
        Args:
            session_id: Session ID
            intent: Recognized intent
            entities: Extracted entities
            person_image: Person image if provided
            garment_image: Garment image if provided
        Returns:
            Response dictionary
        """
        session = self.sessions[session_id]

        try:
            # Greeting
            if intent == 'greeting':
                return {
                    'text': self.response_generator.generate_response('greeting'),
                    'type': 'text'
                }

            # Help
            elif intent == 'help':
                return {
                    'text': self.response_generator.generate_response('help'),
                    'type': 'text'
                }

            # Status
            elif intent == 'status':
                model_info = self.vton_pipeline.engine.get_model_info()
                status_text = self.response_generator.generate_response('status')
                status_text += f"\n\nDevice: {model_info['device']}"
                status_text += f"\nModels loaded: {len(model_info['models_loaded'])}"
                return {
                    'text': status_text,
                    'type': 'text',
                    'model_info': model_info
                }

            # Supported garments
            elif intent == 'supported_garments':
                return {
                    'text': self.response_generator.generate_response('supported_garments'),
                    'type': 'text'
                }

            # Try-on
            elif intent == 'try_on':
                # Check if we have both images
                person_img = person_image or session.get('person_image')
                garment_img = garment_image or (session['garment_images'][-1] if session['garment_images'] else None)

                if not person_img or not garment_img:
                    return {
                        'text': self.response_generator.generate_response('missing_images'),
                        'type': 'text',
                        'requires_images': True
                    }

                # Perform try-on
                quality = entities.get('quality', 'balanced')

                processing_msg = self.response_generator.generate_response('try_on_processing')

                logger.info(f"Starting try-on: person={person_img}, garment={garment_img}, quality={quality}")

                results = self.vton_pipeline.try_on(
                    person_image=person_img,
                    garment_image=garment_img,
                    quality=quality
                )

                completion_msg = self.response_generator.generate_tryon_complete_response(
                    garment_type=results['garment_type'],
                    garment_info=results.get('garment_info')
                )

                encouragement = self.response_generator.get_random_encouragement()

                return {
                    'text': f"{processing_msg}\n\n{completion_msg}\n\n{encouragement}",
                    'type': 'tryon_result',
                    'tryon_image': results['tryon_image'],
                    'garment_type': results['garment_type'],
                    'garment_info': results.get('garment_info'),
                    'quality': quality
                }

            # Classify garment
            elif intent == 'classify_garment':
                garment_img = garment_image or (session['garment_images'][-1] if session['garment_images'] else None)

                if not garment_img:
                    return {
                        'text': self.response_generator.generate_response('classify_request'),
                        'type': 'text',
                        'requires_garment_image': True
                    }

                results = self.vton_pipeline.classify_garment(garment_img)

                response_text = self.response_generator.generate_classification_response(
                    garment_type=results['garment_type'],
                    confidence=results['probabilities'][results['garment_type']],
                    probabilities=results['probabilities']
                )

                return {
                    'text': response_text,
                    'type': 'classification',
                    'garment_type': results['garment_type'],
                    'probabilities': results['probabilities'],
                    'features': results['features']
                }

            # Garment info
            elif intent == 'garment_info':
                garment_img = garment_image or (session['garment_images'][-1] if session['garment_images'] else None)

                if not garment_img:
                    return {
                        'text': "Please provide a garment image to analyze.",
                        'type': 'text',
                        'requires_garment_image': True
                    }

                results = self.vton_pipeline.classify_garment(garment_img)

                info_text = self.response_generator.generate_garment_info_text(results['features'])

                response_text = self.response_generator.generate_response(
                    'garment_info',
                    {'info': info_text}
                )

                response_text = f"**{results['garment_type'].replace('_', ' ').title()}**\n\n{response_text}"

                return {
                    'text': response_text,
                    'type': 'garment_analysis',
                    'garment_type': results['garment_type'],
                    'features': results['features']
                }

            # Pose extraction
            elif intent == 'pose_extraction':
                person_img = person_image or session.get('person_image')

                if not person_img:
                    return {
                        'text': "Please provide a person image for pose extraction.",
                        'type': 'text',
                        'requires_person_image': True
                    }

                results = self.vton_pipeline.extract_pose(person_img)

                pose_info = results['pose_info']
                response_text = self.response_generator.generate_response(
                    'pose_analysis',
                    {
                        'keypoints': pose_info['visible_keypoints'],
                        'orientation': pose_info['orientation']
                    }
                )

                return {
                    'text': response_text,
                    'type': 'pose_analysis',
                    'keypoints': results['keypoints'].tolist(),
                    'confidence': results['confidence'].tolist(),
                    'pose_info': pose_info
                }

            # Batch try-on
            elif intent == 'batch_tryon':
                person_img = person_image or session.get('person_image')
                garment_imgs = session['garment_images']

                if not person_img:
                    return {
                        'text': "Please provide a person image for batch try-on.",
                        'type': 'text',
                        'requires_person_image': True
                    }

                if len(garment_imgs) < 2:
                    return {
                        'text': "Please provide at least 2 garment images for batch processing.",
                        'type': 'text',
                        'requires_multiple_garments': True
                    }

                quality = entities.get('quality', 'fast')  # Use fast for batch

                processing_msg = self.response_generator.generate_response(
                    'batch_processing',
                    {'count': len(garment_imgs)}
                )

                results = self.vton_pipeline.batch_try_on(
                    person_image=person_img,
                    garment_images=garment_imgs,
                    quality=quality
                )

                return {
                    'text': f"{processing_msg}\n\nBatch processing complete! Generated {len(results)} try-on results.",
                    'type': 'batch_tryon_results',
                    'results': results,
                    'count': len(results)
                }

            # Unknown intent
            else:
                return {
                    'text': self.response_generator.generate_response('unknown'),
                    'type': 'text'
                }

        except Exception as e:
            logger.error(f"Error handling intent: {str(e)}", exc_info=True)
            return {
                'text': self.response_generator.generate_error_response(str(e)),
                'type': 'error',
                'error': str(e)
            }

    def get_conversation_history(self, session_id: str) -> List[Dict[str, any]]:
        """
        Get conversation history for session
        Args:
            session_id: Session identifier
        Returns:
            List of messages
        """
        session = self.get_session(session_id)
        if session:
            return session['history']
        return []

    def clear_session(self, session_id: str):
        """Clear session data"""
        if session_id in self.sessions:
            del self.sessions[session_id]
            logger.info(f"Cleared session: {session_id}")

    def get_active_sessions(self) -> List[str]:
        """Get list of active session IDs"""
        return list(self.sessions.keys())
