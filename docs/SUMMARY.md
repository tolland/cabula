# Cabula Design Phase - Executive Summary

## Project Overview

**Cabula** is a modern backup system inspired by Bacula, designed with cloud-native principles and modern technology stack. The goal is to create a robust, scalable backup solution that improves upon Bacula's proven architecture while adding modern features like deduplication, cloud storage, and efficient streaming protocols.

## Key Design Decisions

### 1. Transport Protocol: gRPC ✅

**Decision**: Use gRPC for all inter-daemon communication

**Rationale**:
- Native bidirectional streaming (perfect for file transfers)
- Efficient binary protocol (Protocol Buffers)
- Strong typing and code generation
- Industry-standard with excellent tooling
- Better performance than REST/WebSockets for our use case

**Details**: See [TRANSPORT_COMPARISON.md](TRANSPORT_COMPARISON.md)

### 2. Deduplication Strategy ✅

**Decision**: Content-addressable storage with chunk-level deduplication

**Approach**:
- Files split into chunks (fixed-size initially, CDC in Phase 3)
- Each chunk identified by SHA-256 hash
- Global deduplication across all clients and backups
- Reference counting for garbage collection

**Benefits**:
- 50-95% storage savings
- Faster incremental backups (only new chunks)
- Efficient cloud storage usage

### 3. Technology Stack ✅

**Core Technologies**:
- **Python 3.11+**: Modern features, excellent async support
- **gRPC**: Inter-daemon communication
- **SQLAlchemy**: Database ORM
- **PostgreSQL/SQLite**: Catalog storage
- **Typer + Rich**: Beautiful CLI
- **asyncio**: Async I/O throughout

**Why Python**:
- Rapid development
- Excellent cloud SDK support (boto3, Azure, GCS)
- Cross-platform compatibility
- Strong typing with type hints
- Mature ecosystem

### 4. Architecture Components ✅

#### Director Daemon
- **Role**: Central orchestration and catalog
- **Responsibilities**: Job scheduling, metadata cataloging, deduplication coordination
- **Database**: PostgreSQL (production) or SQLite (development)
- **Port**: 9101 (default)

#### Storage Daemon
- **Role**: Physical chunk storage
- **Responsibilities**: Chunk management, backend abstraction, verification
- **Backends**: Filesystem, S3, Azure, GCS
- **Port**: 9103 (default)

#### File Daemon (Client)
- **Role**: Filesystem scanning and data transfer
- **Responsibilities**: File scanning, chunking, upload/download
- **Platform**: Linux, Windows, macOS
- **Port**: 9102 (default)

#### Console
- **Role**: Administrative CLI
- **Responsibilities**: Job management, monitoring, restoration
- **Modes**: Interactive and batch
- **Interface**: gRPC client

## Design Highlights

### Deduplication Architecture

```
File → Chunks → SHA-256 Hashes → Storage
         ↓
    Hash Lookup (Director)
         ↓
    Only New Chunks → Storage Daemon
```

**Efficiency**:
- Average deduplication ratio: 50-95%
- Incremental backup speed: 10-100x faster
- Storage cost reduction: 50-95%

### Backup Job Flow

```
1. Director schedules job
2. Director → File Daemon: Start backup
3. File Daemon scans filesystem
4. File Daemon computes chunk hashes
5. File Daemon → Director: "Which chunks needed?"
6. Director responds with needed chunks
7. File Daemon → Storage Daemon: Upload chunks
8. Storage Daemon stores and deduplicates
9. File Daemon → Director: Job metadata
10. Director catalogs backup
```

### Storage Backend Architecture

```
                Storage Daemon
                      ↓
            Storage Backend Interface
                   ↙  ↓  ↘
         Filesystem  S3  Azure/GCS
              ↓      ↓      ↓
           Content-Addressable Storage
              chunks/ab/cd/abcd1234...
```

### Compression Strategy

- **Per-chunk compression**: Zstandard (default)
- **Auto-detection**: Skip already-compressed data
- **Configurable levels**: 1 (fast) to 22 (maximum)
- **Phase 2**: Basic zstd
- **Phase 3**: LZ4 for speed-critical

## Implementation Phases

### Phase 1: Design ✅ COMPLETE
- All architecture documents
- Protocol definitions
- Project structure
- Configuration templates

### Phase 2: MVP (Next)
**Duration**: 4-6 weeks
**Goal**: Working backup and restore

**Key Deliverables**:
- Basic Director with SQLite
- Filesystem storage backend
- File Daemon with fixed-size chunks
- CLI console
- End-to-end backup/restore

### Phase 3: Enhanced Features
**Duration**: 6-8 weeks
**Goal**: Production-ready features

**Key Deliverables**:
- FastCDC (variable chunking)
- Incremental/differential backups
- PostgreSQL support
- Compression
- Enhanced CLI with interactive mode

### Phase 4: Cloud & Scale
**Duration**: 6-8 weeks
**Goal**: Cloud storage and enterprise features

**Key Deliverables**:
- S3/Azure/GCS backends
- TLS/mTLS security
- High availability
- Monitoring and metrics

### Phase 5: Production Ready
**Duration**: 4-6 weeks
**Goal**: v1.0 release

**Key Deliverables**:
- Comprehensive testing
- Documentation
- Installation packages
- Bacula migration tools
- Web UI (optional)

