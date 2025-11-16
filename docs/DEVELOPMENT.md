# TimeFlow Development Guide

## Getting Started

### Prerequisites
- Docker & Docker Compose
- Python 3.10+
- Node.js 18+
- Kubernetes cluster (for production)
- NVIDIA GPU (for model training)

### Local Development Setup

1. **Clone the repository**
```bash
git clone https://github.com/your-org/timeflow.git
cd timeflow
```

2. **Start infrastructure services**
```bash
docker-compose up -d kafka zookeeper redis timescaledb
```

3. **Start backend services**
```bash
# Data Ingestion
cd services/data-ingestion
pip install -r requirements.txt
python main.py

# Prediction Engine
cd services/prediction-engine
pip install -r requirements.txt
python main.py

# API Gateway
cd services/api-gateway
pip install -r requirements.txt
python main.py

# Alert Service
cd services/alert-service
pip install -r requirements.txt
python main.py
```

4. **Start frontend**
```bash
cd frontend
npm install
npm start
```

Access the dashboard at `http://localhost:3000`

## Project Structure
```
timeflow/
├── services/           # Microservices
├── models/             # AI/ML models
├── frontend/           # React dashboard
├── sdk/                # Client SDKs
├── infrastructure/     # K8s, monitoring
├── tests/              # Test suites
└── docs/               # Documentation
```

## Development Workflow

### Making Changes
1. Create a feature branch
2. Make your changes
3. Write tests
4. Run tests locally
5. Submit pull request

### Running Tests
```bash
# Backend tests
pytest tests/

# Frontend tests
cd frontend && npm test

# Integration tests
pytest tests/integration/
```

### Code Style
- Python: Follow PEP 8, use `black` formatter
- TypeScript: Follow project ESLint config
- Commit messages: Use conventional commits format

### Model Development
```bash
cd models/traffic
python train.py --config config.yaml
```

See `models/README.md` for details on model training.

## Deployment

### Local (Docker Compose)
```bash
docker-compose up
```

### Kubernetes
```bash
kubectl apply -f infrastructure/kubernetes/
```

### CI/CD
GitHub Actions automatically:
- Runs tests on PRs
- Builds Docker images on merge
- Deploys to staging/production

## Monitoring & Debugging

### Logs
```bash
# Service logs
kubectl logs -f deployment/api-gateway

# All services
kubectl logs -l app=timeflow --tail=100
```

### Metrics
- Prometheus: `http://localhost:9090`
- Grafana: `http://localhost:3001`

### Performance Profiling
```bash
# Python services
python -m cProfile -o profile.stats main.py
```

## Common Issues

### Kafka connection errors
Check that Zookeeper is running first.

### GPU not detected
Ensure NVIDIA drivers and CUDA toolkit are installed.

### WebSocket disconnections
Check Redis connection and API Gateway logs.

## Resources
- [API Documentation](API.md)
- [Architecture Overview](ARCHITECTURE.md)
- [Contributing Guidelines](CONTRIBUTING.md)
