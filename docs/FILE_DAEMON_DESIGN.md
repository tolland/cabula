# File Daemon (Client) - Detailed Design

## Overview
The File Daemon runs on each machine to be backed up. It scans the filesystem, computes file hashes, streams data to the Storage Daemon, and handles file restoration.

## Core Responsibilities

### 1. Filesystem Scanning
- Traverse directory trees according to FileSet configuration
- Collect file metadata (size, mtime, permissions, ownership)
- Apply inclusion/exclusion patterns
- Handle special file types (symlinks, devices, etc.)
- Cross-platform compatibility (Linux, Windows, macOS)

### 2. File Hashing and Chunking
- Compute file-level hashes (SHA-256)
- Split files into chunks
- Compute chunk hashes
- Detect changed files (incremental backups)

### 3. Data Streaming
- Stream chunks to Storage Daemon
- Handle network interruptions
- Resume interrupted transfers
- Bandwidth throttling (optional)
- Parallel transfers

### 4. File Restoration
- Receive chunks from Storage Daemon
- Reassemble files
- Restore metadata (permissions, timestamps, ownership)
- Handle conflicts (overwrite vs. skip)

### 5. System Integration
- Volume Shadow Copy (VSS) on Windows
- LVM snapshots on Linux
- Btrfs/ZFS snapshot integration
- Running as system service/daemon

## Architecture

### Component Structure
```
file_daemon/
├── __init__.py
├── main.py                 # Entry point, daemon initialization
├── config/
│   ├── __init__.py
│   ├── models.py          # Pydantic config models
│   └── loader.py          # Config file parsing
├── scanner/
│   ├── __init__.py
│   ├── scanner.py         # Filesystem scanning
│   ├── filter.py          # Include/exclude patterns
│   ├── metadata.py        # File metadata collection
│   └── snapshot.py        # Snapshot integration
├── chunking/
│   ├── __init__.py
│   ├── chunker.py         # File chunking logic
│   ├── fixed_size.py      # Fixed-size chunking
│   └── cdc.py             # Content-defined chunking (Phase 3)
├── transfer/
│   ├── __init__.py
│   ├── uploader.py        # Chunk upload orchestration
│   ├── downloader.py      # Chunk download for restore
│   ├── throttle.py        # Bandwidth throttling
│   └── resume.py          # Transfer resumption
├── restore/
│   ├── __init__.py
│   ├── restore_manager.py # Restore orchestration
│   ├── file_writer.py     # File reassembly and writing
│   └── metadata_restore.py # Restore permissions, timestamps
├── grpc_services/
│   ├── __init__.py
│   ├── director_service.py # Director API implementation
│   └── storage_service.py  # Storage daemon client
├── platform/
│   ├── __init__.py
│   ├── base.py            # Platform abstraction
│   ├── linux.py           # Linux-specific (LVM, ACLs)
│   ├── windows.py         # Windows-specific (VSS, ACLs)
│   └── macos.py           # macOS-specific
└── utils/
    ├── __init__.py
    ├── logging.py
    ├── metrics.py
    └── cache.py           # State cache between backups
```

## Filesystem Scanning

