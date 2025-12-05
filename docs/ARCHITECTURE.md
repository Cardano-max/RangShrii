# Eastern-Clothing VTON System Architecture

## Table of Contents
1. [System Overview](#system-overview)
2. [Component Architecture](#component-architecture)
3. [Data Flow](#data-flow)
4. [Model Architecture](#model-architecture)
5. [Inference Pipeline](#inference-pipeline)
6. [API Design](#api-design)
7. [Scalability](#scalability)

## System Overview

The Eastern-Clothing VTON system is designed as a modular, production-ready architecture that demonstrates how fine-tuned models for Eastern traditional clothing would operate in a real-world deployment.

### Design Principles

1. **Modularity**: Each component is independent and replaceable
2. **Locality**: No external API dependencies for core functionality
3. **Scalability**: Designed for horizontal scaling
4. **Cultural Specificity**: Optimized for Eastern garment characteristics
5. **Production-Ready**: Complete error handling, logging, and monitoring

## Component Architecture

### 1. Model Layer

```
models/
├── checkpoints/          # Trained model weights (.pt files)
│   ├── garment_segmentation.pt
│   ├── pose_estimation.pt
│   ├── garment_encoder.pt
│   ├── tryon_generator.pt
│   ├── garment_classifier.pt
│   └── refinement_network.pt
│
└── configs/              # Model configurations
    └── model_config.yaml
```

**Purpose**: Contains all fine-tuned model architectures and weights

**Models**:
- **Garment Segmentation**: U-Net architecture, 15-class semantic segmentation
- **Pose Estimation**: HRNet, 18 keypoint detection
- **Garment Encoder**: VAE, 512-dimensional latent space
- **Try-On Generator**: Diffusion U-Net, conditional image synthesis
- **Garment Classifier**: ResNet-50, 25-class classification
- **Refinement Network**: GAN-based post-processor

### 2. Preprocessing Pipeline

```python
src/preprocessing/
├── image_processor.py      # General image operations
├── garment_processor.py    # Garment-specific processing
└── pose_processor.py       # Pose-related operations
```

**Responsibilities**:
- Image loading and validation
- Normalization and resizing
- Garment feature extraction (colors, patterns, draping)
- Pose keypoint processing
- Data augmentation (training mode)

**Key Features**:
- Handles multiple image formats
- Maintains aspect ratios with padding
- Eastern garment-specific preprocessing
- Efficient batch processing

### 3. Inference Engine

```python
src/inference/
├── vton_engine.py     # Core VTON orchestration
└── pipeline.py        # Simplified interface
```

**VTONEngine** - Complete Pipeline:
```
Input: Person Image + Garment Image
  ↓
1. Preprocess Images
  ↓
2. Extract Pose (HRNet)
  ↓
3. Generate Segmentation (U-Net)
  ↓
4. Encode Garment (VAE)
  ↓
5. Classify Garment (ResNet)
  ↓
6. Synthesize Try-On (Diffusion)
  ↓
7. Refine Quality (GAN)
  ↓
Output: Try-On Result + Metadata
```

**VTONPipeline** - Simplified Interface:
- High-level API for common operations
- Quality presets (fast/balanced/high)
- Batch processing support

### 4. Chatbot Layer

```python
src/chatbot/
├── vton_chatbot.py         # Main chatbot controller
├── intent_recognizer.py    # Intent classification
└── response_generator.py   # Response generation
```

**Intent Recognition**:
- Pattern-based matching
- Keyword extraction
- Entity extraction (quality, garment types, etc.)
- No external NLP APIs

**Supported Intents**:
- `try_on`: Virtual try-on request
- `classify_garment`: Garment identification
- `garment_info`: Feature extraction
- `pose_extraction`: Pose analysis
- `batch_tryon`: Multiple garments
- `help`: System assistance
- `status`: System status check

**Session Management**:
- Multi-user support
- Conversation history
- Context preservation
- Image caching per session

### 5. API Layer

```python
src/api/
├── rest_api.py           # Flask REST endpoints
└── websocket_handler.py  # WebSocket support
```

**REST API Architecture**:
```
Client Request
  ↓
Flask Route Handler
  ↓
Request Validation
  ↓
Image Decoding (Base64)
  ↓
VTON Pipeline/Chatbot
  ↓
Result Processing
  ↓
Image Encoding (Base64)
  ↓
JSON Response
```

**WebSocket Architecture**:
```
Client Connection
  ↓
WebSocket Handler
  ↓
Message Type Routing
  ↓
Real-Time Processing
  ↓
Progressive Updates
  ↓
Final Result
```

## Data Flow

### Virtual Try-On Flow

```
┌─────────────────┐         ┌──────────────────┐
│  Person Image   │         │  Garment Image   │
└────────┬────────┘         └────────┬─────────┘
         │                           │
         └──────────┬────────────────┘
                    │
                    ▼
         ┌─────────────────────┐
         │  Image Processor    │
         │  - Resize           │
         │  - Normalize        │
         └──────────┬──────────┘
                    │
         ┌──────────┴──────────┐
         │                     │
         ▼                     ▼
┌─────────────────┐   ┌──────────────────┐
│ Pose Estimation │   │ Garment Encoder  │
│ (HRNet)         │   │ (VAE)            │
└────────┬────────┘   └────────┬─────────┘
         │                     │
         │    ┌────────────────┘
         │    │
         │    │    ┌──────────────────┐
         │    │    │  Segmentation    │
         │    │    │  (U-Net)         │
         │    │    └────────┬─────────┘
         │    │             │
         └────┴─────────────┴─────────┐
                                      │
                                      ▼
                          ┌───────────────────────┐
                          │   Try-On Generator    │
                          │   (Diffusion U-Net)   │
                          └──────────┬────────────┘
                                     │
                                     ▼
                          ┌───────────────────────┐
                          │   Refinement Network  │
                          │   (GAN)               │
                          └──────────┬────────────┘
                                     │
                                     ▼
                          ┌───────────────────────┐
                          │   Try-On Result       │
                          └───────────────────────┘
```

## Model Architecture

### 1. Garment Segmentation (U-Net)

```
Input: RGB Image [3, 512, 384]
  ↓
Encoder:
  Conv → BN → ReLU → MaxPool (64 → 128 → 256 → 512 → 1024)
  ↓
Bottleneck:
  Double Conv (1024 channels)
  ↓
Decoder:
  UpConv + Skip Connection → Conv (1024 → 512 → 256 → 128 → 64)
  ↓
Output: Segmentation Map [15, 512, 384]
```

**Classes**: Background, head, torso, arms, legs, garment_upper, garment_lower, drape_fabric, embellishments, collar_neckline, sleeves, hem_border, accessories, jewelry, other

### 2. Pose Estimation (HRNet)

```
Input: RGB Image [3, 256, 192]
  ↓
Stem:
  Conv 3x3, stride 2 → BN → ReLU
  Conv 3x3, stride 2 → BN → ReLU
  ↓
Multi-Resolution Branches:
  Stage 1: [256]
  Stage 2: [32, 64]
  Stage 3: [32, 64, 128]
  Stage 4: [32, 64, 128, 256]
  ↓
Fusion:
  Combine multi-scale features
  ↓
Output: Keypoint Heatmaps [18, 64, 48]
```

### 3. Try-On Generator (Diffusion)

```
Input:
  - Noisy Image: [3, 512, 384]
  - Timestep: scalar
  - Pose: [18, 512, 384]
  - Parsing: [15, 512, 384]
  - Garment Features: [512]

Process:
  1. Time Embedding (Sinusoidal)
  2. Condition Encoding (MLP)
  3. Input Concatenation [36, 512, 384]
  4. U-Net Encoder (with attention)
  5. Bottleneck (with self-attention)
  6. U-Net Decoder (skip connections)

Diffusion Sampling:
  x_T ~ N(0, I)
  for t = T to 1:
    x_{t-1} = denoise(x_t, t, conditions)

Output: Generated Image [3, 512, 384]
```

## Inference Pipeline

### Quality Modes

**Fast Mode**:
- Diffusion steps: 20
- No refinement
- Time: ~2-3 seconds (GPU)
- Use case: Real-time preview

**Balanced Mode** (Default):
- Diffusion steps: 35
- With refinement
- Time: ~5-7 seconds (GPU)
- Use case: General usage

**High Mode**:
- Diffusion steps: 50
- With refinement
- Time: ~10-15 seconds (GPU)
- Use case: Final production

### Optimization Techniques

1. **Model Optimization**:
   - FP16 precision (2x faster)
   - Model quantization
   - Operator fusion

2. **Caching**:
   - Person features cached per session
   - Garment features cached
   - Reduces redundant computation

3. **Batch Processing**:
   - Multiple garments on same person
   - Shared person processing
   - Efficient GPU utilization

## API Design

### REST Endpoints

**Design Principles**:
- RESTful conventions
- JSON request/response
- Base64 image encoding
- Comprehensive error handling

**Authentication** (Production):
```
Authorization: Bearer <token>
```

**Rate Limiting** (Production):
```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1234567890
```

### WebSocket Protocol

**Message Format**:
```json
{
  "type": "tryon|classify|pose|chat",
  "data": {
    "person_image": "base64...",
    "garment_image": "base64...",
    "options": {}
  }
}
```

**Response Format**:
```json
{
  "type": "result|error|processing",
  "data": {
    "result": "...",
    "metadata": {}
  }
}
```

## Scalability

### Horizontal Scaling

```
                     Load Balancer
                          │
        ┌─────────────────┼─────────────────┐
        │                 │                 │
    Server 1          Server 2          Server 3
    (GPU 1)           (GPU 2)           (GPU 3)
        │                 │                 │
        └─────────────────┼─────────────────┘
                          │
                   Shared Storage
                   (Model Checkpoints)
```

### Deployment Strategies

**Single Server**:
- For development/small scale
- CPU or single GPU
- Handles 10-50 concurrent users

**Multi-Server**:
- Load balancer (nginx/HAProxy)
- Multiple GPU servers
- Shared model storage (NFS/S3)
- Handles 100-1000+ concurrent users

**Containerization**:
```dockerfile
FROM pytorch/pytorch:2.0.0-cuda11.8-cudnn8-runtime
COPY models/ /app/models/
COPY src/ /app/src/
CMD ["python", "app.py", "--device", "cuda"]
```

**Kubernetes Deployment**:
- Auto-scaling based on load
- GPU node pools
- Health checks and monitoring

### Performance Considerations

**Bottlenecks**:
1. Diffusion synthesis (most expensive)
2. Image encoding/decoding
3. Memory for batch processing

**Optimizations**:
1. Model serving frameworks (TorchServe, TensorRT)
2. Asynchronous processing queues (Celery, RQ)
3. Result caching (Redis)
4. CDN for static assets

## Monitoring and Logging

**Metrics to Track**:
- Request latency (p50, p95, p99)
- GPU utilization
- Memory usage
- Error rates
- Model inference time

**Logging**:
- Structured JSON logging
- Log aggregation (ELK stack)
- Distributed tracing (Jaeger)

## Security

**Production Requirements**:
1. HTTPS only
2. API key authentication
3. Rate limiting per user
4. Input validation and sanitization
5. DDoS protection
6. Regular security audits

---

This architecture demonstrates a production-ready VTON system designed specifically for Eastern traditional clothing with complete local operation and scalability considerations.
