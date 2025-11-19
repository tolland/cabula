# Console (CLI) - Detailed Design

## Overview
The Console is the administrative interface for Cabula. It provides both interactive and batch-mode operation for managing backups, monitoring jobs, and controlling the Director.

## Core Responsibilities

### 1. Job Management
- Submit backup and restore jobs
- Monitor job status
- Cancel/abort running jobs
- View job history and logs

### 2. Resource Management
- List and manage clients
- List and manage storage pools
- View storage daemon status
- Configure resources

### 3. File Browsing
- Browse backup catalogs
- Search for files across backups
- Select files for restoration
- View file metadata and versions

### 4. Monitoring and Reporting
- Real-time job status
- System health monitoring
- Storage utilization reports
- Backup statistics and trends

### 5. Configuration
- Edit Director configuration
- Manage schedules
- Set retention policies

## Architecture

### Component Structure
```
console/
├── __init__.py
├── main.py                 # Entry point
├── cli/
│   ├── __init__.py
│   ├── app.py             # Main CLI application (Typer/Click)
│   ├── commands/
│   │   ├── __init__.py
│   │   ├── jobs.py        # Job-related commands
│   │   ├── restore.py     # Restore commands
│   │   ├── status.py      # Status and monitoring
│   │   ├── resources.py   # Resource management
│   │   └── config.py      # Configuration commands
│   └── interactive.py     # Interactive mode (prompt_toolkit)
├── grpc_client/
│   ├── __init__.py
│   └── director_client.py # gRPC client for Director
├── ui/
│   ├── __init__.py
│   ├── tables.py          # Table formatting (rich)
│   ├── progress.py        # Progress bars
│   ├── prompts.py         # Interactive prompts
│   └── formatters.py      # Output formatting
├── config/
│   ├── __init__.py
│   └── settings.py        # Console configuration
└── utils/
    ├── __init__.py
    └── helpers.py
```

## Command-Line Interface

### CLI Framework: Typer
Using Typer for modern, type-annotated CLI:
- Automatic help generation
- Type validation
- Subcommands and groups
- Completion support

### Main Command Groups

```
cabula-console [OPTIONS] COMMAND [ARGS]...

Commands:
  job         Job management (run, list, status, cancel)
  restore     Restore operations
  status      Show system and component status
  client      Client management
  storage     Storage pool management
  browse      Browse backup catalogs
  config      Configuration management
  schedule    Schedule management
  interactive Launch interactive console
```

## Command Reference

### Job Commands

```bash
# List jobs
cabula-console job list [OPTIONS]
  --client TEXT          Filter by client name
  --status [pending|running|completed|failed]
  --since DATETIME       Jobs since date
  --limit INTEGER        Limit results

# Show job status
cabula-console job status JOB_ID
  --follow              Follow job progress in real-time
  --verbose            Show detailed information

# Run backup job
cabula-console job run [OPTIONS]
  --client TEXT         Client name (required)
  --fileset TEXT        FileSet name (required)
  --pool TEXT           Storage pool name (required)
  --level [full|incremental|differential]
  --wait               Wait for job completion
  --async              Run asynchronously

# Cancel job
cabula-console job cancel JOB_ID

# Show job history
cabula-console job history CLIENT_NAME
  --days INTEGER        Days to look back
  --format [table|json|csv]
```

### Restore Commands

```bash
# Browse backup for restore
cabula-console restore browse [OPTIONS]
  --client TEXT         Client name (required)
  --backup-id INTEGER   Specific backup ID
  --path TEXT          Starting path
  --date DATETIME      Restore as of date

# Restore files
cabula-console restore run [OPTIONS]
  --client TEXT         Source client (required)
  --backup-id INTEGER   Backup ID (required)
  --files TEXT         File patterns to restore
  --target-client TEXT  Where to restore (default: source)
  --target-path TEXT    Target path
  --overwrite          Overwrite existing files

# Search files
cabula-console restore search PATTERN
  --client TEXT        Filter by client
  --since DATE         Only recent backups
```

### Status Commands