### Scanner Algorithm
```python
class FileScanner:
    """Scans filesystem according to FileSet configuration."""

    def __init__(self, file_set: FileSet, state_cache: StateCache):
        self.file_set = file_set
        self.state_cache = state_cache
        self.stats = ScanStats()

    async def scan(self) -> AsyncIterator[FileMetadata]:
        """
        Scan filesystem and yield file metadata.
        """
        for include_path in self.file_set.include_patterns:
            async for file_meta in self._scan_path(include_path):
                # Apply exclusion filters
                if self._should_exclude(file_meta.path):
                    continue

                # Check if file changed since last backup
                if self._has_changed(file_meta):
                    yield file_meta
                    self.stats.files_changed += 1
                else:
                    self.stats.files_unchanged += 1

    async def _scan_path(self, path: str) -> AsyncIterator[FileMetadata]:
        """Recursively scan a path."""
        try:
            if os.path.isfile(path):
                yield await self._get_file_metadata(path)
            elif os.path.isdir(path):
                async for entry in self._scan_directory(path):
                    yield entry
            elif os.path.islink(path):
                yield await self._get_symlink_metadata(path)
        except PermissionError:
            logger.warning(f"Permission denied: {path}")
            self.stats.errors += 1
        except Exception as e:
            logger.error(f"Error scanning {path}: {e}")
            self.stats.errors += 1

    async def _scan_directory(self, dir_path: str) -> AsyncIterator[FileMetadata]:
        """Scan directory recursively."""
        try:
            for entry in os.scandir(dir_path):
                if self._should_exclude(entry.path):
                    continue

                if entry.is_file(follow_symlinks=False):
                    yield await self._get_file_metadata(entry.path)
                elif entry.is_dir(follow_symlinks=False):
                    # Yield directory itself
                    yield await self._get_directory_metadata(entry.path)
                    # Recurse into directory
                    async for child in self._scan_directory(entry.path):
                        yield child
                elif entry.is_symlink():
                    yield await self._get_symlink_metadata(entry.path)
        except PermissionError:
            logger.warning(f"Permission denied: {dir_path}")
            self.stats.errors += 1

    def _should_exclude(self, path: str) -> bool:
        """Check if path matches exclusion patterns."""
        return self.file_set.matches_exclude(path)

    def _has_changed(self, file_meta: FileMetadata) -> bool:
        """Check if file has changed since last backup."""
        cached = self.state_cache.get(file_meta.path)
        if not cached:
            return True

        # Quick check: mtime and size
        if (file_meta.mtime != cached.mtime or
            file_meta.size != cached.size):
            return True

        # For critical files, verify with hash
        if self.file_set.verify_with_hash:
            return file_meta.checksum != cached.checksum

        return False
```

### FileSet Pattern Matching
```python
import fnmatch
from pathlib import Path

class FileSet:
    """Defines what files to backup."""

    def __init__(self, include: List[str], exclude: List[str]):
        self.include_patterns = include
        self.exclude_patterns = exclude

    def matches_exclude(self, path: str) -> bool:
        """Check if path matches any exclusion pattern."""
        for pattern in self.exclude_patterns:
            # Support glob patterns
            if fnmatch.fnmatch(path, pattern):
                return True
            # Support regex patterns (prefix with 're:')
            if pattern.startswith('re:'):
                import re
                if re.match(pattern[3:], path):
                    return True
        return False

    def matches_include(self, path: str) -> bool:
        """Check if path matches any inclusion pattern."""
        for pattern in self.include_patterns:
            if fnmatch.fnmatch(path, pattern):
                return True
        return False
```

## File Chunking

### Fixed-Size Chunking (Phase 1 & 2)
```python
class FixedSizeChunker:
    """Split files into fixed-size chunks."""

    def __init__(self, chunk_size: int = 1024 * 1024):  # 1MB default
        self.chunk_size = chunk_size

    async def chunk_file(
        self,
        file_path: str
    ) -> AsyncIterator[tuple[bytes, str, int]]:
        """
        Chunk a file and yield (chunk_data, chunk_hash, offset).
        """
        offset = 0
        async with aiofiles.open(file_path, 'rb') as f:
            while True:
                chunk_data = await f.read(self.chunk_size)
                if not chunk_data:
                    break

                chunk_hash = hashlib.sha256(chunk_data).hexdigest()
                yield (chunk_data, chunk_hash, offset)

                offset += len(chunk_data)

    async def compute_chunk_list(
        self,
        file_path: str
    ) -> List[ChunkInfo]:
        """
        Compute chunk hashes without reading full data (for incremental).
        """
        chunks = []
        async for chunk_data, chunk_hash, offset in self.chunk_file(file_path):
            chunks.append(ChunkInfo(
                hash=chunk_hash,
                offset=offset,
                size=len(chunk_data)
            ))
        return chunks
```

