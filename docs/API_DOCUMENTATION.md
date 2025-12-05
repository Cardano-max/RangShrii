# API Documentation

## Base URL

```
http://localhost:5000
```

## Authentication

Currently no authentication is required for this demonstration. In production, use Bearer token authentication:

```
Authorization: Bearer <your_api_key>
```

## Response Format

All responses are in JSON format:

```json
{
  "success": true,
  "data": {},
  "error": null
}
```

## Endpoints

### 1. Get API Information

```
GET /
```

**Response:**
```json
{
  "name": "Eastern-Clothing VTON API",
  "version": "1.0.0",
  "description": "Virtual Try-On API for Eastern traditional clothing",
  "endpoints": {},
  "status": "operational"
}
```

### 2. Health Check

```
GET /api/health
```

**Response:**
```json
{
  "status": "healthy",
  "models_loaded": true
}
```

### 3. System Status

```
GET /api/status
```

**Response:**
```json
{
  "status": "operational",
  "device": "cuda",
  "models": ["garment_segmentation", "pose_estimation", ...],
  "active_sessions": 5
}
```

### 4. List Supported Garments

```
GET /api/supported-garments
```

**Response:**
```json
{
  "garment_types": [
    {
      "id": "saree",
      "name": "Saree",
      "region": "Indian"
    },
    ...
  ]
}
```

### 5. Virtual Try-On

```
POST /api/tryon
```

**Request Body:**
```json
{
  "person_image": "data:image/jpeg;base64,/9j/4AAQSkZJRg...",
  "garment_image": "data:image/jpeg;base64,/9j/4AAQSkZJRg...",
  "quality": "balanced"
}
```

**Parameters:**
- `person_image` (required): Base64 encoded image
- `garment_image` (required): Base64 encoded image
- `quality` (optional): "fast", "balanced", or "high" (default: "balanced")

**Response:**
```json
{
  "success": true,
  "tryon_image": "data:image/png;base64,iVBORw0KGgoAAAANS...",
  "garment_type": "saree",
  "garment_info": {
    "colors": [[150, 50, 200], ...],
    "has_pattern": true,
    "has_border": true,
    "fabric_type": "silk"
  },
  "quality": "balanced"
}
```

**Example (cURL):**
```bash
curl -X POST http://localhost:5000/api/tryon \
  -H "Content-Type: application/json" \
  -d '{
    "person_image": "data:image/jpeg;base64,...",
    "garment_image": "data:image/jpeg;base64,...",
    "quality": "high"
  }'
```

### 6. Classify Garment

```
POST /api/classify
```

**Request Body:**
```json
{
  "garment_image": "data:image/jpeg;base64,/9j/4AAQSkZJRg..."
}
```

**Response:**
```json
{
  "success": true,
  "garment_type": "kimono",
  "probabilities": {
    "kimono": 0.92,
    "yukata": 0.05,
    "hanbok": 0.02,
    ...
  },
  "features": {
    "colors": [[200, 50, 100], ...],
    "has_pattern": true,
    "has_border": false,
    "fabric_type": "silk"
  }
}
```

### 7. Extract Pose

```
POST /api/pose
```

**Request Body:**
```json
{
  "person_image": "data:image/jpeg;base64,/9j/4AAQSkZJRg..."
}
```

**Response:**
```json
{
  "success": true,
  "keypoints": [
    [192, 64],    // nose
    [184, 60],    // left_eye
    [200, 60],    // right_eye
    ...
  ],
  "confidence": [0.95, 0.93, 0.94, ...],
  "pose_info": {
    "orientation": "front",
    "alignment_score": 0.87,
    "visible_keypoints": 17,
    "total_keypoints": 18
  }
}
```

### 8. Chat with Assistant

```
POST /api/chat
```

**Request Body:**
```json
{
  "session_id": "user_123",
  "message": "Can you help me try on a saree?",
  "person_image": "data:image/jpeg;base64,...",
  "garment_image": "data:image/jpeg;base64,..."
}
```

**Parameters:**
- `session_id` (optional): Session identifier (generated if not provided)
- `message` (required): User's message text
- `person_image` (optional): Base64 encoded image
- `garment_image` (optional): Base64 encoded image

**Response:**
```json
{
  "session_id": "user_123",
  "text": "I'll help you try on that beautiful saree! Here's how it looks...",
  "type": "tryon_result",
  "tryon_image": "data:image/png;base64,...",
  "garment_type": "saree",
  "garment_info": {}
}
```

**Response Types:**
- `text`: Simple text response
- `tryon_result`: Virtual try-on result with image
- `classification`: Garment classification result
- `pose_analysis`: Pose extraction result
- `error`: Error message

### 9. Get Chat History

```
GET /api/session/<session_id>/history
```

**Response:**
```json
{
  "history": [
    {
      "role": "user",
      "content": "Hello",
      "timestamp": "2024-01-01T12:00:00Z"
    },
    {
      "role": "assistant",
      "content": "Hi! How can I help?",
      "intent": "greeting",
      "timestamp": "2024-01-01T12:00:01Z"
    },
    ...
  ]
}
```

### 10. Delete Session

```
DELETE /api/session/<session_id>
```

**Response:**
```json
{
  "success": true,
  "message": "Session cleared"
}
```

## WebSocket API

### Connection

```javascript
const socket = io('http://localhost:5000');

socket.on('connect', () => {
  console.log('Connected to VTON WebSocket');
});
```

### Message Types

#### 1. Chat Message

**Send:**
```javascript
socket.emit('chat', {
  text: 'Try on this garment',
  person_image: 'data:image/jpeg;base64,...',
  garment_image: 'data:image/jpeg;base64,...'
});
```

