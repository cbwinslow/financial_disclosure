# Contributing to GovAnalysis

Welcome! This project aims to make congressional financial data accessible to everyone. We welcome contributions.

## Getting Started

1. **Fork the repository**
2. **Clone your fork**
3. **Install dependencies**: `poetry install`
4. **Create a branch**: `git checkout -b feature/my-feature`

## Development Workflow

### Code Style
- Follow existing code patterns in the project
- Use type hints (Python 3.11+)
- Maximum line length: 100 characters
- Run linting: `ruff check .`
- Format code: `black .`

### Testing
- Write tests for new features
- Run tests: `pytest`
- Run with coverage: `pytest --cov=gov_analysis`

### Commit Messages
- Use clear, descriptive commit messages
- Reference issues when applicable

## Project Structure

See `AGENT_GUIDE.md` for detailed project structure.

## Adding New Features

### New Data Source
1. Add API client in `gov_analysis/mcp/`
2. Add model in `gov_analysis/models/`
3. Add ingestion service in `gov_analysis/ingestion/`
4. Add CLI command in `gov_analysis/cli.py`

### New Interface
- CLI: Add to `gov_analysis/cli.py`
- TUI: Modify `gov_analysis/interface/tui.py`
- GUI: Modify `gov_analysis/interface/gui.py`

## Common Commands

```bash
# Install
poetry install

# Run CLI
python -m gov_analysis.main cli

# Run tests
pytest

# Lint
ruff check .
```

## Questions?

Open an issue for:
- Bug reports
- Feature requests
- General questions

---
*Last Updated: March 2026*
