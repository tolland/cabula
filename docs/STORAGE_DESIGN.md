# Storage Daemon - Detailed Design

## Overview
The Storage Daemon is responsible for physical storage of backup data. It handles chunk storage, retrieval, deduplication, and supports multiple storage backends (local filesystem, S3, Azure, GCS).

## Core Responsibilities

### 1. Chunk Storage
- Receive and store chunks from File Daemons
- Content-addressable storage using SHA-256 hashes
- Support multiple storage backends
- Handle concurrent chunk uploads
- Verify chunk integrity on storage

### 2. Chunk Retrieval
- Stream chunks for restore operations
- Efficient parallel chunk retrieval
- Handle missing/corrupted chunks gracefully
- Cache frequently accessed chunks (optional)

### 3. Deduplication
- Identify duplicate chunks
- Atomic chunk storage (avoid partial writes)
- Thread-safe reference counting coordination with Director
- Verify chunk existence before storage

### 4. Storage Pool Management
- Support multiple storage pools
- Different backends per pool
- Pool capacity monitoring
- Load balancing across pools

### 5. Data Integrity
- Checksum verification on write
- Periodic verification scans
- Corruption detection and reporting
- Self-healing (if redundancy available)

## Architecture

### Component Structure
```
storage/
├── __init__.py
├── main.py                 # Entry point, daemon initialization
├── config/
│   ├── __init__.py
│   ├── models.py          # Pydantic config models
│   └── loader.py          # Config file parsing
├── backends/
│   ├── __init__.py
│   ├── base.py            # Abstract storage backend
│   ├── filesystem.py      # Local filesystem backend
│   ├── s3.py              # AWS S3 backend
│   ├── azure.py           # Azure Blob Storage backend
│   └── gcs.py             # Google Cloud Storage backend
├── chunk_store/
│   ├── __init__.py
│   ├── manager.py         # Chunk storage orchestration
│   ├── hasher.py          # Hashing utilities
│   ├── cache.py           # Optional chunk cache (LRU)
│   └── verifier.py        # Integrity verification
├── compression/
│   ├── __init__.py
│   ├── compressor.py      # Compression interface
│   ├── zstd.py            # Zstandard compression
│   ├── lz4.py             # LZ4 compression
│   └── none.py            # No compression
├── grpc_services/
│   ├── __init__.py
│   ├── director_service.py # Director API implementation
│   └── client_service.py   # File daemon API
├── pool/
│   ├── __init__.py
│   ├── pool_manager.py    # Storage pool management
│   └── stats.py           # Pool statistics
└── utils/
    ├── __init__.py
    ├── logging.py
    └── metrics.py
```

## Storage Backend Interface

### Abstract Base Class
```python
from abc import ABC, abstractmethod
from typing import AsyncIterator, Optional

class StorageBackend(ABC):
    """Abstract interface for storage backends."""

    @abstractmethod
    async def initialize(self) -> None:
        """Initialize the storage backend."""
        pass

    @abstractmethod
    async def store_chunk(
        self,
        chunk_hash: str,
        data: bytes,
        metadata: Optional[dict] = None
    ) -> bool:
        """
        Store a chunk. Returns True if stored, False if already exists.
        """
        pass

    @abstractmethod
    async def retrieve_chunk(self, chunk_hash: str) -> bytes:
        """Retrieve a chunk by hash."""
        pass

    @abstractmethod
    async def chunk_exists(self, chunk_hash: str) -> bool:
        """Check if chunk exists."""
        pass

    @abstractmethod
    async def delete_chunk(self, chunk_hash: str) -> bool:
        """Delete a chunk. Returns True if deleted."""
        pass

    @abstractmethod
    async def list_chunks(
        self,
        prefix: Optional[str] = None
    ) -> AsyncIterator[str]:
        """List all chunk hashes, optionally with prefix filter."""
        pass

    @abstractmethod
    async def get_stats(self) -> dict:
        """Get storage statistics (size, count, etc.)."""
        pass

    @abstractmethod
    async def verify_chunk(self, chunk_hash: str) -> bool:
        """Verify chunk integrity."""
        pass
```

## Storage Backends

### 1. Filesystem Backend