**Receive:**
```javascript
socket.on('chat_response', (data) => {
  console.log(data.text);
  if (data.tryon_image) {
    // Display try-on result
  }
});
```

#### 2. Try-On Request

**Send:**
```javascript
socket.emit('tryon', {
  person_image: 'data:image/jpeg;base64,...',
  garment_image: 'data:image/jpeg;base64,...',
  quality: 'high'
});
```

**Receive:**
```javascript
socket.on('processing', (data) => {
  console.log(`Stage: ${data.stage}`);
});

socket.on('tryon_result', (data) => {
  console.log('Try-on complete!');
  // Display data.tryon_image
});
```

#### 3. Ping/Pong

**Send:**
```javascript
socket.emit('message', { type: 'ping' });
```

**Receive:**
```javascript
socket.on('response', (data) => {
  if (data.type === 'pong') {
    console.log('Connection alive');
  }
});
```

## Error Codes

| Status Code | Description |
|-------------|-------------|
| 200 | Success |
| 400 | Bad Request - Invalid input |
| 404 | Not Found - Endpoint doesn't exist |
| 500 | Internal Server Error |

## Error Response Format

```json
{
  "error": "Error message description",
  "code": "ERROR_CODE",
  "details": {}
}
```

## Rate Limiting (Production)

In production, implement rate limiting:

```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1609459200
```

## Image Format

### Encoding

All images must be base64 encoded with data URI format:

```
data:image/jpeg;base64,/9j/4AAQSkZJRg...
data:image/png;base64,iVBORw0KGgo...
```

### Size Limits

- Max image size: 10MB
- Recommended resolution: 512x384 to 1024x768
- Supported formats: JPEG, PNG, WebP

### Encoding Example (JavaScript)

```javascript
function encodeImage(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = reject;
    reader.readAsDataURL(file);
  });
}

const personImage = await encodeImage(personFile);
const garmentImage = await encodeImage(garmentFile);
```

### Encoding Example (Python)

```python
import base64

def encode_image(image_path):
    with open(image_path, 'rb') as f:
        image_data = f.read()
    base64_string = base64.b64encode(image_data).decode()
    return f"data:image/jpeg;base64,{base64_string}"

person_image = encode_image('person.jpg')
garment_image = encode_image('garment.jpg')
```

## Example Workflows

### 1. Simple Try-On

```python
import requests
import base64

# Encode images
with open('person.jpg', 'rb') as f:
    person_b64 = 'data:image/jpeg;base64,' + base64.b64encode(f.read()).decode()

with open('garment.jpg', 'rb') as f:
    garment_b64 = 'data:image/jpeg;base64,' + base64.b64encode(f.read()).decode()

# Make request
response = requests.post('http://localhost:5000/api/tryon', json={
    'person_image': person_b64,
    'garment_image': garment_b64,
    'quality': 'balanced'
})

result = response.json()
if result['success']:
    # Save result
    result_image = result['tryon_image']
    # Process result_image
```

### 2. Conversational Try-On

```python
import requests

session_id = 'user_' + str(uuid.uuid4())

# Start conversation
response = requests.post('http://localhost:5000/api/chat', json={
    'session_id': session_id,
    'message': 'Hello, I want to try on some traditional clothing'
})

print(response.json()['text'])

# Send try-on request
response = requests.post('http://localhost:5000/api/chat', json={
    'session_id': session_id,
    'message': 'Try on this saree',
    'person_image': person_b64,
    'garment_image': garment_b64
})

print(response.json()['text'])
if 'tryon_image' in response.json():
    # Process result
    pass
```

### 3. Batch Processing

```python
# Classify first
garments = ['garment1.jpg', 'garment2.jpg', 'garment3.jpg']

for garment_path in garments:
    with open(garment_path, 'rb') as f:
        garment_b64 = 'data:image/jpeg;base64,' + base64.b64encode(f.read()).decode()

    response = requests.post('http://localhost:5000/api/classify', json={
        'garment_image': garment_b64
    })

    print(f"{garment_path}: {response.json()['garment_type']}")

# Try on all
for garment_path in garments:
    # Try-on request
    pass
```

## Client Libraries

### JavaScript/Node.js

```javascript
class VTONClient {
  constructor(baseURL = 'http://localhost:5000') {
    this.baseURL = baseURL;
  }

  async tryon(personImage, garmentImage, quality = 'balanced') {
    const response = await fetch(`${this.baseURL}/api/tryon`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        person_image: personImage,
        garment_image: garmentImage,
        quality: quality
      })
    });
    return await response.json();
  }

  async classify(garmentImage) {
    const response = await fetch(`${this.baseURL}/api/classify`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ garment_image: garmentImage })
    });
    return await response.json();
  }
}

// Usage
const client = new VTONClient();
const result = await client.tryon(personImage, garmentImage, 'high');
```

### Python

```python
class VTONClient:
    def __init__(self, base_url='http://localhost:5000'):
        self.base_url = base_url
        self.session = requests.Session()

    def tryon(self, person_image, garment_image, quality='balanced'):
        response = self.session.post(
            f'{self.base_url}/api/tryon',
            json={
                'person_image': person_image,
                'garment_image': garment_image,
                'quality': quality
            }
        )
        return response.json()

    def classify(self, garment_image):
        response = self.session.post(
            f'{self.base_url}/api/classify',
            json={'garment_image': garment_image}
        )
        return response.json()

# Usage
client = VTONClient()
result = client.tryon(person_image, garment_image, 'high')
```

## Support

For API support and questions, refer to the main documentation.

---

**Last Updated**: December 2024
**API Version**: 1.0.0