```bash
# Director status
cabula-console status director
  --json              Output as JSON

# Client status
cabula-console status client [CLIENT_NAME]
  --all              Show all clients

# Storage status
cabula-console status storage [STORAGE_NAME]
  --all              Show all storage daemons
  --show-pools       Include pool details

# Overall system status
cabula-console status system
  --refresh SECONDS   Auto-refresh interval
```

### Resource Management

```bash
# List clients
cabula-console client list
  --show-offline     Include offline clients

# Show client details
cabula-console client show CLIENT_NAME

# Enable/disable client
cabula-console client enable CLIENT_NAME
cabula-console client disable CLIENT_NAME

# Storage pool management
cabula-console storage list
cabula-console storage show POOL_NAME
cabula-console storage stats POOL_NAME
```

## Interactive Mode

### Launch Interactive Console
```bash
cabula-console interactive
```

### Interactive Features
- Command completion (Tab)
- Command history (Up/Down arrows)
- Syntax highlighting
- Multi-line editing
- Contextual help

### Interactive Commands
```
*> help
Available commands:
  run job              Run a backup job
  status               Show status
  list jobs            List jobs
  list clients         List clients
  cancel <job-id>      Cancel a job
  restore              Start restore wizard
  exit                 Exit console

*> run job client=web-server-1 fileset=system-files level=full
Job submitted: #12345
Status: RUNNING
Progress: [=====>                    ] 25%

*> status
Director: director.example.com:9101 [UP]
Active Jobs: 2
Queued Jobs: 1
Clients: 5 (4 online, 1 offline)
Storage Pools: 3
```

## Implementation

### Main CLI Application (using Typer)

```python
import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(name="cabula-console")
console = Console()

# Job commands
job_app = typer.Typer()
app.add_typer(job_app, name="job")

@job_app.command("list")
def list_jobs(
    client: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 20
):
    """List backup jobs."""
    director = get_director_client()
    jobs = director.list_jobs(
        client=client,
        status=status,
        limit=limit
    )

    # Create rich table
    table = Table(title="Backup Jobs")
    table.add_column("ID", style="cyan")
    table.add_column("Client", style="green")
    table.add_column("Level", style="yellow")
    table.add_column("Status", style="magenta")
    table.add_column("Start Time")
    table.add_column("Files")

    for job in jobs:
        table.add_row(
            str(job.id),
            job.client_name,
            job.level,
            job.status,
            job.start_time.strftime("%Y-%m-%d %H:%M"),
            str(job.files_count)
        )

    console.print(table)

@job_app.command("status")
def job_status(
    job_id: int,
    follow: bool = False,
    verbose: bool = False
):
    """Show job status."""
    director = get_director_client()

    if follow:
        # Real-time status updates
        with console.status(f"Monitoring job #{job_id}..."):
            for status in director.stream_job_status(job_id):
                show_job_status(status, verbose)
    else:
        status = director.get_job_status(job_id)
        show_job_status(status, verbose)

@job_app.command("run")
def run_job(
    client: str = typer.Option(..., help="Client name"),
    fileset: str = typer.Option(..., help="FileSet name"),
    pool: str = typer.Option(..., help="Storage pool name"),
    level: str = typer.Option("full", help="Backup level"),
    wait: bool = False
):
    """Run a backup job."""
    director = get_director_client()

    console.print(f"[bold]Submitting backup job...[/bold]")
    console.print(f"  Client: {client}")
    console.print(f"  FileSet: {fileset}")
    console.print(f"  Pool: {pool}")
    console.print(f"  Level: {level}")

    job = director.submit_backup_job(
        client=client,
        fileset=fileset,
        pool=pool,
        level=level
    )

    console.print(f"[green]Job submitted: #{job.id}[/green]")

    if wait:
        with console.status(f"Waiting for job #{job.id}..."):
            for status in director.stream_job_status(job.id):
                if status.state in ['COMPLETED', 'FAILED']:
                    show_job_status(status, verbose=True)
                    break
```

### Interactive Mode (using prompt_toolkit)

