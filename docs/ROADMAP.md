# Cabula Development Roadmap

## Phase 1: Design & Planning ✅ COMPLETED

**Status**: Complete
**Duration**: Initial phase
**Goal**: Comprehensive system design and architecture

### Completed Items
- [x] Architecture design and component definition
- [x] Transport protocol evaluation (gRPC selected)
- [x] Director daemon design
- [x] Storage daemon design
- [x] File daemon design
- [x] Console CLI design
- [x] Protocol Buffer definitions
- [x] Project structure setup
- [x] Configuration templates
- [x] Documentation

### Deliverables
- ✅ ARCHITECTURE.md - High-level system design
- ✅ DIRECTOR_DESIGN.md - Director daemon specification
- ✅ STORAGE_DESIGN.md - Storage daemon specification
- ✅ FILE_DAEMON_DESIGN.md - File daemon specification
- ✅ CONSOLE_DESIGN.md - Console CLI specification
- ✅ TRANSPORT_COMPARISON.md - Transport protocol analysis
- ✅ proto/cabula.proto - gRPC service definitions
- ✅ pyproject.toml - Python project configuration
- ✅ Makefile - Build automation
- ✅ Example configurations for all components

---

## Phase 2: MVP Prototype

**Status**: Next
**Estimated Duration**: 4-6 weeks
**Goal**: Working end-to-end backup and restore

### Objectives
Create a minimal viable product that demonstrates core functionality:
- Backup files from one machine to local storage
- Restore files from backup
- Basic deduplication
- Simple CLI interface

### Tasks

#### 2.1 Project Setup
- [ ] Set up development environment
- [ ] Compile Protocol Buffers
- [ ] Create CI/CD pipeline
- [ ] Set up testing framework

#### 2.2 Director Implementation
- [ ] Database schema implementation (SQLAlchemy models)
- [ ] SQLite catalog backend
- [ ] Basic job scheduler
- [ ] gRPC service implementation
- [ ] Job state machine
- [ ] File metadata cataloging
- [ ] Chunk hash tracking

#### 2.3 Storage Daemon Implementation
- [ ] Filesystem storage backend
- [ ] Chunk storage manager
- [ ] Fixed-size chunking (1MB chunks)
- [ ] SHA-256 hashing
- [ ] gRPC service implementation
- [ ] Basic deduplication logic
- [ ] Chunk existence checking

#### 2.4 File Daemon Implementation
- [ ] Filesystem scanner
- [ ] Include/exclude pattern matching
- [ ] File metadata collection
- [ ] Fixed-size file chunking
- [ ] Chunk hash computation
- [ ] gRPC client for Director
- [ ] gRPC client for Storage
- [ ] Basic backup job execution
- [ ] Basic restore job execution

#### 2.5 Console Implementation
- [ ] gRPC client for Director
- [ ] Basic CLI commands (Typer)
  - [ ] job run
  - [ ] job list
  - [ ] job status
  - [ ] restore browse
  - [ ] restore run
  - [ ] status (director, clients, storage)
- [ ] Rich table output
- [ ] Error handling

#### 2.6 Integration & Testing
- [ ] End-to-end backup test
- [ ] End-to-end restore test
- [ ] Deduplication verification
- [ ] Multi-file backup test
- [ ] Unit tests for core components
- [ ] Integration tests

### Success Criteria
- ✅ Backup 1000 files from local filesystem
- ✅ Restore all files successfully
- ✅ Verify file integrity (checksums match)
- ✅ Demonstrate deduplication (duplicate files stored once)
- ✅ Basic CLI works for all operations
- ✅ No data loss or corruption

---

## Phase 3: Enhanced Features

**Status**: Future
**Estimated Duration**: 6-8 weeks
**Goal**: Production-ready features

### 3.1 Advanced Chunking
- [ ] Implement FastCDC (content-defined chunking)
- [ ] Variable-size chunks (256KB - 4MB)
- [ ] Better deduplication ratio
- [ ] Benchmark and tune parameters

### 3.2 Backup Levels
- [ ] Full backup implementation
- [ ] Incremental backup (changed files only)
- [ ] Differential backup (vs. last full)
- [ ] Parent job tracking
- [ ] Smart change detection (mtime + hash)

### 3.3 Compression
- [ ] Zstandard compression
- [ ] Per-chunk compression
- [ ] Compression level configuration
- [ ] Auto-detection of compressed data
- [ ] LZ4 support (fast compression)

### 3.4 Database
- [ ] PostgreSQL support
- [ ] Database migrations (Alembic)
- [ ] Connection pooling
- [ ] Async queries
- [ ] Performance optimization

### 3.5 Enhanced CLI
- [ ] Interactive mode (prompt_toolkit)
- [ ] Command auto-completion
- [ ] Job monitoring with progress bars
- [ ] Advanced filtering and search
- [ ] Multiple output formats (JSON, CSV, YAML)
- [ ] Restore wizard

### 3.6 Parallel Operations
- [ ] Concurrent file scanning
- [ ] Parallel chunk uploads
- [ ] Parallel chunk downloads
- [ ] Thread pool management
- [ ] Rate limiting

