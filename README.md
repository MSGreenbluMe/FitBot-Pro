# FitBot - AI-powered Fitness Trainer Mailbot

An intelligent email automation system for fitness trainers that:
- Monitors incoming emails via Gmail API
- Generates personalized responses using Google Gemini AI
- Maintains natural response delays for authentic communication
- Manages client CRM database
- Automatically assigns training programs and meal plans

## Features

- **Email Monitoring**: Automatically polls Gmail for new messages
- **AI Response Generation**: Uses Gemini AI to generate trainer-style responses
- **Natural Delays**: Sends responses with realistic timing (2h - 3 days)
- **Client CRM**: Tracks client profiles, communication history, and programs
- **Program Matching**: Automatically recommends training/nutrition programs
- **Urgent Detection**: Prioritizes urgent messages and alerts the trainer

## Quick Start

### Prerequisites

- Python 3.10+
- Gmail account with API access
- Google Gemini API key

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd FitBot-Pro
```

2. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
venv\Scripts\activate  # Windows
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Set up configuration:
```bash
# Copy example environment file
cp .env.example .env

# Edit .env with your API keys
nano .env  # or use your preferred editor
```

5. Set up Gmail API credentials:
   - Go to [Google Cloud Console](https://console.cloud.google.com/)
   - Create a new project or select existing
   - Enable Gmail API
   - Create OAuth 2.0 credentials (Desktop application)
   - Download as `config/credentials.json`

6. Initialize the database:
```bash
python -m app.main --init-db
```

7. Test connections:
```bash
# Test Gmail connection (will prompt OAuth)
python -m app.main --test-gmail

# Test Gemini AI
python -m app.main --test-ai
```

8. Run the bot:
```bash
python -m app.main
```

## Configuration

Edit `config/config.yaml` to customize:

```yaml
trainer_personality:
  name: "YourName"
  tone: "friendly_professional"
  emoji_usage: "moderate"
  language: "sk"  # sk | cs | en

delay_rules:
  new_client:
    min_hours: 2
    max_hours: 6
  # ... more rules
```

## Project Structure

```
fitbot/
├── app/
│   ├── main.py                 # Entry point
│   ├── config.py               # Configuration
│   ├── models.py               # Database models
│   ├── database.py             # DB connection
│   ├── services/               # Core services
│   │   ├── gmail_service.py    # Gmail API
│   │   ├── ai_service.py       # Gemini AI
│   │   ├── email_monitor.py    # Email polling
│   │   ├── response_generator.py
│   │   ├── delay_scheduler.py
│   │   ├── email_sender.py
│   │   └── program_matcher.py
│   ├── utils/                  # Utilities
│   └── tasks/                  # Background tasks
├── config/
│   ├── config.yaml             # Main config
│   └── credentials.json        # Gmail OAuth (not in git)
├── data/
│   ├── programs/               # Training PDFs
│   └── database/               # SQLite DB
├── logs/                       # Log files
└── tests/                      # Test files
```

## Docker Deployment

```bash
# Build and run
docker-compose up -d

# View logs
docker-compose logs -f fitbot
```

## Environment Variables

| Variable | Description |
|----------|-------------|
| `GEMINI_API_KEY` | Google Gemini API key |
| `GMAIL_CREDENTIALS_PATH` | Path to Gmail OAuth credentials |
| `ENVIRONMENT` | `development` or `production` |
| `DB_PASSWORD` | Database password (if using PostgreSQL) |

## Usage

### Command Line Options

```bash
python -m app.main                  # Start the bot
python -m app.main --init-db        # Initialize database
python -m app.main --test-gmail     # Test Gmail connection
python -m app.main --test-ai        # Test Gemini AI
python -m app.main --status         # Show queue status
```

### Adding Training Programs

1. Place PDF files in `data/programs/`
2. Add program entries to database (via web UI or script)

## Development

### Running Tests

```bash
pytest tests/ -v
```

### Code Style

```bash
# Format code
black app/

# Check types
mypy app/
```

## License

MIT License - see LICENSE file for details.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## Support

For issues and feature requests, please open a GitHub issue.
