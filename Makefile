.PHONY: help proto clean install dev test lint format check all

# Default target
help:
	@echo "Cabula - Modern Backup System"
	@echo ""
	@echo "Available targets:"
	@echo "  proto      - Compile Protocol Buffer definitions"
	@echo "  install    - Install package and dependencies"
	@echo "  dev        - Install package in development mode with dev dependencies"
	@echo "  test       - Run test suite"
	@echo "  lint       - Run linters (ruff, mypy)"
	@echo "  format     - Format code with black"
	@echo "  check      - Run linters and tests"
	@echo "  clean      - Clean build artifacts"
	@echo "  all        - Clean, compile proto, install, and test"

# Compile Protocol Buffer definitions
proto:
	@echo "Compiling Protocol Buffer definitions..."
	@mkdir -p cabula/proto
	python -m grpc_tools.protoc \
		-I proto \
		--python_out=cabula/proto \
		--grpc_python_out=cabula/proto \
		--pyi_out=cabula/proto \
		proto/cabula.proto
	@echo "Protocol Buffers compiled successfully"

# Install package
install:
	@echo "Installing cabula..."
	pip install -e .

# Install in development mode
dev:
	@echo "Installing cabula in development mode..."
	pip install -e ".[dev]"

# Install with cloud support
cloud:
	@echo "Installing cabula with cloud support..."
	pip install -e ".[cloud]"

# Install all optional dependencies
all-deps:
	@echo "Installing cabula with all dependencies..."
	pip install -e ".[all]"

# Run tests
test:
	@echo "Running tests..."
	pytest tests/ -v --cov=cabula --cov-report=term-missing

# Run tests with coverage report
test-cov:
	@echo "Running tests with coverage..."
	pytest tests/ -v --cov=cabula --cov-report=html --cov-report=term
	@echo "Coverage report generated in htmlcov/index.html"

# Run linters
lint:
	@echo "Running linters..."
	@echo "Running ruff..."
	ruff check cabula/
	@echo "Running mypy..."
	mypy cabula/

# Format code
format:
	@echo "Formatting code with black..."
	black cabula/ tests/
	@echo "Sorting imports with ruff..."
	ruff check --fix --select I cabula/ tests/

# Run checks (lint + test)
check: lint test

# Clean build artifacts
clean:
	@echo "Cleaning build artifacts..."
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info
	rm -rf cabula.egg-info
	rm -rf .pytest_cache
	rm -rf .mypy_cache
	rm -rf .ruff_cache
	rm -rf htmlcov/
	rm -rf .coverage
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	@echo "Clean complete"

# Clean including proto generated files
clean-all: clean
	@echo "Cleaning proto generated files..."
	rm -rf cabula/proto/*_pb2.py
	rm -rf cabula/proto/*_pb2.pyi
	rm -rf cabula/proto/*_pb2_grpc.py

# Full build
all: clean proto dev test
	@echo "Build complete!"

# Run director
run-director:
	@echo "Starting Director..."
	python -m cabula.director.main

# Run storage daemon
run-storage:
	@echo "Starting Storage Daemon..."
	python -m cabula.storage.main

# Run file daemon
run-file:
	@echo "Starting File Daemon..."
	python -m cabula.file_daemon.main

# Run console
run-console:
	@echo "Starting Console..."
	python -m cabula.console.main

# Development setup
setup: dev proto
	@echo "Development environment ready!"
	@echo ""
	@echo "Next steps:"
	@echo "  1. Configure Director: config/director.yaml"
	@echo "  2. Run Director: make run-director"
	@echo "  3. Run Storage: make run-storage"
	@echo "  4. Run Client: make run-file"
	@echo "  5. Use Console: make run-console"

# Docker targets
docker-build:
	@echo "Building Docker images..."
	docker-compose -f docker/docker-compose.yml build

docker-up:
	@echo "Starting Docker containers..."
	docker-compose -f docker/docker-compose.yml up -d

docker-down:
	@echo "Stopping Docker containers..."
	docker-compose -f docker/docker-compose.yml down

docker-logs:
	docker-compose -f docker/docker-compose.yml logs -f