**Layout:**
```
/backup/pool1/
├── chunks/
│   ├── ab/
│   │   ├── cd/
│   │   │   ├── abcd1234...ef       # Chunk file
│   │   │   └── abcd1234...ef.meta  # Optional metadata
│   ├── 01/
│   │   └── 23/
│   │       └── 0123abcd...89
├── .pool_info                       # Pool metadata
└── .stats                           # Statistics cache
```

**Features:**
- Two-level directory structure (prevents too many files in one dir)
- Optional metadata sidecar files
- Atomic writes (write to temp, then rename)
- Direct I/O for large chunks
- Sparse file support

**Implementation Notes:**
```python
def get_chunk_path(chunk_hash: str, base_path: str) -> str:
    """
    Convert hash to filesystem path.
    Example: abcd1234...ef -> /base/ab/cd/abcd1234...ef
    """
    return os.path.join(
        base_path,
        "chunks",
        chunk_hash[:2],   # First 2 chars as L1 dir
        chunk_hash[2:4],  # Next 2 chars as L2 dir
        chunk_hash        # Full hash as filename
    )
```

### 2. S3 Backend

**Key Structure:**
```
s3://my-backup-bucket/
├── pool1/
│   ├── chunks/
│   │   ├── ab/cd/abcd1234...ef
│   │   └── ...
│   └── metadata/
│       └── pool_info.json
```

**Features:**
- Multipart upload for large chunks
- S3 Standard-IA for cost optimization
- Server-side encryption (SSE-S3 or SSE-KMS)
- Lifecycle policies for automatic archival
- Versioning support (optional)

**Optimizations:**
- Connection pooling
- Async boto3 (aioboto3)
- Batch operations where possible
- Presigned URLs for direct client uploads (future)

### 3. Azure Blob Storage Backend

**Container Structure:**
```
container: cabula-pool1
├── chunks/
│   ├── ab/cd/abcd1234...ef
│   └── ...
```

**Features:**
- Block blob storage
- Cool/Archive tier support
- Server-side encryption
- Async operations

### 4. Google Cloud Storage Backend

**Bucket Structure:**
```
gs://cabula-backups/
├── pool1/
│   └── chunks/
│       └── ab/cd/abcd1234...ef
```

**Features:**
- Nearline/Coldline storage classes
- Customer-managed encryption keys
- Async operations

## Chunk Storage Flow

### Write Path
```
1. Client sends chunk with hash
2. Compute hash of received data
3. Verify hash matches (integrity check)
4. Check if chunk already exists
   ├─> If exists: return success (dedup)
   └─> If not exists: continue
5. Compress chunk (if enabled)
6. Write to storage backend
7. Verify write succeeded
8. Notify Director of new chunk
9. Return success to client
```

### Read Path
```
1. Receive chunk request (hash)
2. Check local cache (if enabled)
   ├─> If cached: return from cache
   └─> If not cached: continue
3. Retrieve from storage backend
4. Decompress (if compressed)
5. Verify hash
6. Update cache (if enabled)
7. Stream to client
```

## Compression Strategy

### Per-Chunk Compression
- Compress each chunk independently
- Store compression metadata with chunk
- Skip compression for already-compressed data (JPEG, MP4, ZIP, etc.)

### Compression Detection
```python
# File signatures for already-compressed formats
COMPRESSED_SIGNATURES = {
    b'\xff\xd8\xff': 'jpeg',
    b'\x89PNG': 'png',
    b'PK\x03\x04': 'zip',
    b'\x1f\x8b': 'gzip',
    # ... more
}

def should_compress(chunk: bytes) -> bool:
    """Decide if chunk should be compressed."""
    # Check file signatures
    for sig in COMPRESSED_SIGNATURES:
        if chunk.startswith(sig):
            return False

    # Check compression ratio on small sample
    if len(chunk) > 1024:
        sample = chunk[:1024]
        compressed = zstd.compress(sample, level=1)
        ratio = len(compressed) / len(sample)
        return ratio < 0.9  # Only compress if >10% savings

    return True
```

### Compression Algorithms

| Algorithm | Level | Speed      | Ratio | Use Case                    |
|-----------|-------|------------|-------|-----------------------------|
| zstd      | 3     | Fast       | Good  | Default, best balance       |
| zstd      | 10    | Medium     | Best  | Important/long-term data    |
| lz4       | -     | Very Fast  | Fair  | Speed-critical scenarios    |
| none      | -     | Instant    | 1:1   | Already compressed data     |

