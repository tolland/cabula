# Director Daemon - Detailed Design

## Overview
The Director is the brain of the Cabula backup system. It orchestrates all backup and restore operations, maintains the central catalog, and manages policies and schedules.

## Core Responsibilities

### 1. Catalog Management
The catalog is the authoritative source of truth for:
- All backup jobs (history and current)
- File metadata for every backed-up file
- Chunk hashes and their locations
- Client configurations
- Storage pool information
- Retention policies

### 2. Job Orchestration
- Schedule and trigger backup jobs
- Coordinate restore operations
- Manage job priorities and queues
- Handle job dependencies
- Retry failed jobs

### 3. Resource Management
- Track available storage daemons
- Monitor client health
- Load balancing across storage pools
- Resource allocation for concurrent jobs

### 4. Deduplication Coordination
- Maintain global hash table
- Track chunk reference counts
- Coordinate garbage collection
- Optimize chunk placement

## Architecture

### Component Structure
```
director/
├── __init__.py
├── main.py                 # Entry point, daemon initialization
├── config/
│   ├── __init__.py
│   ├── models.py          # Pydantic config models
│   └── loader.py          # Config file parsing
├── catalog/
│   ├── __init__.py
│   ├── models.py          # SQLAlchemy ORM models
│   ├── database.py        # DB connection and session management
│   ├── migrations/        # Alembic migrations
│   └── queries.py         # Common catalog queries
├── scheduler/
│   ├── __init__.py
│   ├── scheduler.py       # Job scheduling engine
│   ├── calendar.py        # Cron-like schedule parsing
│   └── executor.py        # Job execution coordination
├── jobs/
│   ├── __init__.py
│   ├── backup.py          # Backup job logic
│   ├── restore.py         # Restore job logic
│   ├── verify.py          # Verification job logic
│   └── prune.py           # Retention/pruning logic
├── dedup/
│   ├── __init__.py
│   ├── hash_store.py      # Chunk hash management
│   └── gc.py              # Garbage collection
├── grpc_services/
│   ├── __init__.py
│   ├── console_service.py # Console API implementation
│   ├── client_service.py  # File daemon API
│   └── storage_service.py # Storage daemon API
└── utils/
    ├── __init__.py
    ├── logging.py
    └── metrics.py
```

## Database Schema

### Core Tables