### Content-Defined Chunking (Phase 3)
```python
from fastcdc import fastcdc

class CDChunker:
    """Variable-size chunking using FastCDC algorithm."""

    def __init__(
        self,
        min_size: int = 256 * 1024,   # 256KB
        avg_size: int = 1024 * 1024,  # 1MB
        max_size: int = 4 * 1024 * 1024  # 4MB
    ):
        self.min_size = min_size
        self.avg_size = avg_size
        self.max_size = max_size

    async def chunk_file(
        self,
        file_path: str
    ) -> AsyncIterator[tuple[bytes, str, int]]:
        """
        Chunk file using content-defined chunking.
        Better deduplication than fixed-size.
        """
        async with aiofiles.open(file_path, 'rb') as f:
            file_data = await f.read()

        for chunk in fastcdc.fastcdc(
            file_data,
            self.min_size,
            self.avg_size,
            self.max_size
        ):
            chunk_hash = hashlib.sha256(chunk.data).hexdigest()
            yield (chunk.data, chunk_hash, chunk.offset)
```

## Backup Job Flow

### State Machine
```
IDLE ──> SCANNING ──> HASHING ──> TRANSFERRING ──> COMPLETED
         │            │           │                 ↑
         │            │           │                 │
         ↓            ↓           ↓                 │
         ├────────────┴───────────┴─────────────> FAILED
         │
         └─────────────────────────────────────> ABORTED
```

### Implementation
```python
class BackupJob:
    """Manages a backup job on the client side."""

    def __init__(
        self,
        job_id: str,
        file_set: FileSet,
        director_client: DirectorClient,
        storage_client: StorageClient,
        config: BackupConfig
    ):
        self.job_id = job_id
        self.file_set = file_set
        self.director = director_client
        self.storage = storage_client
        self.config = config
        self.state = JobState.IDLE
        self.stats = JobStats()

    async def run(self):
        """Execute backup job."""
        try:
            self.state = JobState.SCANNING
            await self._notify_director(JobState.SCANNING)

            # Scan filesystem
            scanner = FileScanner(self.file_set, self.state_cache)
            files = []
            async for file_meta in scanner.scan():
                files.append(file_meta)

            self.stats.files_scanned = len(files)

            # Hash files
            self.state = JobState.HASHING
            await self._notify_director(JobState.HASHING)

            chunker = self._get_chunker()
            file_chunk_map = {}

            for file_meta in files:
                chunks = await chunker.compute_chunk_list(file_meta.path)
                file_chunk_map[file_meta.path] = chunks
                file_meta.chunk_hashes = [c.hash for c in chunks]

            # Ask Director which chunks are needed
            all_chunk_hashes = set()
            for chunks in file_chunk_map.values():
                all_chunk_hashes.update(c.hash for c in chunks)

            needed_chunks = await self.director.get_needed_chunks(
                list(all_chunk_hashes)
            )

            self.stats.total_chunks = len(all_chunk_hashes)
            self.stats.needed_chunks = len(needed_chunks)

            # Transfer chunks
            self.state = JobState.TRANSFERRING
            await self._notify_director(JobState.TRANSFERRING)

            await self._transfer_chunks(file_chunk_map, needed_chunks)

            # Send file metadata to Director
            await self.director.register_files(files)

            self.state = JobState.COMPLETED
            await self._notify_director(JobState.COMPLETED, self.stats)

        except Exception as e:
            logger.error(f"Backup job failed: {e}")
            self.state = JobState.FAILED
            await self._notify_director(JobState.FAILED, error=str(e))
            raise

    async def _transfer_chunks(
        self,
        file_chunk_map: dict,
        needed_chunks: Set[str]
    ):
        """Transfer needed chunks to storage."""
        uploader = ChunkUploader(
            self.storage,
            max_concurrent=self.config.max_concurrent_uploads,
            throttle_mbps=self.config.bandwidth_limit_mbps
        )

        for file_path, chunks in file_chunk_map.items():
            async for chunk_data, chunk_hash, offset in chunker.chunk_file(file_path):
                if chunk_hash in needed_chunks:
                    await uploader.upload_chunk(chunk_hash, chunk_data)
                    self.stats.bytes_transferred += len(chunk_data)
                else:
                    self.stats.bytes_deduplicated += len(chunk_data)

        await uploader.wait_complete()
```

