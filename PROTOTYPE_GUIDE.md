# gRPC Prototype Quick Start Guide

This prototype demonstrates basic gRPC communication between the Director daemon and Console client.

## What's Included

### Components
1. **Director Server** (`cabula/director/prototype_server.py`)
   - gRPC server listening on port 9101
   - Implements Ping, Status, and Heartbeat streaming

2. **Console Client** (`cabula/console/prototype_client.py`)
   - gRPC client that connects to Director
   - Interactive menu and CLI commands
   - Real-time heartbeat monitoring

### Features Demonstrated
- ✅ Request/Response (Ping)
- ✅ Server-side streaming (Heartbeat)
- ✅ Status queries
- ✅ gRPC error handling
- ✅ Rich terminal UI

## Running Locally (Without Docker)

### 1. Setup
```bash
# Run the setup script
./scripts/setup-prototype.sh

# Or manually:
pip install grpcio grpcio-tools protobuf typer rich pyyaml
python -m grpc_tools.protoc -I proto --python_out=cabula/proto --grpc_python_out=cabula/proto proto/prototype.proto
```

### 2. Start Director
```bash
# Terminal 1
python -m cabula.director.prototype_server

# With options:
python -m cabula.director.prototype_server --port 9101 --debug
```

Expected output:
```
============================================================
Cabula Director Prototype Server
============================================================
2024-xx-xx xx:xx:xx - cabula.director.prototype_server - INFO - Director service initialized
2024-xx-xx xx:xx:xx - cabula.director.prototype_server - INFO - ✓ Director server started on port 9101
2024-xx-xx xx:xx:xx - cabula.director.prototype_server - INFO -   - Ready to accept connections
2024-xx-xx xx:xx:xx - cabula.director.prototype_server - INFO -   - Press Ctrl+C to stop
```

### 3. Use Console Client

#### Interactive Mode
```bash
# Terminal 2
python -m cabula.console.prototype_client

# Or specify Director address:
python -m cabula.console.prototype_client --director localhost:9101 interactive
```

#### CLI Commands
```bash
# Simple ping
python -m cabula.console.prototype_client ping "Hello Director"

# Get status
python -m cabula.console.prototype_client status

# Monitor heartbeat (30 seconds)
python -m cabula.console.prototype_client heartbeat

# Custom heartbeat interval
python -m cabula.console.prototype_client heartbeat --interval 5 --duration 60
```

## Running with Docker Compose

### Build and Start Services
```bash
# Build images
docker-compose build

# Start Director in background
docker-compose up -d director

# Check Director logs
docker-compose logs -f director

# Run Console interactively
docker-compose run --rm console
```

### Alternative: Both services together
```bash
# Start Director
docker-compose up -d director

# Wait a moment for Director to start
sleep 2

# Run Console commands
docker-compose run --rm console python -m cabula.console.prototype_client --director director:9101 ping "Hello from Docker"

docker-compose run --rm console python -m cabula.console.prototype_client --director director:9101 status

docker-compose run --rm console python -m cabula.console.prototype_client --director director:9101 heartbeat
```

### Stop Services
```bash
docker-compose down
```

## Testing the Prototype

### Test 1: Basic Connectivity
```bash
# Terminal 1: Start Director
python -m cabula.director.prototype_server

# Terminal 2: Ping test
python -m cabula.console.prototype_client ping
```

Expected: Successful ping/pong response

### Test 2: Status Query
```bash
python -m cabula.console.prototype_client status
```

Expected: Table showing Director version, uptime, and job counts

### Test 3: Heartbeat Streaming
```bash
python -m cabula.console.prototype_client heartbeat --interval 2 --duration 20
```

Expected: Live-updating table showing heartbeat every 2 seconds for 20 seconds

### Test 4: Interactive Mode
```bash
python -m cabula.console.prototype_client interactive
```

Expected: Interactive menu with options 1-5

## Understanding the Code

### Protocol Buffer Definition
See `proto/prototype.proto`:
- Defines the gRPC service `DirectorService`
- Three methods: Ping, StreamHeartbeat, GetStatus
- Message types for requests and responses

### Director Server
See `cabula/director/prototype_server.py`:
- `DirectorServicer` class implements the gRPC service
- `serve()` function starts the gRPC server
- Demonstrates server-side streaming in `StreamHeartbeat()`

### Console Client
See `cabula/console/prototype_client.py`:
- `DirectorClient` class wraps gRPC client
- `monitor_heartbeat()` demonstrates consuming a stream
- Uses Rich library for beautiful terminal output

## Key Concepts Demonstrated

### 1. Request/Response RPC
```python
# Client
response = stub.Ping(PingRequest(message="Hello"))

# Server
def Ping(self, request, context):
    return PingResponse(message="Pong", timestamp=time.time())
```

### 2. Server-Side Streaming
```python
# Client
for heartbeat in stub.StreamHeartbeat(request):
    print(heartbeat)

# Server
def StreamHeartbeat(self, request, context):
    while context.is_active():
        yield HeartbeatMessage(...)
        time.sleep(interval)
```

### 3. Error Handling
```python
try:
    response = stub.Ping(request)
except grpc.RpcError as e:
    print(f"Error: {e.details()}")
```

## Next Steps

After understanding this prototype:

1. **Extend the Protocol**
   - Add more complex message types
   - Implement bidirectional streaming
   - Add authentication

2. **Build Real Services**
   - Implement actual Director logic
   - Add database integration
   - Build Storage daemon
   - Build File daemon

3. **Add Features**
   - TLS/mTLS security
   - Connection pooling
   - Retry logic
   - Health checks

## Troubleshooting

### "Connection refused"
- Ensure Director is running
- Check the port (default 9101)
- Check firewall settings

### "Module not found"
- Run `./scripts/setup-prototype.sh`
- Ensure proto files are compiled
- Check PYTHONPATH

### Import errors for proto files
```bash
# Recompile proto files
python -m grpc_tools.protoc -I proto --python_out=cabula/proto --grpc_python_out=cabula/proto proto/prototype.proto
```

## Cleaning Up

```bash
# Stop Docker containers
docker-compose down

# Remove generated proto files
rm cabula/proto/prototype_pb2*.py

# Reset state
make clean
```

## Resources

- [gRPC Python Quickstart](https://grpc.io/docs/languages/python/quickstart/)
- [gRPC Python Basics](https://grpc.io/docs/languages/python/basics/)
- [Protocol Buffers Guide](https://protobuf.dev/programming-guides/proto3/)

---

**Prototype Status**: Ready to run! 🚀

Try it out:
```bash
# Terminal 1
python -m cabula.director.prototype_server

# Terminal 2
python -m cabula.console.prototype_client interactive
```