```python
from prompt_toolkit import PromptSession
from prompt_toolkit.completion import WordCompleter
from prompt_toolkit.history import FileHistory

class InteractiveConsole:
    """Interactive console mode."""

    def __init__(self, director_client):
        self.director = director_client
        self.session = PromptSession(
            history=FileHistory('.cabula_history')
        )

        # Command completions
        self.completer = WordCompleter([
            'run job',
            'list jobs',
            'list clients',
            'status',
            'cancel',
            'restore',
            'help',
            'exit'
        ])

    def run(self):
        """Run interactive console."""
        console.print("[bold]Cabula Interactive Console[/bold]")
        console.print("Type 'help' for available commands\n")

        while True:
            try:
                # Get user input
                cmd = self.session.prompt(
                    '*> ',
                    completer=self.completer
                )

                if not cmd:
                    continue

                # Parse and execute command
                self.execute_command(cmd)

            except KeyboardInterrupt:
                continue
            except EOFError:
                break

        console.print("\nGoodbye!")

    def execute_command(self, cmd: str):
        """Execute a console command."""
        parts = cmd.strip().split()
        if not parts:
            return

        command = parts[0].lower()

        if command == 'exit' or command == 'quit':
            raise EOFError

        elif command == 'help':
            self.show_help()

        elif command == 'status':
            self.show_status()

        elif cmd.startswith('run job'):
            self.run_job_interactive(cmd)

        elif cmd.startswith('list jobs'):
            self.list_jobs()

        elif cmd.startswith('list clients'):
            self.list_clients()

        elif cmd.startswith('cancel'):
            job_id = int(parts[1])
            self.cancel_job(job_id)

        else:
            console.print(f"[red]Unknown command: {command}[/red]")
            console.print("Type 'help' for available commands")
```

### Rich UI Components

```python
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.live import Live
from rich.table import Table

def show_job_progress(job_status):
    """Display job progress with rich UI."""
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        console=console
    ) as progress:

        task = progress.add_task(
            f"[cyan]Job #{job_status.id}",
            total=job_status.total_files
        )

        for update in director.stream_job_status(job_status.id):
            progress.update(
                task,
                completed=update.files_completed,
                description=f"[cyan]Job #{update.id} - {update.state}"
            )

            if update.state in ['COMPLETED', 'FAILED']:
                break

def show_status_dashboard():
    """Show live system status dashboard."""
    table = Table(title="Cabula Status Dashboard")
    table.add_column("Component")
    table.add_column("Status")
    table.add_column("Details")

    with Live(table, refresh_per_second=1) as live:
        while True:
            status = director.get_director_status()

            # Update table
            table = create_status_table(status)
            live.update(table)

            time.sleep(1)
```

## Configuration

### Console Configuration File
```yaml
# ~/.cabula/console.yaml

director:
  address: director.example.com
  port: 9101

# Security
tls:
  enabled: true
  cert_file: ~/.cabula/console-cert.pem
  key_file: ~/.cabula/console-key.pem
  ca_file: ~/.cabula/ca-cert.pem

# Authentication
auth:
  method: token  # or certificate
  token: ${CABULA_TOKEN}

# Output preferences
output:
  format: table  # table, json, yaml, csv
  color: true
  paging: auto   # auto, always, never

# Interactive mode
interactive:
  history_file: ~/.cabula/history
  auto_complete: true
  syntax_highlight: true
```

## gRPC Client

```python
import grpc
from typing import Iterator
from cabula.proto import director_pb2, director_pb2_grpc

class DirectorClient:
    """gRPC client for Director communication."""

    def __init__(self, address: str, port: int, tls_config: Optional[TLSConfig] = None):
        self.address = address
        self.port = port

        # Create channel
        if tls_config:
            credentials = grpc.ssl_channel_credentials(
                root_certificates=tls_config.ca_cert,
                private_key=tls_config.key,
                certificate_chain=tls_config.cert
            )
            self.channel = grpc.secure_channel(
                f"{address}:{port}",
                credentials
            )
        else:
            self.channel = grpc.insecure_channel(f"{address}:{port}")

        self.stub = director_pb2_grpc.ConsoleServiceStub(self.channel)

    def submit_backup_job(
        self,
        client: str,
        fileset: str,
        pool: str,
        level: str
    ) -> Job:
        """Submit a backup job."""
        request = director_pb2.BackupJobRequest(
            client_name=client,
            fileset_name=fileset,
            pool_name=pool,
            level=level
        )

        response = self.stub.SubmitBackupJob(request)
        return Job.from_proto(response)

    def stream_job_status(self, job_id: int) -> Iterator[JobStatus]:
        """Stream job status updates."""
        request = director_pb2.JobUpdateRequest(job_id=job_id)

        for update in self.stub.StreamJobUpdates(request):
            yield JobStatus.from_proto(update)

    def list_jobs(
        self,
        client: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 100
    ) -> List[Job]:
        """List jobs."""
        request = director_pb2.ListJobsRequest(
            client_name=client,
            status=status,
            limit=limit
        )

        jobs = []
        for job_info in self.stub.ListJobs(request):
            jobs.append(Job.from_proto(job_info))

        return jobs
```