## Restore Job Flow

```python
class RestoreJob:
    """Manages a restore job on the client side."""

    async def run(self, restore_request: RestoreRequest):
        """Execute restore job."""
        try:
            # Get file list from Director
            files_to_restore = await self.director.get_restore_files(
                restore_request.backup_id,
                restore_request.file_patterns
            )

            # Download and reassemble files
            for file_info in files_to_restore:
                await self._restore_file(file_info, restore_request.target_path)

            return RestoreResult(success=True, files_restored=len(files_to_restore))

        except Exception as e:
            logger.error(f"Restore failed: {e}")
            return RestoreResult(success=False, error=str(e))

    async def _restore_file(self, file_info: FileInfo, target_base: str):
        """Restore a single file."""
        target_path = os.path.join(target_base, file_info.relative_path)

        # Create parent directories
        os.makedirs(os.path.dirname(target_path), exist_ok=True)

        # Download chunks and write file
        async with aiofiles.open(target_path, 'wb') as f:
            for chunk_hash in file_info.chunk_hashes:
                chunk_data = await self.storage.retrieve_chunk(chunk_hash)
                await f.write(chunk_data)

        # Restore metadata
        await self._restore_metadata(target_path, file_info.metadata)

    async def _restore_metadata(self, path: str, metadata: FileMetadata):
        """Restore file permissions, ownership, timestamps."""
        # Permissions
        os.chmod(path, metadata.mode)

        # Ownership (requires root)
        try:
            os.chown(path, metadata.uid, metadata.gid)
        except PermissionError:
            logger.warning(f"Cannot restore ownership for {path}")

        # Timestamps
        os.utime(path, (metadata.atime, metadata.mtime))

        # Extended attributes (Linux)
        if hasattr(os, 'setxattr') and metadata.xattrs:
            for key, value in metadata.xattrs.items():
                os.setxattr(path, key, value)
```

## Platform-Specific Features

### Windows - Volume Shadow Copy (VSS)
```python
import win32com.client

class WindowsVSS:
    """Volume Shadow Copy integration for Windows."""

    def __init__(self):
        self.shadow_copy = None
        self.snapshot_set = None

    async def create_snapshot(self, volumes: List[str]) -> str:
        """Create VSS snapshot for specified volumes."""
        # Initialize VSS
        self.vss = win32com.client.Dispatch("VssClient")

        # Create snapshot set
        self.snapshot_set = self.vss.CreateSnapshotSet()

        # Add volumes
        for volume in volumes:
            self.snapshot_set.AddVolume(volume)

        # Create snapshots
        self.snapshot_set.Create()

        # Return snapshot path mapping
        return {
            volume: self.snapshot_set.GetSnapshotPath(volume)
            for volume in volumes
        }

    async def delete_snapshot(self):
        """Clean up VSS snapshot."""
        if self.snapshot_set:
            self.snapshot_set.Delete()
```

### Linux - LVM Snapshots
```python
class LinuxLVM:
    """LVM snapshot integration for Linux."""

    async def create_snapshot(
        self,
        lv_path: str,
        snapshot_size: str = "1G"
    ) -> str:
        """Create LVM snapshot."""
        snapshot_name = f"{os.path.basename(lv_path)}_backup_snap"

        # Create snapshot
        cmd = [
            "lvcreate",
            "-L", snapshot_size,
            "-s",
            "-n", snapshot_name,
            lv_path
        ]

        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )

        stdout, stderr = await proc.communicate()

        if proc.returncode != 0:
            raise Exception(f"LVM snapshot failed: {stderr.decode()}")

        # Mount snapshot
        vg_name = lv_path.split('/')[2]
        snapshot_path = f"/dev/{vg_name}/{snapshot_name}"
        mount_point = f"/mnt/{snapshot_name}"

        os.makedirs(mount_point, exist_ok=True)
        await asyncio.create_subprocess_exec("mount", snapshot_path, mount_point)

        return mount_point

    async def delete_snapshot(self, snapshot_path: str):
        """Remove LVM snapshot."""
        # Unmount
        await asyncio.create_subprocess_exec("umount", snapshot_path)

        # Remove LV
        await asyncio.create_subprocess_exec("lvremove", "-f", snapshot_path)
```