## Technical Specifications

### Protocol Buffers

Defined in `proto/cabula.proto`:
- ConsoleService (Console ↔ Director)
- FileService (Director ↔ File Daemon)
- ChunkTransferService (File Daemon ↔ Storage)
- StorageService (Director ↔ Storage)

### Database Schema

**Core Tables**:
- `clients` - File daemons
- `storage_daemons` - Storage daemons
- `storage_pools` - Storage pools
- `jobs` - Backup jobs
- `files` - Files in backups
- `chunks` - Unique chunks (dedup)
- `file_chunks` - File-to-chunk mapping
- `schedules` - Backup schedules

### Configuration Format

**YAML-based** with environment variable support:
- `director.yaml` - Director configuration
- `storage.yaml` - Storage daemon configuration
- `file_daemon.yaml` - Client configuration
- `console.yaml` - CLI configuration

## Performance Targets

### Phase 2 MVP
- Backup speed: 100-500 MB/s (local)
- Restore speed: 100-500 MB/s (local)
- Deduplication ratio: 50%+ (typical)
- Database performance: 1000+ files/second cataloging

### Phase 4 Production
- Backup speed: 1-5 GB/s (cloud, optimized)
- Restore speed: 1-5 GB/s (cloud, optimized)
- Deduplication ratio: 70-95% (with CDC)
- Scalability: Millions of files, petabytes of data
- Concurrent jobs: 100+ simultaneous backups

## Comparison with Bacula

| Feature | Bacula | Cabula | Advantage |
|---------|--------|--------|-----------|
| Architecture | 3 daemons | 3 daemons | Same proven model |
| Protocol | bsock (custom) | gRPC | Standard, better tooling |
| Storage | Volumes | Content-addressable | Deduplication |
| Deduplication | No | Yes (chunk-level) | 50-95% space savings |
| Cloud | Limited | Native (S3/Azure/GCS) | Modern cloud-first |
| Language | C | Python 3.11+ | Faster development |
| Config | Custom | YAML | More standard |
| API | bconsole only | gRPC + REST (future) | Better integration |
| Web UI | Third-party | Built-in (planned) | Better UX |

## Risk Mitigation

### Technical Risks

**Risk**: Python performance
**Mitigation**: Async I/O, thread pools for CPU-bound, profiling

**Risk**: Database scalability
**Mitigation**: PostgreSQL, proper indexing, query optimization

**Risk**: Network reliability
**Mitigation**: Retry logic, resume capabilities, chunked transfers

**Risk**: Data corruption
**Mitigation**: SHA-256 verification, checksums, integrity checks

### Operational Risks

**Risk**: Bacula migration complexity
**Mitigation**: Dedicated migration tools, thorough testing, documentation

**Risk**: Cloud costs
**Mitigation**: Storage class optimization, lifecycle policies, cost monitoring

**Risk**: Learning curve
**Mitigation**: Comprehensive documentation, examples, tutorials

## Success Metrics

### Phase 2 (MVP)
- ✅ Successful backup of 10,000 files
- ✅ Successful restore with 100% accuracy
- ✅ Deduplication working (measurable space savings)
- ✅ No data loss or corruption in testing

### Phase 5 (v1.0)
- ✅ 1M+ files backed up successfully
- ✅ 99.99%+ restore accuracy
- ✅ 50%+ average deduplication ratio
- ✅ <1% error rate in production
- ✅ Documentation coverage: 100%
- ✅ Test coverage: >80%

## Next Steps

### Immediate (Week 2)
1. Set up development environment
2. Compile Protocol Buffers
3. Implement basic database schema
4. Create skeleton daemons

### Short-term (Weeks 3-7)
1. Implement core Director functionality
2. Build filesystem storage backend
3. Create file scanner and chunker
4. Develop basic CLI
5. Integration testing

### Medium-term (Weeks 8-15)
1. Add advanced features (CDC, compression)
2. Implement PostgreSQL backend
3. Build enhanced CLI
4. Performance optimization

## Documentation Inventory

1. ✅ **ARCHITECTURE.md** - System overview and design principles
2. ✅ **DIRECTOR_DESIGN.md** - Director daemon specification
3. ✅ **STORAGE_DESIGN.md** - Storage daemon specification
4. ✅ **FILE_DAEMON_DESIGN.md** - File daemon specification
5. ✅ **CONSOLE_DESIGN.md** - CLI console specification
6. ✅ **TRANSPORT_COMPARISON.md** - Protocol evaluation
7. ✅ **ROADMAP.md** - Development timeline
8. ✅ **proto/cabula.proto** - gRPC service definitions
9. ✅ **pyproject.toml** - Python project configuration
10. ✅ **Makefile** - Build automation
11. ✅ **config/*.yaml.example** - Configuration examples

## Conclusion

Phase 1 (Design) is **complete** with comprehensive documentation, architecture, and technical specifications. The design provides a solid foundation for implementation with:

- Clear component responsibilities
- Well-defined interfaces (gRPC)
- Scalable architecture
- Modern technology stack
- Realistic roadmap

**Ready to proceed to Phase 2: MVP Prototype**

---

**Phase 1 Status**: ✅ COMPLETE
**Next Phase**: Phase 2 - MVP Prototype
**Target Start**: Immediate
**Estimated Completion**: 4-6 weeks
