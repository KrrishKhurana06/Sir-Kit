# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

### Added
- Initial project structure with `src/sirkit` package
- Configuration system with Pydantic + YAML
- Voice pipeline: VAD (Silero), Wake Word (openWakeWord), ASR (faster-whisper), TTS (Piper)
- Conversation orchestrator with state machine
- Mock LLM for pipeline testing
- SQLite + ChromaDB memory system design
- Comprehensive configuration system (Pydantic + YAML)

### Changed
- N/A

### Fixed
- N/A

### Security
- `.gitignore` configured to exclude models, credentials, caches, and virtual environments

---

## [0.1.0] - 2026-12-07

### Added
- Initial project structure
- Configuration system with Pydantic + YAML
- Core voice pipeline components
- LLM interface abstraction
- Conversation orchestrator with state machine
- SQLite + ChromaDB memory architecture
- Configuration system with Pydantic + YAML
- Project documentation (Phase 0-2 reports)

---

## Versioning

This project follows [Semantic Versioning](https://semver.org/).

- **MAJOR** version for incompatible API changes
- **MINOR** version for backward-compatible functionality
- **PATCH** version for backward-compatible bug fixes