## Deduplication Implementation

### Chunk Hash Calculation
```python
async def compute_chunk_hash(chunk: bytes) -> str:
    """Compute SHA-256 hash of chunk."""
    return hashlib.sha256(chunk).hexdigest()

async def compute_file_chunks(
    file_path: str,
    chunk_size: int = 1024 * 1024  # 1MB default
) -> List[tuple[str, int]]:
    """
    Split file into fixed-size chunks and compute hashes.
    Returns list of (hash, size) tuples.
    """
    chunks = []
    async with aiofiles.open(file_path, 'rb') as f:
        while True:
            chunk = await f.read(chunk_size)
            if not chunk:
                break
            chunk_hash = await compute_chunk_hash(chunk)
            chunks.append((chunk_hash, len(chunk)))
    return chunks
```

### Variable-Size Chunking (FastCDC)
For Phase 3, implement content-defined chunking:

```python
from fastcdc import fastcdc

async def compute_file_chunks_cdc(
    file_path: str,
    min_size: int = 256 * 1024,   # 256KB
    avg_size: int = 1024 * 1024,  # 1MB
    max_size: int = 4 * 1024 * 1024  # 4MB
) -> List[tuple[str, int, int]]:
    """
    Split file using content-defined chunking.
    Returns list of (hash, offset, size) tuples.
    """
    chunks = []
    async with aiofiles.open(file_path, 'rb') as f:
        data = await f.read()

    for chunk in fastcdc.fastcdc(data, min_size, avg_size, max_size):
        chunk_hash = hashlib.sha256(chunk.data).hexdigest()
        chunks.append((chunk_hash, chunk.offset, chunk.length))

    return chunks
```

## gRPC Service Definitions

```protobuf
service StorageService {
  // Chunk operations
  rpc StoreChunk(stream ChunkUpload) returns (ChunkUploadResponse);
  rpc RetrieveChunk(ChunkRequest) returns (stream ChunkDownload);
  rpc ChunkExists(ChunkExistsRequest) returns (ChunkExistsResponse);
  rpc DeleteChunk(ChunkDeleteRequest) returns (ChunkDeleteResponse);

  // Batch operations
  rpc BatchChunkExists(BatchChunkExistsRequest) returns (BatchChunkExistsResponse);
  rpc BatchRetrieveChunks(BatchChunkRequest) returns (stream ChunkDownload);

  // Pool management
  rpc GetPoolStatus(PoolStatusRequest) returns (PoolStatus);
  rpc ListPools(ListPoolsRequest) returns (stream PoolInfo);

  // Verification
  rpc VerifyChunk(ChunkVerifyRequest) returns (ChunkVerifyResponse);
  rpc VerifyPool(PoolVerifyRequest) returns (stream VerifyResult);

  // Health
  rpc Ping(PingRequest) returns (PingResponse);
}

message ChunkUpload {
  string chunk_hash = 1;
  bytes data = 2;
  int64 offset = 3;
  int64 total_size = 4;
  CompressionType compression = 5;
}

message ChunkUploadResponse {
  bool success = 1;
  bool already_existed = 2;  // Deduplication indicator
  string error_message = 3;
  int64 bytes_stored = 4;
}

message ChunkRequest {
  string chunk_hash = 1;
  bool verify_integrity = 2;
}

message ChunkDownload {
  bytes data = 1;
  int64 offset = 2;
  int64 total_size = 3;
}
```

## Configuration Example