```sql
-- Clients (File Daemons)
CREATE TABLE clients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    address TEXT NOT NULL,
    port INTEGER NOT NULL,
    enabled BOOLEAN DEFAULT TRUE,
    last_seen TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Storage Daemons
CREATE TABLE storage_daemons (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    address TEXT NOT NULL,
    port INTEGER NOT NULL,
    enabled BOOLEAN DEFAULT TRUE,
    last_seen TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Storage Pools
CREATE TABLE storage_pools (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    storage_daemon_id INTEGER REFERENCES storage_daemons(id),
    type TEXT NOT NULL,  -- filesystem, s3, azure, gcs
    config JSON NOT NULL,  -- Pool-specific configuration
    total_bytes INTEGER DEFAULT 0,
    used_bytes INTEGER DEFAULT 0,
    enabled BOOLEAN DEFAULT TRUE
);

-- Backup Jobs
CREATE TABLE jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    client_id INTEGER REFERENCES clients(id),
    storage_pool_id INTEGER REFERENCES storage_pools(id),
    level TEXT NOT NULL,  -- FULL, INCREMENTAL, DIFFERENTIAL
    status TEXT NOT NULL,  -- PENDING, RUNNING, COMPLETED, FAILED, CANCELED
    schedule_time TIMESTAMP,
    start_time TIMESTAMP,
    end_time TIMESTAMP,
    files_examined INTEGER DEFAULT 0,
    files_backed_up INTEGER DEFAULT 0,
    bytes_examined INTEGER DEFAULT 0,
    bytes_transferred INTEGER DEFAULT 0,
    bytes_saved INTEGER DEFAULT 0,  -- After deduplication
    error_message TEXT,
    parent_job_id INTEGER REFERENCES jobs(id),  -- For incrementals
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_jobs_client ON jobs(client_id);
CREATE INDEX idx_jobs_status ON jobs(status);
CREATE INDEX idx_jobs_start_time ON jobs(start_time);

-- File Sets (what to backup)
CREATE TABLE file_sets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    include_patterns JSON NOT NULL,  -- List of paths/patterns
    exclude_patterns JSON NOT NULL,  -- List of exclusions
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Files in backups
CREATE TABLE files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id INTEGER REFERENCES jobs(id),
    path TEXT NOT NULL,
    filename TEXT NOT NULL,  -- For faster searching
    size INTEGER NOT NULL,
    mtime TIMESTAMP NOT NULL,
    mode INTEGER NOT NULL,  -- Unix permissions
    uid INTEGER NOT NULL,
    gid INTEGER NOT NULL,
    file_type TEXT NOT NULL,  -- file, directory, symlink, etc.
    checksum TEXT,  -- Full-file hash (SHA-256)
    chunk_count INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_files_job ON files(job_id);
CREATE INDEX idx_files_path ON files(path);
CREATE INDEX idx_files_checksum ON files(checksum);

-- Chunks (for deduplication)
CREATE TABLE chunks (
    hash TEXT PRIMARY KEY,  -- SHA-256 of chunk content
    size INTEGER NOT NULL,
    compression TEXT,  -- none, zstd, lz4, gzip
    compressed_size INTEGER,
    storage_pool_id INTEGER REFERENCES storage_pools(id),
    storage_path TEXT NOT NULL,  -- Path within pool
    ref_count INTEGER DEFAULT 0,
    first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_verified TIMESTAMP,
    checksum_algo TEXT DEFAULT 'sha256'
);

CREATE INDEX idx_chunks_storage ON chunks(storage_pool_id);
CREATE INDEX idx_chunks_ref_count ON chunks(ref_count);

-- File-to-Chunk mapping
CREATE TABLE file_chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file_id INTEGER REFERENCES files(id) ON DELETE CASCADE,
    chunk_hash TEXT REFERENCES chunks(hash),
    chunk_offset INTEGER NOT NULL,  -- Order of chunk in file
    chunk_size INTEGER NOT NULL
);

CREATE INDEX idx_file_chunks_file ON file_chunks(file_id);
CREATE INDEX idx_file_chunks_chunk ON file_chunks(chunk_hash);

-- Schedules
CREATE TABLE schedules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    client_id INTEGER REFERENCES clients(id),
    file_set_id INTEGER REFERENCES file_sets(id),
    storage_pool_id INTEGER REFERENCES storage_pools(id),
    schedule_config JSON NOT NULL,  -- Cron-like schedule
    retention_config JSON NOT NULL,  -- How long to keep backups
    enabled BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Retention Policies
CREATE TABLE retention_policies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    keep_full INTEGER,  -- Number of full backups to keep
    keep_incremental_days INTEGER,  -- Days to keep incrementals
    keep_differential_days INTEGER,  -- Days to keep differentials
    min_volumes INTEGER,  -- Minimum backups to keep regardless
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

## gRPC Service Definitions

### Console Service (Director ↔ Console)
```protobuf
service ConsoleService {
  // Job management
  rpc SubmitBackupJob(BackupJobRequest) returns (JobResponse);
  rpc SubmitRestoreJob(RestoreJobRequest) returns (JobResponse);
  rpc GetJobStatus(JobStatusRequest) returns (JobStatus);
  rpc ListJobs(ListJobsRequest) returns (stream JobInfo);
  rpc CancelJob(CancelJobRequest) returns (JobResponse);

  // Resource management
  rpc ListClients(ListClientsRequest) returns (stream ClientInfo);
  rpc ListStoragePools(ListStoragePoolsRequest) returns (stream StoragePoolInfo);

  // File browsing for restore
  rpc BrowseBackup(BrowseRequest) returns (stream FileEntry);
  rpc SearchFiles(SearchRequest) returns (stream FileEntry);

  // Status and monitoring
  rpc GetDirectorStatus(StatusRequest) returns (DirectorStatus);
  rpc StreamJobUpdates(JobUpdateRequest) returns (stream JobUpdate);
}
```

### Client Service (Director ↔ File Daemon)
```protobuf
service ClientService {
  // Backup operations
  rpc StartBackup(BackupConfig) returns (BackupResponse);
  rpc GetFileList(FileListRequest) returns (stream FileMetadata);
  rpc AbortBackup(AbortRequest) returns (AbortResponse);

  // Restore operations
  rpc StartRestore(RestoreConfig) returns (RestoreResponse);
  rpc RestoreStatus(RestoreStatusRequest) returns (stream RestoreUpdate);

  // Health and status
  rpc Ping(PingRequest) returns (PingResponse);
  rpc GetClientInfo(ClientInfoRequest) returns (ClientInfo);
}
```

### Storage Service (Director ↔ Storage Daemon)
```protobuf
service StorageService {
  // Chunk management
  rpc CheckChunkExists(ChunkHashList) returns (ChunkExistenceMap);
  rpc StoreChunk(stream ChunkData) returns (ChunkStoreResponse);
  rpc RetrieveChunk(ChunkRequest) returns (stream ChunkData);
  rpc DeleteChunks(ChunkHashList) returns (DeleteResponse);

  // Storage pool info
  rpc GetPoolStatus(PoolStatusRequest) returns (PoolStatus);
  rpc ListChunks(ListChunksRequest) returns (stream ChunkInfo);

  // Verification
  rpc VerifyChunks(ChunkHashList) returns (stream VerifyResult);
}
```

## State Machine: Backup Job

```
PENDING ──> INITIALIZING ──> SCANNING ──> TRANSFERRING ──> CATALOGING ──> COMPLETED
   │            │               │              │               │              ↑
   │            │               │              │               │              │
   │            ↓               ↓              ↓               ↓              │
   └────────> FAILED ←────────┴──────────────┴───────────────┴──────────────┘
                ↓
           RETRY (up to N times)
                ↓
              FAILED
