# Contributing to AI Agents Service

## Development Setup

1. **Clone and setup**
   ```bash
   git clone <repository-url>
   cd apps/ai-agents
   python -m venv venv
   source venv/bin/activate
   pip install -e .
   ```

2. **Environment**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

3. **Database**
   ```bash
   docker-compose up -d postgres
   alembic upgrade head
   ```

## Development Workflow

### Code Quality

- **Linting:** `ruff check src/ tests/`
- **Formatting:** `ruff format src/ tests/`
- **Type checking:** `mypy src/`
- **Tests:** `pytest tests/ -v --cov=src`

### Before Committing

```bash
ruff format src/ tests/
ruff check src/ tests/ --fix
mypy src/
pytest tests/ -v
```

## Project Structure

```
src/
├── api/          # FastAPI endpoints
├── agents/       # LangGraph workflows
├── core/         # Config, logging, metrics
├── models/       # Domain & database models
├── services/     # Business logic
├── infrastructure/ # Repositories, external services
└── utils/        # Helpers
```

## Pull Requests

1. Create feature branch: `git checkout -b feature/name`
2. Make changes with tests
3. Run quality checks
4. Commit: `git commit -m "feat: description"`
5. Push and create PR

## Commit Convention

- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation
- `style:` Formatting
- `refactor:` Code restructuring
- `test:` Tests
- `chore:` Maintenance

## Questions?

See docs/ folder or open an issue.
