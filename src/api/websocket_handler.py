"""
WebSocket Handler for Real-Time VTON
Handles WebSocket connections for interactive try-on
"""

import asyncio
import json
import logging
import base64
from typing import Dict
import numpy as np
from PIL import Image
import io

logger = logging.getLogger(__name__)


class WebSocketHandler:
    """
    WebSocket handler for real-time VTON interactions
    Can be used with Flask-SocketIO or other WebSocket libraries
    """

    def __init__(self, vton_chatbot):
        """
        Initialize WebSocket handler
        Args:
            vton_chatbot: VTONChatbot instance
        """
        self.chatbot = vton_chatbot
        self.active_connections = {}
        logger.info("WebSocket handler initialized")

    def decode_image(self, base64_string: str) -> np.ndarray:
        """Decode base64 image to numpy array"""
        try:
            image_data = base64.b64decode(base64_string.split(',')[-1])
            image = Image.open(io.BytesIO(image_data)).convert('RGB')
            return np.array(image)
        except Exception as e:
            logger.error(f"Error decoding image: {str(e)}")
            return None

    def encode_image(self, image_array: np.ndarray) -> str:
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

    async def handle_connect(self, connection_id: str):
        """Handle new WebSocket connection"""
        self.active_connections[connection_id] = {
            'session_id': connection_id,
            'connected_at': asyncio.get_event_loop().time()
        }
        logger.info(f"WebSocket connected: {connection_id}")

        return {
            'type': 'connection_established',
            'connection_id': connection_id,
            'message': 'Connected to Eastern-Clothing VTON WebSocket'
        }

    async def handle_disconnect(self, connection_id: str):
        """Handle WebSocket disconnection"""
        if connection_id in self.active_connections:
            del self.active_connections[connection_id]
        logger.info(f"WebSocket disconnected: {connection_id}")

    async def handle_message(self, connection_id: str, message: Dict) -> Dict:
        """
        Handle incoming WebSocket message
        Args:
            connection_id: Connection identifier
            message: Message data
        Returns:
            Response data
        """
        try:
            msg_type = message.get('type', 'unknown')
            logger.info(f"WebSocket message from {connection_id}: type={msg_type}")

            if msg_type == 'chat':
                return await self._handle_chat_message(connection_id, message)
            elif msg_type == 'tryon':
                return await self._handle_tryon_message(connection_id, message)
            elif msg_type == 'classify':
                return await self._handle_classify_message(connection_id, message)
            elif msg_type == 'pose':
                return await self._handle_pose_message(connection_id, message)
            elif msg_type == 'ping':
                return {'type': 'pong', 'timestamp': asyncio.get_event_loop().time()}
            else:
                return {
                    'type': 'error',
                    'message': f'Unknown message type: {msg_type}'
                }

        except Exception as e:
            logger.error(f"Error handling WebSocket message: {str(e)}", exc_info=True)
            return {
                'type': 'error',
                'message': str(e)
            }

    async def _handle_chat_message(self, connection_id: str, message: Dict) -> Dict:
        """Handle chat message"""
        text = message.get('text', '')
        person_image_b64 = message.get('person_image')
        garment_image_b64 = message.get('garment_image')

        # Decode images if provided
        person_image = self.decode_image(person_image_b64) if person_image_b64 else None
        garment_image = self.decode_image(garment_image_b64) if garment_image_b64 else None

        # Process with chatbot
        response = self.chatbot.process_message(
            session_id=connection_id,
            message=text,
            person_image=person_image,
            garment_image=garment_image
        )

        # Encode tryon image if present
        if 'tryon_image' in response:
            response['tryon_image'] = self.encode_image(response['tryon_image'])

        response['type'] = 'chat_response'
        return response

    async def _handle_tryon_message(self, connection_id: str, message: Dict) -> Dict:
        """Handle direct try-on request"""
        person_image_b64 = message.get('person_image')
        garment_image_b64 = message.get('garment_image')
        quality = message.get('quality', 'balanced')

        if not person_image_b64 or not garment_image_b64:
            return {
                'type': 'error',
                'message': 'Both person_image and garment_image are required'
            }

        # Send processing status
        yield {
            'type': 'processing',
            'stage': 'preprocessing',
            'message': 'Processing images...'
        }

        # Decode images
        person_image = self.decode_image(person_image_b64)
        garment_image = self.decode_image(garment_image_b64)

        yield {
            'type': 'processing',
            'stage': 'synthesis',
            'message': 'Generating try-on result...'
        }

        # Perform try-on
        results = self.chatbot.vton_pipeline.try_on(
            person_image=person_image,
            garment_image=garment_image,
            quality=quality
        )

        # Encode result
        result_image_b64 = self.encode_image(results['tryon_image'])

        return {
            'type': 'tryon_result',
            'tryon_image': result_image_b64,
            'garment_type': results['garment_type'],
            'garment_info': results.get('garment_info', {})
        }

    async def _handle_classify_message(self, connection_id: str, message: Dict) -> Dict:
        """Handle garment classification request"""
        garment_image_b64 = message.get('garment_image')

        if not garment_image_b64:
            return {
                'type': 'error',
                'message': 'garment_image is required'
            }

        # Decode image
        garment_image = self.decode_image(garment_image_b64)

        # Classify
        results = self.chatbot.vton_pipeline.classify_garment(garment_image)

        return {
            'type': 'classification_result',
            'garment_type': results['garment_type'],
            'probabilities': results['probabilities'],
            'features': results['features']
        }

    async def _handle_pose_message(self, connection_id: str, message: Dict) -> Dict:
        """Handle pose extraction request"""
        person_image_b64 = message.get('person_image')

        if not person_image_b64:
            return {
                'type': 'error',
                'message': 'person_image is required'
            }

        # Decode image
        person_image = self.decode_image(person_image_b64)

        # Extract pose
        results = self.chatbot.vton_pipeline.extract_pose(person_image)

        return {
            'type': 'pose_result',
            'keypoints': results['keypoints'].tolist(),
            'confidence': results['confidence'].tolist(),
            'pose_info': results['pose_info']
        }

    def get_active_connections_count(self) -> int:
        """Get number of active connections"""
        return len(self.active_connections)

    def get_connection_info(self, connection_id: str) -> Dict:
        """Get connection information"""
        return self.active_connections.get(connection_id, {})


# Example integration with Flask-SocketIO
def create_socketio_handlers(socketio, chatbot):
    """
    Create Flask-SocketIO event handlers
    Args:
        socketio: SocketIO instance
        chatbot: VTONChatbot instance
    """
    ws_handler = WebSocketHandler(chatbot)

    @socketio.on('connect')
    def handle_connect():
        connection_id = request.sid
        response = asyncio.run(ws_handler.handle_connect(connection_id))
        socketio.emit('connected', response)

    @socketio.on('disconnect')
    def handle_disconnect():
        connection_id = request.sid
        asyncio.run(ws_handler.handle_disconnect(connection_id))

    @socketio.on('message')
    def handle_message(data):
        connection_id = request.sid
        response = asyncio.run(ws_handler.handle_message(connection_id, data))
        socketio.emit('response', response)

    @socketio.on('chat')
    def handle_chat(data):
        connection_id = request.sid
        response = asyncio.run(ws_handler._handle_chat_message(connection_id, data))
        socketio.emit('chat_response', response)

    @socketio.on('tryon')
    def handle_tryon(data):
        connection_id = request.sid
        response = asyncio.run(ws_handler._handle_tryon_message(connection_id, data))
        socketio.emit('tryon_result', response)

    return ws_handler
