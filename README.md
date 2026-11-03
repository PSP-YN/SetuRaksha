# SetuRaksha - Digital Identity Risk-Propagation Engine

A production-ready platform for monitoring and protecting digital identities across India's digital infrastructure. Built with Next.js, FastAPI, and Neo4j graph database.

## 🛡️ Features

- **Identity Dashboard**: Real-time identity score monitoring with risk assessment
- **Family Shield**: Guardian-based verification system for fraud protection
- **Security Scanner**: Multi-layered threat detection (dark web, credential breaches, SIM swap)
- **Identity Graph**: Visual representation of linked digital assets (Aadhaar, PAN, Bank, UPI, etc.)
- **Alert System**: Real-time notifications for suspicious activities
- **Risk Propagation**: Graph-based analysis of cross-network identity risks

## 🏗️ Architecture

### Frontend (Next.js 16)
- React 19 with modern hooks
- TailwindCSS 4 for styling
- Lucide React for icons
- Responsive design with mobile-first approach

### Backend (FastAPI)
- Python 3.10+
- Neo4j graph database for identity relationships
- PyTorch Geometric for ML-based risk detection
- Kafka for real-time event streaming

## 📦 Installation

### Prerequisites
- Node.js 18+
- Python 3.10+
- Neo4j 5.28+
- Kafka (optional, for streaming)

### Frontend Setup
```bash
cd /home/psp/projects/SetuRaksha
npm install
npm run dev
```

Frontend runs on: http://localhost:3000

### Backend Setup
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Environment Configuration
Create `.env` file in the root directory:
```env
# Neo4j Configuration
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_password

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
SECRET_KEY=your-secret-key

# Kafka Configuration (optional)
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
```

## 🚀 Running the Application

### Development Mode
```bash
# Terminal 1: Frontend
npm run dev

# Terminal 2: Backend
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Production Build
```bash
# Build frontend
npm run build
npm start

# Run backend with gunicorn
cd backend
gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker -b 0.0.0.0:8000
```

## 📊 Project Structure

```
SetuRaksha/
├── src/
│   ├── components/          # React components
│   │   ├── family-shield/   # Family Shield feature
│   │   ├── layout/          # Header, Sidebar
│   │   ├── shared/          # Shared components
│   │   └── ui/              # UI components
│   ├── data/                # Mock data
│   ├── pages/               # Next.js pages
│   └── styles/              # Global styles
├── backend/
│   ├── data_generator/      # Identity data generation
│   ├── graph_db/            # Neo4j client
│   ├── schema/              # Graph schema definitions
│   └── requirements.txt     # Python dependencies
├── public/                  # Static assets
└── package.json             # Node dependencies
```

## 🔐 Security Features

- **SIM Swap Detection**: Monitors for unauthorized SIM porting
- **UPI Fraud Protection**: Tracks UPI registration and transaction patterns
- **Aadhaar eKYC Monitoring**: Detects biometric lock bypass attempts
- **Credential Breach Detection**: Checks dark web and known breach databases
- **Cross-Network Risk Propagation**: Graph-based analysis of identity compromises

## 🧪 Testing

```bash
# Frontend tests
npm test

# Backend tests
cd backend
pytest
```

## 📝 API Documentation

Once the backend is running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Open a Pull Request

## 📄 License

MIT License - See LICENSE file for details

## 🙏 Acknowledgments

Built for the digital identity protection of Indian citizens.


## Project documentation

- [Contributing](CONTRIBUTING.md)
- [Code of Conduct](CODE_OF_CONDUCT.md)
- [Security policy](SECURITY.md)
- [Changelog](CHANGELOG.md)
