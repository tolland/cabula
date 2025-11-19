# Cabula - Modern Backup System

A modern, Bacula-inspired backup system with deduplication, cloud storage support, and efficient streaming protocols.

## Overview

Cabula is a distributed backup system designed with modern cloud-native principles. Like Bacula, it consists of three main daemons plus a CLI console, but built with:
- Modern Python 3.11+
- gRPC for efficient communication
- Content-addressable storage with deduplication
- Multi-cloud support (S3, Azure, GCS)
- Clean, maintainable architecture

## Architecture

### Components

1. **Director Daemon** - Central orchestration and catalog management
2. **Storage Daemon** - Physical storage with deduplication
3. **File Daemon** - Client-side file scanning and streaming
4. **Console** - CLI administrative interface

### Key Features

- **Deduplication**: Content-addressable storage with chunk-level deduplication
- **Multi-Cloud**: Support for local filesystem, AWS S3, Azure Blob, Google Cloud Storage
- **Efficient Streaming**: gRPC-based streaming for fast file transfers
- **Cross-Platform**: Linux, Windows, macOS support
- **Scalable**: Designed for large-scale deployments
- **Modern Stack**: Python 3.11+, SQLAlchemy, gRPC, asyncio

## Documentation

- [Architecture Overview](docs/ARCHITECTURE.md) - High-level system design
- [Director Design](docs/DIRECTOR_DESIGN.md) - Director daemon details
- [Storage Design](docs/STORAGE_DESIGN.md) - Storage daemon details
- [File Daemon Design](docs/FILE_DAEMON_DESIGN.md) - Client daemon details
- [Console Design](docs/CONSOLE_DESIGN.md) - CLI interface details
- [Transport Comparison](docs/TRANSPORT_COMPARISON.md) - Why gRPC?
- [Development Roadmap](docs/ROADMAP.md) - Project timeline and milestones

## Project Structure

```
cabula/
├── docs/                   # Documentation
├── proto/                  # Protocol Buffer definitions
├── cabula/                 # Main Python package
│   ├── director/          # Director daemon
│   ├── storage/           # Storage daemon
│   ├── file_daemon/       # File daemon (client)
│   ├── console/           # CLI console
│   ├── common/            # Shared utilities
│   └── proto/             # Generated protobuf code
├── tests/                 # Test suite
├── scripts/               # Utility scripts
├── config/                # Example configurations
└── docker/                # Docker configurations
```

## Development Phases

### Phase 1: Design & Planning ✅ (Current)
- [x] Architecture design
- [x] Transport evaluation (gRPC selected)
- [x] Component design documents
- [x] Protocol definitions

### Phase 2: MVP Prototype (Next)
- [ ] Project structure setup
- [ ] gRPC protocol implementation
- [ ] Basic Director with SQLite
- [ ] Basic File Daemon
- [ ] Basic Storage Daemon (filesystem only)
- [ ] Simple CLI console
- [ ] Fixed-size chunking
- [ ] End-to-end backup and restore

### Phase 3: Enhanced Features
- [ ] Variable-size chunking (FastCDC)
- [ ] PostgreSQL support
- [ ] Compression (zstd)
- [ ] Incremental/differential backups
- [ ] Parallel transfers
- [ ] Enhanced monitoring

### Phase 4: Cloud & Scale
- [ ] S3 backend
- [ ] Azure backend
- [ ] GCS backend
- [ ] TLS/mTLS security
- [ ] Performance optimization
- [ ] Metrics and monitoring

### Phase 5: Production Ready
- [ ] Comprehensive testing
- [ ] Installation packages
- [ ] Migration tools from Bacula
- [ ] Documentation
- [ ] Web UI (optional)

## Quick Start (Future)

### Installation
```bash
# Install from PyPI
pip install cabula

# Or from source
git clone https://github.com/yourusername/cabula.git
cd cabula
pip install -e .
```

### Basic Setup
```bash
# Start Director
cabula-director -c /etc/cabula/director.yaml

# Start Storage Daemon
cabula-storage -c /etc/cabula/storage.yaml

# Start File Daemon on client
cabula-file -c /etc/cabula/client.yaml

# Use Console
cabula-console
```

## Technology Stack

### Core
- **Python 3.11+** - Modern Python features
- **gRPC** - Inter-daemon communication
- **Protocol Buffers** - Message serialization

### Director
- **SQLAlchemy** - Database ORM
- **PostgreSQL/SQLite** - Catalog storage
- **Alembic** - Database migrations

### Storage
- **boto3** - AWS S3
- **azure-storage-blob** - Azure
- **google-cloud-storage** - GCS
- **zstandard** - Compression

### File Daemon
- **aiofiles** - Async file I/O
- **fastcdc** - Content-defined chunking (Phase 3)

### Console
- **Typer** - CLI framework
- **Rich** - Beautiful terminal output
- **prompt_toolkit** - Interactive mode

## Design Decisions

### Why gRPC?
- Native bidirectional streaming
- Efficient binary protocol
- Strong typing with Protocol Buffers
- Industry standard for microservices
- See [TRANSPORT_COMPARISON.md](TRANSPORT_COMPARISON.md) for details

### Why Deduplication?
- Massive storage savings (50-95%)
- Faster incremental backups
- Efficient use of cloud storage
- Better than traditional full/incremental approach

### Why Python 3.11+?
- Modern async/await support
- Excellent libraries for storage backends
- Cross-platform compatibility
- Rapid development
- Type hints for better code quality

## Comparison with Bacula

| Feature              | Bacula          | Cabula                    |
|----------------------|-----------------|---------------------------|
| Architecture         | 3 daemons       | 3 daemons (same model)    |
| Protocol             | bsock (custom)  | gRPC (standard)           |
| Storage              | Volumes         | Content-addressable       |
| Deduplication        | No              | Yes (chunk-level)         |
| Cloud Support        | Limited         | Native (S3, Azure, GCS)   |
| Language             | C               | Python 3.11+              |
| Database             | MySQL/PostgreSQL| PostgreSQL/SQLite         |
| Configuration        | Custom format   | YAML                      |
| API                  | bconsole only   | gRPC + CLI                |
| Web UI               | Third-party     | Future (built-in)         |

## Contributing

This project is in active development. See individual design documents for implementation details.

## License

TBD

## Contact

TBD

---

**Status**: Phase 1 (Design) - Complete ✅
**Next**: Phase 2 (MVP Prototype)
