# Informed Consent Attestation System

Transforming informed consent from "signature equals completion" to "passing the test means valid."

## Project Overview

Patients must answer 3 comprehension questions after reading an informed consent form, and passing all three constitutes valid informed consent. This system generates statistical reports identifying which clauses are most likely to be misunderstood by patients, helping the medical affairs department optimize consent form text.

Core Features:
- Informed Consent Parser Engine: Parses clause structure
- LLM Question Generator: Automatically generates comprehension test questions
- Attestation Flow: Verifies patient true understanding
- Web Interface: Streamlit patient/medical affairs department portals
- FastAPI Backend: API service
- Statistical Analysis Report: Misunderstanding clause rankings

## Tech Stack

- **Backend**: FastAPI + SQLAlchemy + SQLite
- **Frontend**: Streamlit
- **AI**: DeepSeek / Anthropic API (generating test questions and misunderstanding analysis)
- **Testing**: pytest

## Quick Start

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Initialize Database

```bash
python scripts/init_database.py
```

### Start Web Application

```bash
streamlit run app.py
```

### Start API Service

```bash
uvicorn api.main:app --reload
```

## Directory Structure

```
consent-attestation-portal/
├── app.py              # Streamlit main application
├── api/                # FastAPI backend
│   ├── main.py         # API entry point
│   ├── models.py       # Pydantic models
│   ├── database.py     # Database dependency
│   └── health.py       # Health check
├── src/                # Core modules
│   ├── consent_parser.py      # Informed consent parser engine
│   ├── question_generator.py   # LLM question generator
│   ├── attestation_engine.py   # Attestation engine
│   ├── database.py            # Data storage layer
│   ├── analytics.py          # Statistical analysis module
│   └── logging_config.py     # Logging configuration
├── cli/                # Command-line tools
│   ├── report_tool.py       # Consent attestation report tool
│   └── generate_tool.py     # Test question generation tool
├── data/               # Data directory
│   ├── *.txt           # Informed consent templates
│   └── pregenerated_questions.json  # Pre-generated test questions
├── templates/          # HTML templates
│   └── consent_viewer.html   # Patient view page
├── scripts/            # Scripts
│   ├── init_database.py     # Database initialization
│   └── cleanup.py           # Cleanup script
└── tests/              # Test directory
    ├── test_consent_parser.py
    ├── test_question_generator.py
    ├── test_attestation_engine.py
    ├── test_analytics.py
    └── test_patient_flow.py
```

## Usage Guide

### Patient Portal

1. Select consent form type (surgery/anesthesia/blood transfusion)
2. Read clause content (must scroll to bottom)
3. Answer test questions (3 per clause)
4. View attestation result

### Medical Affairs Department Portal

1. Enter password to access (default: `admin` / `admin123`)
2. View misunderstanding statistics report
3. Export CSV report
4. Regenerate test questions

## API Documentation

### Basic Information

- **Base URL**: `http://localhost:8000`
- **Authentication**: Medical affairs endpoints require HTTP Bearer authentication (password: `admin123`)

### Endpoint List

#### 1. Start Consent Flow
```
POST /consent/start
Body: {"patient_id": "P001", "patient_name": "张三", "template_name": "Surgery_consent_template.txt"}
Response: {"consent_id": 1, "status": "started"}
```

#### 2. Get Clauses
```
GET /consent/{consent_id}/template
Response: {"clauses": [{"id": 1, "title": "手术目的", "content": "..."}]}
```

#### 3. Verify Answers
```
POST /consent/{consent_id}/verify
Body: {"answers": [{"question_id": 1, "answer": "A"}, ...]}
Response: {"passed": true, "score": 9, "total": 9}
```

#### 4. Get Attestation Result
```
GET /consent/{consent_id}/result
Response: {"passed": true, "score": 9, "total": 9, "timestamp": "..."}
```

#### 5. Get Misunderstanding Statistics (auth required)
```
GET /stats/misunderstanding
Headers: Authorization: Bearer admin123
Response: {"misunderstandings": [{"clause_id": 1, "misunderstanding_rate": 0.33, "total_attempts": 100}]}
```

#### 6. Generate Text Report (auth required)
```
GET /stats/report
Headers: Authorization: Bearer admin123
Response: {"report": "Most misunderstood clauses:...\n"}
```

### Health Check
```
GET /health
Response: {"status": "healthy", "timestamp": "..."}
```

## CLI Tools

### Report Tool

```bash
# View misunderstanding statistics summary
python -m cli.report_tool --stats

# Export CSV report
python -m cli.report_tool --export-csv

# Export HTML report
python -m cli.report_tool --export-html
```

### Test Question Generation Tool

```bash
# Generate test questions
python -m cli.generate_tool --template Surgery_consent_template.txt --n 3

# Specify output file
python -m cli.generate_tool --template Surgery_consent_template.txt --n 3 --output data/questions.json
```

## Contributing

Issues and Pull Requests are welcome!

1. Fork this project
2. Create feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to branch (`git push origin feature/AmazingFeature`)
5. Create Pull Request

## License

This project is for research and learning purposes only.

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