## gRPC Service Definitions

```protobuf
service FileService {
  // Backup operations
  rpc StartBackup(BackupRequest) returns (BackupResponse);
  rpc GetBackupStatus(BackupStatusRequest) returns (stream BackupStatus);
  rpc AbortBackup(AbortBackupRequest) returns (AbortBackupResponse);

  // Restore operations
  rpc StartRestore(RestoreRequest) returns (RestoreResponse);
  rpc GetRestoreStatus(RestoreStatusRequest) returns (stream RestoreStatus);

  // Health and info
  rpc Ping(PingRequest) returns (PingResponse);
  rpc GetSystemInfo(SystemInfoRequest) returns (SystemInfo);
}

message BackupRequest {
  string job_id = 1;
  FileSet file_set = 2;
  BackupLevel level = 3;  // FULL, INCREMENTAL, DIFFERENTIAL
  string storage_daemon_address = 4;
}

message FileSet {
  repeated string include_patterns = 1;
  repeated string exclude_patterns = 2;
  bool verify_with_hash = 3;
}

message BackupStatus {
  string job_id = 1;
  JobState state = 2;
  BackupStats stats = 3;
  string error_message = 4;
}

message BackupStats {
  int64 files_scanned = 1;
  int64 files_backed_up = 2;
  int64 bytes_examined = 3;
  int64 bytes_transferred = 4;
  int64 bytes_deduplicated = 5;
  int32 errors = 6;
}
```

## Configuration Example

```yaml
client:
  name: web-server-1
  bind_address: "0.0.0.0"
  port: 9102

  # Director connection
  director:
    address: director.example.com
    port: 9101

  # Performance tuning
  max_concurrent_uploads: 10
  chunk_size: 1048576  # 1MB
  bandwidth_limit_mbps: 100  # Optional throttling

  # Snapshots (optional)
  snapshots:
    enabled: true
    type: lvm  # or vss, btrfs, zfs
    lvm:
      snapshot_size: 1G

  # State cache
  state_cache:
    path: /var/lib/cabula/state.db
    ttl_days: 90

  # Security
  tls:
    enabled: true
    cert_file: /etc/cabula/client-cert.pem
    key_file: /etc/cabula/client-key.pem
    ca_file: /etc/cabula/ca-cert.pem

  # Logging
  logging:
    level: INFO
    file: /var/log/cabula/file-daemon.log

# File sets (can also be defined in Director)
file_sets:
  - name: system-files
    include:
      - /etc
      - /home
      - /root
      - /var/www
    exclude:
      - "*.tmp"
      - "*.cache"
      - "*.log"
      - /home/*/.cache
      - /var/www/*/cache

  - name: database-files
    include:
      - /var/lib/postgresql
      - /var/lib/mysql
    exclude:
      - "*.pid"
      - "*.sock"
```

## Metrics and Monitoring

The File Daemon should expose metrics for:
- Active backup/restore jobs
- Files scanned per job
- Bytes transferred
- Deduplication ratio
- Current throughput (MB/s)
- Errors encountered
- Snapshot status

## Next Steps

1. Implement basic filesystem scanner
2. Add fixed-size chunking
3. Create gRPC client for Director and Storage
4. Build backup job orchestration
5. Implement restore functionality
6. Add platform-specific features (VSS, LVM)
7. Create system service integration