```

### State Descriptions

1. **PENDING**: Job scheduled but not started
2. **INITIALIZING**: Connecting to client and storage, validating resources
3. **SCANNING**: File daemon scanning filesystem, computing hashes
4. **TRANSFERRING**: Sending chunks to storage daemon
5. **CATALOGING**: Updating director catalog with file metadata
6. **COMPLETED**: Job finished successfully
7. **FAILED**: Job failed (with error details)
8. **CANCELED**: User canceled job

## Key Algorithms

### Incremental Backup Decision
```python
async def determine_backup_level(client_id: int, schedule_config: dict) -> BackupLevel:
    """
    Determine whether to run FULL, INCREMENTAL, or DIFFERENTIAL backup.
    """
    # Get last successful full backup
    last_full = await get_last_job(client_id, level="FULL", status="COMPLETED")

    if not last_full:
        return BackupLevel.FULL

    # Check schedule requirements
    if schedule_config.requires_full(last_full.start_time):
        return BackupLevel.FULL

    # Get last successful backup of any type
    last_backup = await get_last_job(client_id, status="COMPLETED")

    if schedule_config.use_differential:
        return BackupLevel.DIFFERENTIAL
    else:
        return BackupLevel.INCREMENTAL
```

### Deduplication Query
```python
async def get_needed_chunks(file_metadata_list: List[FileMetadata]) -> Set[str]:
    """
    Given a list of files with chunk hashes, return which chunks
    need to be transferred (not already in storage).
    """
    all_chunk_hashes = set()
    for file_meta in file_metadata_list:
        all_chunk_hashes.update(file_meta.chunk_hashes)

    # Query catalog for existing chunks
    existing_chunks = await db.query(Chunk.hash).filter(
        Chunk.hash.in_(all_chunk_hashes)
    ).all()

    existing_set = {chunk.hash for chunk in existing_chunks}
    needed = all_chunk_hashes - existing_set

    return needed
