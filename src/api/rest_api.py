"""
REST API for Eastern-Clothing VTON
Flask-based API with all endpoints
"""

from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import base64
import io
import os
import logging
import uuid
import numpy as np
from PIL import Image

from ..chatbot import VTONChatbot
from ..inference import VTONPipeline

logger = logging.getLogger(__name__)


def create_app(device='cpu'):
    """
    Create Flask application
    Args:
        device: Device for VTON ('cuda' or 'cpu')
    Returns:
        Flask app instance
    """
    app = Flask(__name__)
    CORS(app)  # Enable CORS for all routes

    # Initialize chatbot and pipeline
    chatbot = VTONChatbot(device=device)
    vton_pipeline = VTONPipeline(device=device)

    logger.info("Flask API initialized")

    # Helper functions
    def decode_image(base64_string):
        """Decode base64 image to numpy array"""
        try:
            image_data = base64.b64decode(base64_string.split(',')[-1])
            image = Image.open(io.BytesIO(image_data)).convert('RGB')
            return np.array(image)
        except Exception as e:
            logger.error(f"Error decoding image: {str(e)}")
            return None

    def encode_image(image_array):
        """Encode numpy array to base64"""
        try:
            image = Image.fromarray(image_array.astype(np.uint8))
            buffered = io.BytesIO()
            image.save(buffered, format="PNG")
            img_str = base64.b64encode(buffered.getvalue()).decode()
            return f"data:image/png;base64,{img_str}"
        except Exception as e:
            logger.error(f"Error encoding image: {str(e)}")
            return None

    # Routes

    @app.route('/')
    def index():
        """API info endpoint"""
        return jsonify({
            'name': 'Eastern-Clothing VTON API',
            'version': '1.0.0',
            'description': 'Virtual Try-On API for Eastern traditional clothing',
            'endpoints': {
                'POST /api/tryon': 'Perform virtual try-on',
                'POST /api/classify': 'Classify garment type',
                'POST /api/pose': 'Extract pose keypoints',
                'POST /api/chat': 'Chat with VTON assistant',
                'GET /api/supported-garments': 'List supported garment types',
                'GET /api/status': 'System status',
                'GET /api/health': 'Health check'
            },
            'status': 'operational'
        })

    @app.route('/api/health', methods=['GET'])
    def health():
        """Health check"""
        return jsonify({
            'status': 'healthy',
            'models_loaded': True
        })

    @app.route('/api/status', methods=['GET'])
    def status():
        """System status"""
        model_info = vton_pipeline.engine.get_model_info()
        return jsonify({
            'status': 'operational',
            'device': model_info['device'],
            'models': model_info['models_loaded'],
            'active_sessions': len(chatbot.get_active_sessions())
        })

    @app.route('/api/supported-garments', methods=['GET'])
    def supported_garments():
        """List supported garment types"""
        return jsonify({
            'garment_types': [
                {'id': 'saree', 'name': 'Saree', 'region': 'Indian'},
                {'id': 'lehenga', 'name': 'Lehenga', 'region': 'Indian'},
                {'id': 'kurta', 'name': 'Kurta', 'region': 'South Asian'},
                {'id': 'salwar_kameez', 'name': 'Salwar Kameez', 'region': 'South Asian'},
                {'id': 'anarkali', 'name': 'Anarkali', 'region': 'Indian'},
                {'id': 'sherwani', 'name': 'Sherwani', 'region': 'South Asian'},
                {'id': 'kimono', 'name': 'Kimono', 'region': 'Japanese'},
                {'id': 'yukata', 'name': 'Yukata', 'region': 'Japanese'},
                {'id': 'hanbok', 'name': 'Hanbok', 'region': 'Korean'},
                {'id': 'cheongsam', 'name': 'Cheongsam', 'region': 'Chinese'},
                {'id': 'qipao', 'name': 'Qipao', 'region': 'Chinese'},
                {'id': 'ao_dai', 'name': 'Ao Dai', 'region': 'Vietnamese'},
                {'id': 'kaftan', 'name': 'Kaftan', 'region': 'Middle Eastern'},
                {'id': 'abaya', 'name': 'Abaya', 'region': 'Middle Eastern'},
                {'id': 'thobe', 'name': 'Thobe', 'region': 'Middle Eastern'}
            ]
        })

    @app.route('/api/tryon', methods=['POST'])
    def tryon():
        """Virtual try-on endpoint"""
        try:
            data = request.get_json()

            if not data:
                return jsonify({'error': 'No data provided'}), 400

            # Get images from request
            person_image_b64 = data.get('person_image')
            garment_image_b64 = data.get('garment_image')
            quality = data.get('quality', 'balanced')

            if not person_image_b64 or not garment_image_b64:
                return jsonify({'error': 'Both person_image and garment_image are required'}), 400

            # Decode images
            person_image = decode_image(person_image_b64)
            garment_image = decode_image(garment_image_b64)

            if person_image is None or garment_image is None:
                return jsonify({'error': 'Failed to decode images'}), 400

            logger.info(f"Processing try-on request with quality: {quality}")

            # Perform try-on
            results = vton_pipeline.try_on(
                person_image=person_image,
                garment_image=garment_image,
                quality=quality
            )

            # Encode result image
            result_image_b64 = encode_image(results['tryon_image'])

            if result_image_b64 is None:
                return jsonify({'error': 'Failed to encode result image'}), 500

            return jsonify({
                'success': True,
                'tryon_image': result_image_b64,
                'garment_type': results['garment_type'],
                'garment_info': results.get('garment_info', {}),
                'quality': quality
            })

        except Exception as e:
            logger.error(f"Error in try-on endpoint: {str(e)}", exc_info=True)
            return jsonify({'error': str(e)}), 500

    @app.route('/api/classify', methods=['POST'])
    def classify():
        """Garment classification endpoint"""
        try:
            data = request.get_json()

            if not data:
                return jsonify({'error': 'No data provided'}), 400

            garment_image_b64 = data.get('garment_image')

            if not garment_image_b64:
                return jsonify({'error': 'garment_image is required'}), 400

            # Decode image
            garment_image = decode_image(garment_image_b64)

            if garment_image is None:
                return jsonify({'error': 'Failed to decode image'}), 400

            # Classify
            results = vton_pipeline.classify_garment(garment_image)

            return jsonify({
                'success': True,
                'garment_type': results['garment_type'],
                'probabilities': results['probabilities'],
                'features': results['features']
            })

        except Exception as e:
            logger.error(f"Error in classify endpoint: {str(e)}", exc_info=True)
            return jsonify({'error': str(e)}), 500

    @app.route('/api/pose', methods=['POST'])
    def pose():
        """Pose extraction endpoint"""
        try:
            data = request.get_json()

            if not data:
                return jsonify({'error': 'No data provided'}), 400

            person_image_b64 = data.get('person_image')

            if not person_image_b64:
                return jsonify({'error': 'person_image is required'}), 400

            # Decode image
            person_image = decode_image(person_image_b64)

            if person_image is None:
                return jsonify({'error': 'Failed to decode image'}), 400

            # Extract pose
            results = vton_pipeline.extract_pose(person_image)

            return jsonify({
                'success': True,
                'keypoints': results['keypoints'].tolist(),
                'confidence': results['confidence'].tolist(),
                'pose_info': results['pose_info']
            })

        except Exception as e:
            logger.error(f"Error in pose endpoint: {str(e)}", exc_info=True)
            return jsonify({'error': str(e)}), 500

    @app.route('/api/chat', methods=['POST'])
    def chat():
        """Chat endpoint"""
        try:
            data = request.get_json()

            if not data:
                return jsonify({'error': 'No data provided'}), 400

            session_id = data.get('session_id', str(uuid.uuid4()))
            message = data.get('message', '')
            person_image_b64 = data.get('person_image')
            garment_image_b64 = data.get('garment_image')

            # Decode images if provided
            person_image = decode_image(person_image_b64) if person_image_b64 else None
            garment_image = decode_image(garment_image_b64) if garment_image_b64 else None

            # Process message
            response = chatbot.process_message(
                session_id=session_id,
                message=message,
                person_image=person_image,
                garment_image=garment_image
            )

            # Encode tryon image if present
            if 'tryon_image' in response:
                response['tryon_image'] = encode_image(response['tryon_image'])

            response['session_id'] = session_id

            return jsonify(response)

        except Exception as e:
            logger.error(f"Error in chat endpoint: {str(e)}", exc_info=True)
            return jsonify({'error': str(e)}), 500

    @app.route('/api/session/<session_id>', methods=['DELETE'])
    def delete_session(session_id):
        """Delete chat session"""
        try:
            chatbot.clear_session(session_id)
            return jsonify({'success': True, 'message': 'Session cleared'})
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    @app.route('/api/session/<session_id>/history', methods=['GET'])
    def get_history(session_id):
        """Get conversation history"""
        try:
            history = chatbot.get_conversation_history(session_id)
            return jsonify({'history': history})
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    return app


if __name__ == '__main__':
    # Run development server
    app = create_app(device='cpu')
    app.run(host='0.0.0.0', port=5000, debug=True)
