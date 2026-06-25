
# AI-Powered Transaction Processing Pipeline

A robust, asynchronous backend system that ingests dirty financial CSV data, cleans it using Pandas, detects anomalies, and leverages an LLM (Google Gemini) to categorize transactions and generate executive spending narratives.

## Tech Stack
- **API Framework:** FastAPI (Async, high-performance)
- **Database:** PostgreSQL (Relational data integrity)
- **Task Queue:** Celery + Redis (Distributed background processing)
- **Data Processing:** Pandas (Vectorized data cleaning)
- **AI/LLM:** Google Gemini 2.0 Flash (Categorization and Narrative generation)
- **Containerization:** Docker and Docker Compose

## Architecture Diagram
![Architecture](architecture.png)

## Quick Start (Single Command Setup)
The entire system (API, Worker, DB, Redis) is fully containerized.

1. Ensure Docker Desktop is installed and running.
2. Clone this repository and navigate into the folder.
3. Copy the example environment file and add your Gemini API key:

cp .env.example .env

4. Edit ``.env`` and replace ``your_gemini_api_key_here`` with your actual key from [Google AI Studio](https://aistudio.google.com/app/apikey).
5. Start the system:

docker compose up -d --build

6. Access the interactive API documentation at: **http://localhost:8000/docs**

## API Endpoints and cURL Examples

### 1. Upload CSV
``````bash
curl -X 'POST' \
  'http://localhost:8000/jobs/upload' \
  -H 'accept: application/json' \
  -H 'Content-Type: multipart/form-data' \
  -F 'file=@transactions.csv;type=text/csv'

  3. Get Cleaned Results and Summary 

  curl -X 'GET' \
  'http://localhost:8000/jobs/{job_id}/results' \
  -H 'accept: application/json'

  4. List All Jobs

  curl -X 'GET' \
  'http://localhost:8000/jobs/?status=completed' \
  -H 'accept: application/json'