```yaml
storage:
  name: storage1
  bind_address: "0.0.0.0"
  port: 9103

  # Performance tuning
  max_concurrent_uploads: 50
  max_concurrent_downloads: 100
  chunk_buffer_size: 8388608  # 8MB

  # Compression
  compression:
    default: zstd
    level: 3
    auto_detect: true  # Skip compressing already-compressed data

  # Cache (optional)
  cache:
    enabled: true
    max_size_gb: 10
    eviction_policy: lru

  # Security
  tls:
    enabled: true
    cert_file: /etc/cabula/storage-cert.pem
    key_file: /etc/cabula/storage-key.pem
    ca_file: /etc/cabula/ca-cert.pem

  # Logging
  logging:
    level: INFO
    file: /var/log/cabula/storage.log

# Storage pools
pools:
  - name: local-pool
    type: filesystem
    config:
      path: /backup/local-pool
      permissions: 0600
      sync_on_write: true

  - name: s3-pool
    type: s3
    config:
      bucket: my-cabula-backups
      region: us-west-2
      storage_class: STANDARD_IA
      encryption: AES256
      # Credentials from environment or IAM role

  - name: azure-pool
    type: azure
    config:
      account_name: mycabulaaccount
      container: backups
      tier: Cool
      # SAS token or managed identity

  - name: gcs-pool
    type: gcs
    config:
      bucket: cabula-backups
      project: my-project
      storage_class: NEARLINE
      # Service account from environment
```

## Verification and Scrubbing

### Periodic Verification
```python
async def verify_pool(pool_name: str, sample_rate: float = 0.1):
    """
    Verify chunks in a pool for integrity.
    sample_rate: fraction of chunks to verify (0.1 = 10%)
    """
    pool = get_pool(pool_name)
    backend = pool.backend

    verified = 0
    errors = []

    async for chunk_hash in backend.list_chunks():
        # Sample verification
        if random.random() > sample_rate:
            continue

        try:
            # Retrieve chunk
            data = await backend.retrieve_chunk(chunk_hash)

            # Verify hash
            computed_hash = hashlib.sha256(data).hexdigest()
            if computed_hash != chunk_hash:
                errors.append({
                    'chunk': chunk_hash,
                    'error': 'hash_mismatch',
                    'expected': chunk_hash,
                    'computed': computed_hash
                })

            verified += 1

        except Exception as e:
            errors.append({
                'chunk': chunk_hash,
                'error': str(e)
            })

    return {
        'verified': verified,
        'errors': errors,
        'error_rate': len(errors) / verified if verified > 0 else 0
    }
```

## Metrics and Monitoring

The Storage Daemon should expose metrics for:
- Chunks stored (total count)
- Storage used (bytes)
- Chunks deduplication rate
- Upload throughput (MB/s)
- Download throughput (MB/s)
- Active transfers
- Cache hit rate
- Verification status
- Backend-specific metrics (S3 API calls, latency, etc.)

## Performance Considerations

### 1. Concurrent Operations
- Use asyncio for I/O-bound operations
- Thread pool for CPU-bound operations (compression, hashing)
- Semaphores to limit concurrent operations

### 2. Buffering
- Stream large chunks in smaller buffers
- Configurable buffer size (default 8MB)
- Zero-copy where possible

### 3. Caching
- LRU cache for frequently accessed chunks
- Configurable cache size
- Write-through or write-back strategies

### 4. Network Optimization
- HTTP/2 multiplexing (via gRPC)
- Compression on wire (gRPC built-in)
- Keep-alive connections

### 5. Storage Backend Optimization
- **Filesystem**: Use direct I/O, avoid page cache for large files
- **S3**: Multipart uploads, connection pooling, exponential backoff
- **Azure/GCS**: Similar optimizations as S3

## Error Handling

### Transient Errors
- Network timeouts: Retry with exponential backoff
- Service unavailable: Retry with backoff
- Rate limiting: Respect rate limits, backoff

### Permanent Errors
- Chunk not found: Report to Director, mark backup incomplete
- Corruption detected: Alert, attempt recovery from replicas
- Storage full: Alert, stop accepting new chunks

### Partial Failures
- Chunk partially written: Clean up, retry
- Network interruption during transfer: Resume from checkpoint

## Security

### Data Protection
- TLS for all network communication
- Optional encryption at rest
- Key management integration (AWS KMS, Azure Key Vault, etc.)

### Access Control
- Mutual TLS authentication
- API tokens for authorization
- Per-pool access policies

### Audit
- Log all chunk operations
- Track access patterns
- Alert on suspicious activity

## Next Steps

1. Implement filesystem backend first (simplest)
2. Create abstract storage backend interface
3. Build chunk manager with deduplication
4. Add compression support
5. Implement gRPC services
6. Add S3 backend (most common cloud use case)
7. Build verification and scrubbing tools
