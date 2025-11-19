# Cabula - Modern Backup System Architecture

## Overview

Cabula is a modern backup system inspired by Bacula, designed with cloud-native principles and deduplication support. Like Bacula, it consists of three main daemons plus a CLI console.

## Components

### 1. Director Daemon
**Responsibilities:**
- Central orchestration and scheduling of backup jobs
- Maintains catalog database of all backups, files, and metadata
- Job scheduling and policy management
- Client and storage resource management
- User authentication and authorization
- File hash tracking for deduplication

**Key Features:**
- SQLite/PostgreSQL database for catalog
- Content-addressable storage tracking (SHA-256 hashes)
- Retention policy enforcement
- Job queue management
- Restore job coordination

### 2. Storage Daemon
**Responsibilities:**
- Physical storage of backup data
- Deduplication of file chunks
- Support for multiple storage backends (local filesystem, S3, Azure, GCS)
- Data verification and integrity checks
- Concurrent backup stream handling

**Key Features:**
- Content-addressable storage using file hashes
- Chunk-level deduplication
- Storage pools for different backends
- Compression support (optional)
- Encryption at rest
- Multi-threaded streaming I/O

### 3. File Daemon (Client)
**Responsibilities:**
- File system scanning and metadata collection
- File streaming to storage daemon
- Incremental backup detection
- File restoration
- Access control and security on client side

**Key Features:**
- Cross-platform support (Linux, Windows, macOS)
- Incremental/differential backup support via file hashing
- VSS support for Windows
- Snapshot support for Linux (LVM, Btrfs, ZFS)
- Bandwidth throttling
- File exclusion patterns

### 4. Console (CLI)
**Responsibilities:**
- Administrative interface to Director
- Job monitoring and control
- Interactive and batch mode operation
- Status reporting

**Key Features:**
- Rich CLI with auto-completion
- Job submission and monitoring
- Configuration management
- Restore file browsing
- Real-time job status

## Transport Layer Analysis

### Option 1: gRPC (RECOMMENDED)
**Pros:**
- Native bidirectional streaming support
- Efficient binary protocol (Protocol Buffers)
- Built-in authentication, load balancing, and health checking
- Code generation for multiple languages
- HTTP/2 based (multiplexing, header compression)
- Strong typing with .proto definitions
- Excellent for both control commands and file streaming

**Cons:**
- More complex than REST
- Requires .proto file management
- Less human-readable than JSON/REST

**Use Cases:**
- Director ↔ File Daemon: Job commands, file metadata, status updates
- File Daemon ↔ Storage Daemon: File streaming with chunking
- Director ↔ Storage Daemon: Storage pool management, volume info
- Console ↔ Director: All administrative commands

### Option 2: WebSockets
**Pros:**
- Full-duplex communication
- Browser-compatible (future web console)
- Simpler than gRPC for basic use cases
- Good for real-time updates

**Cons:**
- No built-in serialization (need to add JSON/MessagePack/Protobuf)
- Less structured than gRPC
- Requires custom message framing
- Less efficient for large file transfers

### Option 3: REST + HTTP/2 Streaming
**Pros:**
- Simple, well-understood
- Easy debugging with standard tools
- Chunked transfer encoding for streaming

**Cons:**
- Request/response model less ideal for bidirectional communication
- More overhead for frequent small messages
- Requires additional mechanisms for long-lived connections

### Recommendation: gRPC

**Rationale:**
1. **Streaming**: Native support for client streaming (file uploads), server streaming (file downloads), and bidirectional streaming (real-time job status)
2. **Performance**: Binary protocol is efficient for large file transfers
3. **Type Safety**: Protocol Buffers provide strong contracts between services
4. **Standardization**: Industry standard for microservices communication
5. **Future-proof**: Can add gRPC-Web later for browser support

**Alternative/Hybrid Approach:**
- gRPC for daemon-to-daemon communication
- REST API for console/web interface (can use gRPC-gateway for automatic translation)

## Deduplication Strategy

### Content-Addressable Storage (CAS)

