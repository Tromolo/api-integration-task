# Actors Integration API

REST API service that transforms SOAP XML payloads with actor data into JSON messages for ActiveMQ queue processing, with CSV file generation.      

### Data Flow
1. **Input**: SOAP XML with actor data (see `Input_payload.xml`)
2. **Processing**: Flask API validates and transforms to JSON
3. **Queue**: Sends to ActiveMQ (see `Output_file_AMQ.json`)
4. **Output**: Listener generates CSV files (see `Output_file.csv`)

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- Python 3.11+

### Running with Docker

```bash
# Start all services
docker-compose up -d

# Rebuild after code changes (preserves WSO2)
./rebuild_docker.sh
```

### Running locally

```bash
# Install dependencies
pip install -r requirements.txt

# Edit .env with your settings

# Run Flask API
python -m src.flask_app.app

# Run Listener (separate terminal)
python -m src.listener.main
```

## 📝 API Usage

### Calling via WSO2 API Manager

```bash
# 1. Get OAuth2 access token from WSO2
# Login to WSO2 Developer Portal: https://localhost:9443/devportal
# Create an application and subscribe to the API
# Generate access token

# 2. Call API through WSO2 Gateway
curl -X POST http://localhost:8280/v1/1.0.0/actors \
  -H "Authorization: Bearer YOUR_OAUTH2_TOKEN" \
  -H "Content-Type: application/xml" \
  -d @Input_payload.xml

# Response: 202 Accepted
# {
#   "status": "queued",
#   "queue": "actors.queue",
#   "queued_at": "2025-11-07T20:17:41.224514",
#   "payload": { ... }
# }
```

**WSO2 Configuration:**
- **API Context**: `/v1`
- **API Version**: `1.0.0`
- **Resource**: `/actors`
- **Backend Endpoint**: `http://flask-api:8000/v1`
- **Security**: OAuth2

See `Input_payload.xml` for complete example with multiple actors.

### Health Check

```bash
# Direct Flask API
curl http://localhost:8000/health
```

## 🔧 Configuration

Environment variables (`.env`):

```env
# Flask
FLASK_ENV=development
FLASK_DEBUG=1
LOG_LEVEL=INFO

# ActiveMQ
ACTIVEMQ_HOST=localhost
ACTIVEMQ_PORT=61613
ACTIVEMQ_USERNAME=admin
ACTIVEMQ_PASSWORD=admin
ACTIVEMQ_QUEUE_NAME=actors.queue

# Output
OUTPUT_DIRECTORY=./output

# Auth
AUTH_ENABLED=true
WSO2_ACCESS_TOKEN="XXX"
```

## 📊 Data Transformation

### XML → JSON
- Phone numbers: `+` prefix stripped, stored as numeric string
- Dates: Validated as YYYY-MM-DD format, kept as string
- Booleans: Converted from string to boolean type
- City names: Converted to title case in CSV

### JSON → CSV
- Phone numbers: `+` prefix added back
- `streetName2`: Duplicates `streetName`
- First column: Always "list"
- No headers written

## 🛡️ Resilience Features

### Circuit Breaker
- Opens after 5 consecutive failures
- Resets after 60 seconds
- Prevents cascade failures to ActiveMQ

### Retry Logic
- 3 retry attempts with exponential backoff
- Handles transient network failures

### Singleton Pattern
- Thread-safe queue publisher
- Single connection pool to ActiveMQ

## 📁 Project Structure

```
├── src/
│   ├── flask_app/         # REST API
│   │   ├── app.py         # Flask application
│   │   ├── routes.py      # API endpoints
│   │   ├── xml_mapper.py  # XML to JSON transformation
│   │   ├── queue_publisher.py  # ActiveMQ publisher
│   │   ├── resilience.py # Circuit breaker
│   │   └── schemas.py    # Pydantic models
│   └── listener/          # Queue listener
│       ├── main.py        # Listener entry point
│       └── consumer.py    # CSV generator
├── tests/                 # Test suite
├── docker-compose.yml     # Container orchestration
├── rebuild_docker.sh      # Development helper
└── output/               # Generated CSV files
```

## 🔍 Monitoring

### Logs
- Correlation IDs track requests across services
- Structured logging with levels (INFO, WARNING, ERROR)
- Performance metrics (request duration)

### Service URLs

**ActiveMQ:**
- Admin Console: `http://localhost:8161` (admin/admin)
- STOMP Port: `61613`

**WSO2 API Manager:**
- Publisher Portal: `https://localhost:9443/publisher` (admin/admin)
- Developer Portal: `https://localhost:9443/devportal` (admin/admin)
- Gateway: `http://localhost:8280`