## Output Formats

### Table Format (default)
```
┏━━━━━┳━━━━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━━━━━━━━┳━━━━━━━┓
┃ ID  ┃ Client       ┃ Level      ┃ Status   ┃ Start Time     ┃ Files ┃
┡━━━━━╇━━━━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━━━━━━━━╇━━━━━━━┩
│ 123 │ web-server-1 │ FULL       │ COMPLETE │ 2024-01-15 ... │ 5432  │
│ 124 │ db-server-1  │ INCREMENT  │ RUNNING  │ 2024-01-16 ... │ 234   │
└─────┴──────────────┴────────────┴──────────┴────────────────┴───────┘
```

### JSON Format
```json
{
  "jobs": [
    {
      "id": 123,
      "client": "web-server-1",
      "level": "FULL",
      "status": "COMPLETED",
      "start_time": "2024-01-15T02:00:00Z",
      "files_count": 5432
    }
  ]
}
```

### CSV Format
```csv
id,client,level,status,start_time,files_count
123,web-server-1,FULL,COMPLETED,2024-01-15T02:00:00Z,5432
124,db-server-1,INCREMENTAL,RUNNING,2024-01-16T02:00:00Z,234
```

## Error Handling

```python
from rich.console import Console
import grpc

console = Console()

def handle_grpc_error(func):
    """Decorator for handling gRPC errors."""
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except grpc.RpcError as e:
            if e.code() == grpc.StatusCode.UNAVAILABLE:
                console.print("[red]Error: Director is unavailable[/red]")
            elif e.code() == grpc.StatusCode.UNAUTHENTICATED:
                console.print("[red]Error: Authentication failed[/red]")
            elif e.code() == grpc.StatusCode.NOT_FOUND:
                console.print("[red]Error: Resource not found[/red]")
            else:
                console.print(f"[red]Error: {e.details()}[/red]")
            raise typer.Exit(1)
        except Exception as e:
            console.print(f"[red]Unexpected error: {e}[/red]")
            raise typer.Exit(1)

    return wrapper
```

## Testing Console

### Unit Tests
```python
import pytest
from unittest.mock import Mock
from cabula.console.cli.commands import jobs

def test_list_jobs():
    """Test job listing command."""
    mock_director = Mock()
    mock_director.list_jobs.return_value = [
        Job(id=1, client="test-client", status="COMPLETED")
    ]

    # Test command
    result = list_jobs(client="test-client")
    assert len(result) == 1
```

### Integration Tests
```python
def test_submit_and_monitor_job():
    """Test job submission and monitoring."""
    console = Console()
    director = DirectorClient("localhost:9101")

    # Submit job
    job = director.submit_backup_job(
        client="test-client",
        fileset="test-files",
        pool="test-pool",
        level="full"
    )

    assert job.id > 0
    assert job.status == "PENDING"

    # Monitor job
    for status in director.stream_job_status(job.id):
        console.print(f"Job status: {status.state}")
        if status.state in ['COMPLETED', 'FAILED']:
            break
```

## Next Steps

1. Implement basic CLI with Typer
2. Create gRPC client for Director
3. Add job management commands
4. Build interactive mode with prompt_toolkit
5. Add rich UI components
6. Implement restore wizard
7. Add output formatting (JSON, CSV, YAML)
8. Create comprehensive help and documentation