### 3.7 Retention & Pruning
- [ ] Retention policy enforcement
- [ ] Automatic backup pruning
- [ ] Garbage collection
- [ ] Orphaned chunk cleanup
- [ ] Storage reclamation

---

## Phase 4: Cloud & Scale

**Status**: Future
**Estimated Duration**: 6-8 weeks
**Goal**: Cloud storage and enterprise scalability

### 4.1 Cloud Storage Backends
- [ ] AWS S3 backend
  - [ ] Multipart uploads
  - [ ] Standard-IA storage class
  - [ ] Server-side encryption
- [ ] Azure Blob Storage backend
  - [ ] Cool/Archive tier support
  - [ ] Blob lifecycle management
- [ ] Google Cloud Storage backend
  - [ ] Nearline/Coldline support
  - [ ] Object versioning

### 4.2 Security
- [ ] TLS/mTLS implementation
- [ ] Certificate management
- [ ] Token-based authentication
- [ ] Role-based access control (RBAC)
- [ ] Audit logging
- [ ] Client-side encryption (optional)
- [ ] Key management integration

### 4.3 High Availability
- [ ] Director clustering (optional)
- [ ] Database replication
- [ ] Storage daemon load balancing
- [ ] Automatic failover
- [ ] Health checking

### 4.4 Performance
- [ ] Benchmark suite
- [ ] Performance profiling
- [ ] Memory optimization
- [ ] I/O optimization
- [ ] Network optimization
- [ ] Caching strategies

### 4.5 Monitoring
- [ ] Prometheus metrics
- [ ] Health check endpoints
- [ ] Job statistics
- [ ] Storage utilization tracking
- [ ] Performance metrics
- [ ] Alerting integration

---

## Phase 5: Production Ready

**Status**: Future
**Estimated Duration**: 4-6 weeks
**Goal**: Enterprise deployment readiness

### 5.1 Testing
- [ ] Comprehensive unit tests (>80% coverage)
- [ ] Integration tests
- [ ] Performance tests
- [ ] Stress tests
- [ ] Chaos engineering tests
- [ ] Security audits

### 5.2 Documentation
- [ ] User guide
- [ ] Administrator guide
- [ ] API documentation
- [ ] Deployment guide
- [ ] Troubleshooting guide
- [ ] Best practices
- [ ] Tutorial videos

### 5.3 Deployment
- [ ] Installation packages
  - [ ] DEB package (Debian/Ubuntu)
  - [ ] RPM package (RHEL/CentOS)
  - [ ] Homebrew formula (macOS)
  - [ ] Windows installer
- [ ] Docker images
- [ ] Kubernetes Helm charts
- [ ] Ansible playbooks
- [ ] Terraform modules

### 5.4 Migration Tools
- [ ] Bacula catalog import
- [ ] Bacula storage migration
- [ ] Data integrity verification
- [ ] Migration documentation

### 5.5 Web UI (Optional)
- [ ] React/Vue.js frontend
- [ ] gRPC-Web or REST API
- [ ] Dashboard
- [ ] Job management
- [ ] File browser
- [ ] Configuration editor
- [ ] Real-time monitoring

---

## Beyond v1.0

### Future Enhancements
- [ ] Backup verification and testing
- [ ] Synthetic full backups
- [ ] Multi-tenancy support
- [ ] Backup replication between sites
- [ ] Object storage deduplication
- [ ] Tape library support (if needed)
- [ ] Mobile app
- [ ] Backup analytics and insights
- [ ] Machine learning for optimization
- [ ] Plugin system for extensibility

---

## Timeline Overview

```
Phase 1: Design & Planning          [====] DONE (Week 1)
Phase 2: MVP Prototype              [----] Week 2-7
Phase 3: Enhanced Features          [----] Week 8-15
Phase 4: Cloud & Scale              [----] Week 16-23
Phase 5: Production Ready           [----] Week 24-29
v1.0 Release                        [----] Week 30
```

---

## Key Milestones

| Milestone | Target | Description |
|-----------|--------|-------------|
| Design Complete | ✅ Done | All design documents and architecture finalized |
| MVP Demo | Week 7 | Working backup/restore demo |
| Beta Release | Week 15 | Feature-complete beta for testing |
| Release Candidate | Week 24 | Production-ready RC |
| v1.0 Release | Week 30 | First stable release |

---

## Decision Points

### Open Questions to Address in Phase 2
1. **Chunk Size**: Confirm 1MB is optimal for MVP (can tune later)
2. **Database**: Start with SQLite, migrate to PostgreSQL in Phase 3
3. **Testing Strategy**: Define test coverage requirements
4. **CI/CD**: Choose GitHub Actions vs. other CI systems

### Open Questions for Phase 3+
1. **Web UI Framework**: React, Vue, or Svelte?
2. **Cloud Provider Priority**: AWS, Azure, or GCP first?
3. **Enterprise Features**: What features are P0 for enterprises?
4. **Bacula Compatibility**: Full compatibility or partial?

---

## Contributing

This is a living document. As development progresses:
- Mark completed items with ✅
- Update status and timelines
- Add new features as requirements evolve
- Document decisions and rationale

**Last Updated**: Phase 1 Complete
**Next Review**: Start of Phase 2