**File Chunking:**
- Variable-size chunking using rolling hash (Rabin fingerprinting)
- Typical chunk size: 64KB - 4MB (adaptive)
- Each chunk identified by SHA-256 hash

**Storage Layout:**
```
storage/
  chunks/
    ab/
      cd/
        abcd1234...ef (content-addressed chunk files)
  metadata/
    backups/
      <backup-id>.json (backup metadata)
    indexes/
      <client-id>/<timestamp>.idx (file→chunk mappings)
```

**Database Schema (Director):**
```sql
-- Tracks unique chunks
chunks (
  hash TEXT PRIMARY KEY,
  size INTEGER,
  compression TEXT,
  ref_count INTEGER,
  first_seen TIMESTAMP,
  last_verified TIMESTAMP
)

-- Tracks files in backups
files (
  id INTEGER PRIMARY KEY,
  backup_id INTEGER,
  path TEXT,
  size INTEGER,
  mtime TIMESTAMP,
  mode INTEGER,
  uid INTEGER,
  gid INTEGER,
  chunk_list TEXT  -- JSON array of chunk hashes
)

-- Tracks backup jobs
backups (
  id INTEGER PRIMARY KEY,
  client_id INTEGER,
  level TEXT,  -- FULL, INCREMENTAL, DIFFERENTIAL
  start_time TIMESTAMP,
  end_time TIMESTAMP,
  status TEXT,
  files_count INTEGER,
  bytes_saved INTEGER,
  bytes_transferred INTEGER
)
```

**Deduplication Benefits:**
- Global deduplication across all clients and backups
- Space savings of 50-95% for typical scenarios
- Faster incremental backups (only changed chunks transferred)
- Efficient retention (old backups only delete unreferenced chunks)

**Garbage Collection:**
- Reference counting on chunks
- Periodic GC to remove chunks with ref_count = 0
- Configurable retention before physical deletion

## Communication Patterns

### Backup Job Flow

1. **Director** → **File Daemon**: StartBackupJob(job_config)
2. **File Daemon** scans filesystem, computes file hashes
3. **File Daemon** → **Director**: FileMetadata stream (paths, sizes, hashes)
4. **Director** responds with list of files/chunks needed (not already stored)
5. **File Daemon** → **Storage Daemon**: StreamFileChunks (bidirectional stream)
6. **Storage Daemon** → **Director**: ChunkStored events
7. **Storage Daemon** → **File Daemon**: ChunkAck responses
8. **Director** updates catalog with backup metadata

### Restore Job Flow

1. **Console** → **Director**: RestoreRequest(files, target_client)
2. **Director** queries catalog for chunk lists
3. **Director** → **Storage Daemon**: GetChunks stream
4. **Storage Daemon** → **File Daemon**: StreamChunks
5. **File Daemon** reassembles files and writes to disk
6. **File Daemon** → **Director**: RestoreStatus updates

## Technology Stack

### Core Language
- **Python 3.11+**: Modern features (match/case, better typing, performance improvements)

### Key Libraries

**gRPC Communication:**
- `grpcio` - Core gRPC library
- `grpcio-tools` - Protocol buffer compiler
- `grpcio-reflection` - Service reflection for debugging

**Database:**
- `sqlalchemy` - ORM for catalog database
- `alembic` - Database migrations
- `aiosqlite` or `asyncpg` - Async database drivers

**Storage:**
- `boto3` - AWS S3 support
- `azure-storage-blob` - Azure Blob storage
- `google-cloud-storage` - Google Cloud Storage
- `pyblake3` or `hashlib` - Fast hashing

**CLI:**
- `click` or `typer` - CLI framework
- `rich` - Beautiful terminal output
- `prompt_toolkit` - Interactive console

**Async I/O:**
- `asyncio` - Built-in async framework
- `aiofiles` - Async file I/O
- `aiostream` - Async stream utilities

**Configuration:**
- `pydantic` - Settings validation
- `pyyaml` or `toml` - Config file parsing

**Utilities:**
- `fastcdc` - Fast content-defined chunking
- `python-daemon` - Daemon process management
- `systemd` integration for Linux

## Security Considerations