```

### Garbage Collection
```python
async def run_garbage_collection(pool_id: int, grace_period_days: int = 7):
    """
    Remove chunks with zero references that are older than grace period.
    """
    cutoff_date = datetime.now() - timedelta(days=grace_period_days)

    # Find orphaned chunks
    orphaned = await db.query(Chunk).filter(
        Chunk.storage_pool_id == pool_id,
        Chunk.ref_count == 0,
        Chunk.last_verified < cutoff_date
    ).all()

    # Delete from storage
    storage = get_storage_daemon(pool_id)
    for chunk in orphaned:
        await storage.delete_chunk(chunk.hash)
        await db.delete(chunk)

    await db.commit()

    return len(orphaned)
```

## Configuration Example

```yaml
director:
  name: main-director
  bind_address: "0.0.0.0"
  port: 9101

  # Database configuration
  database:
    type: postgresql  # or sqlite
    host: localhost
    port: 5432
    database: cabula
    username: cabula
    password: ${DB_PASSWORD}  # From environment
    pool_size: 20
    max_overflow: 10

  # Security
  tls:
    enabled: true
    cert_file: /etc/cabula/director-cert.pem
    key_file: /etc/cabula/director-key.pem
    ca_file: /etc/cabula/ca-cert.pem

  # Performance tuning
  max_concurrent_jobs: 10
  job_timeout_hours: 24

  # Logging
  logging:
    level: INFO
    file: /var/log/cabula/director.log
    max_size_mb: 100
    backup_count: 5

  # Garbage collection
  gc:
    enabled: true
    schedule: "0 3 * * SUN"  # 3 AM every Sunday
    grace_period_days: 7

# Clients
clients:
  - name: web-server-1
    address: web1.example.com
    port: 9102

  - name: db-server-1
    address: db1.example.com
    port: 9102

# Storage daemons
storage_daemons:
  - name: local-storage
    address: localhost
    port: 9103

  - name: cloud-storage
    address: storage.example.com
    port: 9103

# File sets
file_sets:
  - name: system-files
    include:
      - /etc
      - /home
      - /root
    exclude:
      - "*.tmp"
      - "*.cache"
      - "*.swp"
      - /home/*/.cache

  - name: web-content
    include:
      - /var/www
    exclude:
      - /var/www/cache
      - /var/www/*/logs

# Schedules
schedules:
  - name: daily-system-backup
    client: web-server-1
    file_set: system-files
    storage_pool: local-storage
    runs:
      - level: full
        schedule: "0 2 * * SUN"  # 2 AM Sunday
      - level: incremental
        schedule: "0 2 * * MON-SAT"  # 2 AM Mon-Sat
    retention:
      keep_full: 4
      keep_incremental_days: 30

  - name: web-backup
    client: web-server-1
    file_set: web-content
    storage_pool: cloud-storage
    runs:
      - level: full
        schedule: "0 1 1 * *"  # 1st of month
      - level: differential
        schedule: "0 1 8,15,22 * *"  # 8th, 15th, 22nd
      - level: incremental
        schedule: "0 1 * * *"  # Daily
    retention:
      keep_full: 3
      keep_differential_days: 60
      keep_incremental_days: 14
```

## Metrics and Monitoring

The Director should expose metrics for:
- Active jobs count
- Jobs per hour/day
- Success/failure rates
- Average job duration
- Bytes backed up per job
- Deduplication ratio
- Catalog database size
- Storage pool utilization
- Client connectivity status

## Next Steps

1. Implement basic SQLAlchemy models
2. Create gRPC proto definitions
3. Build job scheduler framework
4. Implement backup job orchestration
5. Add deduplication logic
6. Create CLI commands for testing
