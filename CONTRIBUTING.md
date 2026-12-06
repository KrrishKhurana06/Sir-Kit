# Contributing to Sir-Kit

Thank you for your interest in contributing to Sir-Kit! This document outlines the guidelines for contributing to the project.

## Code of Conduct

By participating in this project, you agree to abide by our [Code of Conduct](CODE_OF_CONDUCT.md) (to be created).

## How to Contribute

### Reporting Bugs

1. Check if the bug has already been reported in [Issues](https://github.com/yourusername/Sir-Kit/issues).
2. If not, create a new issue with:
   - Clear, descriptive title
   - Steps to reproduce
   - Expected vs actual behavior
   - Environment details (OS, Python version, GPU, driver version)
   - Relevant logs or error messages

### Suggesting Features

1. Check existing [Issues](https://github.com/yourusername/Sir-Kit/issues) and [Discussions](https://github.com/yourusername/Sir-Kit/discussions).
2. Create a feature request with:
   - Clear description of the feature
   - Use cases and motivation
   - Potential implementation approach (if known)
   - Any relevant references

### Pull Requests

1. **Fork** the repository and create a feature branch:
   ```bash
   git checkout -b feat/your-feature-name
   ```

2. **Make changes** following the coding standards below.

3. **Run tests**:
   ```bash
   pytest tests/ -v
   ```

4. **Commit** using [Conventional Commits](https://www.conventionalcommits.org/):
   ```bash
   git commit -m "feat(voice): add wake word confirmation logic
   
   - Adjust VAD threshold from 0.5 to 0.6
   - Reduce false positives in noisy environments
   - Add configurable sensitivity parameter
   
   Refs: #42"
   ```

4. **Push** and create a Pull Request.

### Coding Standards

- **Language**: Python 3.12+
- **Formatter**: `ruff` (configured in `pyproject.toml`)
- **Type Hints**: Required for all public functions
- **Docstrings**: Google-style docstrings for public APIs
- **Tests**: Write tests for new functionality
- **Line Length**: 100 characters (enforced by ruff)

### Code Style

Run formatter before committing:
```bash
ruff format .
ruff check .
```

### Type Checking
```bash
mypy src/
```

### Testing

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=sirkit --cov-report=html
```

### Commit Message Format

We follow [Conventional Commits](https://www.conventionalcommits.org/):

```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

**Types:**
- `feat` — New feature
- `fix` — Bug fix
- `docs` — Documentation
- `style` — Formatting, no code change
- `refactor` — Code restructuring
- `test` — Adding tests
- `chore` — Maintenance
- `perf` — Performance improvement

**Scopes:** `voice`, `llm`, `memory`, `config`, `audio`, `windows`, `browser`, `ci`, `deps`, `docs`

**Examples:**
```
feat(voice): add wake word confirmation logic

- Adjust VAD threshold from 0.5 to 0.6
- Reduce false positives in noisy environments
- Add configurable sensitivity parameter

Refs: #42

---

fix(audio): fix microphone buffer underrun on low-latency devices

- Increase buffer size from 480 to 960 samples
- Add configurable block_size parameter

Fixes: #123
```

### Branching Strategy

- `main` — Stable, deployable code
- `feat/*` — New features
- `fix/*` — Bug fixes
- `docs/*` — Documentation updates
- `refactor/*` — Code refactoring
- `test/*` — Test additions

### Pull Request Process

1. Ensure all tests pass
2. Update documentation if needed
3. Update CHANGELOG.md (unreleased section)
4. Request review from maintainers
4. Address review feedback
5. Squash and merge (maintainer action)

## Development Setup

```bash
# Clone
git clone https://github.com/yourusername/Sir-Kit.git
cd Sir-Kit

# Create virtual environment
python -m venv .venv
.venv\Scripts\activate

# Install dependencies
pip install -e .[dev,ml]

# Install pre-commit hooks
pre-commit install
```

## Reporting Security Issues

Please report security vulnerabilities privately via email to security@sirkit.local (to be created) rather than opening a public issue.

---

Thank you for contributing to Sir-Kit! 🎉