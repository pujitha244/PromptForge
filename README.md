# PromptForge

A robust workflow management system for AI prompt engineering with PostgreSQL backend.

## Features

- Workflow Management: Create, update, and execute AI prompt workflows
- Template System: Manage reusable prompt templates
- PostgreSQL Integration: Reliable data persistence with comprehensive error handling
- OpenAI Integration: Secure API integration with retry logic and error management
- Comprehensive Logging: Detailed logging for debugging and monitoring
- Type Safety: Full type hints support for better code reliability
- Error Handling: Centralized error management system

## Prerequisites

- Python 3.8+
- PostgreSQL 12+
- OpenAI API key

## Installation

1. Clone the repository:
```bash
git clone https://github.com/yourusername/prompt-forge.git
cd prompt-forge
```

2. Create and activate a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Set up PostgreSQL:
- Install PostgreSQL if not already installed
- Create a database named 'promptforge':
```sql
CREATE DATABASE promptforge;
```

5. Configure environment variables:
Create a `.env` file in the project root with:
```env
DB_USER=postgres
DB_PASSWORD=your_password
DB_HOST=localhost
DB_PORT=5432
DB_NAME=promptforge
OPENAI_API_KEY=your_openai_api_key
TEMPLATES_DIR=templates
LOG_LEVEL=INFO
```

6. Initialize the database:
```bash
alembic upgrade head
```

## Project Structure

```
prompt-forge/
├── alembic/              # Database migrations
├── templates/            # Prompt templates
├── config.py            # Configuration management
├── database.py          # Database models and operations
├── error_handler.py     # Centralized error handling
├── openai_manager.py    # OpenAI API integration
├── workflow_engine.py   # Workflow execution engine
├── requirements.txt     # Project dependencies
└── README.md           # Project documentation
```

## Error Handling

The project implements a comprehensive error handling system:

- `PromptForgeError`: Base exception class
- `ConfigurationError`: Configuration-related errors
- `DatabaseError`: Database operation errors
- `WorkflowError`: Workflow execution errors
- `TemplateError`: Template management errors
- `OpenAIServiceError`: OpenAI API interaction errors
- `ValidationError`: Input validation errors

## Database Models

### Workflow
- `id`: Unique identifier
- `name`: Workflow name
- `description`: Optional description
- `nodes`: JSON array of workflow nodes
- `created_at`: Creation timestamp
- `updated_at`: Last update timestamp

### Template
- `id`: Unique identifier
- `name`: Template name
- `description`: Optional description
- `content`: JSON content
- `created_at`: Creation timestamp
- `updated_at`: Last update timestamp

## Development

1. Install development dependencies:
```bash
pip install -r requirements.txt
```

2. Run tests:
```bash
pytest
```

3. Type checking:
```bash
mypy .
```

4. Code formatting:
```bash
black .
isort .
```

5. Linting:
```bash
flake8
```

## Troubleshooting

### Database Connection Issues

1. Verify PostgreSQL is running:
```bash
pg_isready -h localhost -p 5432
```

2. Check credentials in `.env` file
3. Ensure database exists:
```sql
SELECT datname FROM pg_database WHERE datname = 'promptforge';
```

### OpenAI API Issues

1. Verify API key in `.env` file
2. Check API rate limits
3. Review error logs for specific error codes

## Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.