1. **Authentication:**
   - TLS mutual authentication between daemons
   - Token-based auth for console
   - Certificate management (optional CA)

2. **Encryption:**
   - TLS 1.3 for transport
   - Optional client-side encryption before storage
   - Key management integration (Vault, KMS)

3. **Authorization:**
   - Role-based access control (RBAC)
   - Per-client access policies
   - Audit logging

## Configuration Management

### Director Config (YAML)
```yaml
director:
  name: main-director
  port: 9101
  database:
    type: postgresql
    host: localhost
    port: 5432
    name: cabula

  storage_daemons:
    - name: storage1
      address: storage1.example.com:9103

  clients:
    - name: web-server-1
      address: web1.example.com:9102

  schedules:
    - name: daily-backup
      runs:
        - full: "1st sun at 02:00"
        - incremental: "mon-sat at 02:00"
```

### Storage Daemon Config
```yaml
storage:
  name: storage1
  port: 9103

  pools:
    - name: default-pool
      type: filesystem
      path: /backup/storage

    - name: cloud-pool
      type: s3
      bucket: my-backups
      region: us-west-2

  deduplication:
    enabled: true
    chunk_size: 1048576  # 1MB average
    algorithm: fastcdc
```

### File Daemon Config
```yaml
client:
  name: web-server-1
  port: 9102
  director: director.example.com:9101

  file_sets:
    - name: system-files
      include:
        - /etc
        - /home
        - /var/www
      exclude:
        - "*.tmp"
        - "*.cache"
        - /var/www/cache
```

## Development Phases

### Phase 1: Core Architecture (Current)
- [x] Architecture design
- [ ] Transport evaluation
- [ ] Basic protocol definitions
- [ ] Project structure

### Phase 2: Prototype (MVP)
- [ ] Basic Director with SQLite catalog
- [ ] File Daemon with local filesystem scanning
- [ ] Storage Daemon with local filesystem storage
- [ ] Simple deduplication with fixed-size chunks
- [ ] Basic gRPC service definitions
- [ ] Simple CLI console

### Phase 3: Enhanced Features
- [ ] Variable-size chunking (FastCDC)
- [ ] PostgreSQL support
- [ ] Compression support
- [ ] Incremental/differential backups
- [ ] Parallel transfers
- [ ] Enhanced CLI with job monitoring

### Phase 4: Cloud & Scale
- [ ] S3/Azure/GCS backends
- [ ] TLS/mTLS security
- [ ] Multi-threaded operation
- [ ] Performance optimization
- [ ] Monitoring and metrics

### Phase 5: Production Ready
- [ ] Comprehensive testing
- [ ] Documentation
- [ ] Installation packages
- [ ] Migration tools from Bacula
- [ ] Web UI (optional)

## Open Questions & Decisions Needed

1. **Chunking Strategy:**
   - Fixed-size (simpler, good for small files)
   - Variable-size CDC (better dedup, more complex)
   - **Recommendation**: Start with fixed-size, migrate to CDC in Phase 3

2. **Compression:**
   - Per-chunk or per-file?
   - Algorithm: zstd (best balance), lz4 (fastest), gzip (compatible)
   - **Recommendation**: Per-chunk zstd with configurable levels

3. **Database:**
   - SQLite for small deployments, PostgreSQL for large
   - **Recommendation**: Support both with SQLAlchemy abstraction

4. **Bacula Compatibility:**
   - Storage format compatibility for migration
   - Import Bacula catalogs?
   - **Recommendation**: Focus on our format first, add migration tools later

5. **Incremental Backup Detection:**
   - Hash-based (slow but accurate)
   - mtime-based (fast but less reliable)
   - **Recommendation**: Hybrid - mtime for quick filtering, hash for verification

## Next Steps

1. Create project structure and skeleton code
2. Define gRPC protocol buffers for basic operations
3. Implement minimal Director with in-memory catalog
4. Implement basic File Daemon with file scanning
5. Implement basic Storage Daemon with local storage
6. Build simple console for testing
7. Test end-to-end backup and restore

---

**Project Name Note**: "Cabula" (working title) - a modern take on Bacula
