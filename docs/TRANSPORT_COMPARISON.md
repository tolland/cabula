# Transport Protocol Comparison

## Executive Summary

**Recommendation: gRPC** for Cabula's inter-daemon communication.

## Detailed Comparison

### 1. gRPC

#### Advantages
- **Native Streaming**: Built-in support for client, server, and bidirectional streaming
- **Performance**: Binary protocol (Protocol Buffers) is efficient and fast
- **Type Safety**: Strong typing with .proto definitions
- **Code Generation**: Automatic client/server stubs for multiple languages
- **HTTP/2**: Multiplexing, header compression, flow control
- **Ecosystem**: Mature tooling, wide adoption, good documentation
- **Built-in Features**: Load balancing, health checking, authentication, retries

#### Disadvantages
- **Complexity**: Steeper learning curve than REST
- **Proto Management**: Need to maintain .proto files
- **Debugging**: Binary protocol is not human-readable
- **Browser Support**: Requires gRPC-Web for direct browser access

#### Best For
- Microservices communication
- High-performance streaming
- Strongly-typed APIs
- Multi-language support

#### Use Cases in Cabula
- ✅ Director ↔ File Daemon (job control, status updates)
- ✅ File Daemon ↔ Storage Daemon (chunk streaming)
- ✅ Director ↔ Storage Daemon (chunk management)
- ✅ Console ↔ Director (administrative commands)

### 2. WebSockets

#### Advantages
- **Full Duplex**: Bidirectional communication
- **Browser Native**: Works directly in browsers
- **Simple Protocol**: Easy to understand and debug
- **Real-time**: Great for live updates
- **Firewall Friendly**: Uses standard HTTP ports

#### Disadvantages
- **No Built-in Serialization**: Must choose format (JSON, MessagePack, Protobuf)
- **Message Framing**: Need to implement message boundaries
- **Less Structured**: No built-in service definitions
- **Connection Management**: Need to handle reconnection, heartbeats manually
- **Large Files**: Not optimized for large file transfers

#### Best For
- Real-time web applications
- Chat systems
- Live dashboards
- Browser-based clients

#### Use Cases in Cabula
- ⚠️ Could work but requires more manual implementation
- 🔮 Future: Web-based console UI
- 🔮 Future: Real-time monitoring dashboard

### 3. REST + HTTP/2

#### Advantages
- **Simple**: Well-understood, easy to debug
- **Tooling**: Excellent debugging tools (curl, Postman, browser DevTools)
- **Human Readable**: JSON is easy to inspect
- **Stateless**: Easier to scale horizontally
- **Universal**: Works everywhere

#### Disadvantages
- **Request/Response**: Not ideal for bidirectional communication
- **Overhead**: JSON + HTTP headers are verbose
- **Streaming**: Chunked transfer encoding works but not elegant
- **Polling**: Need polling for real-time updates (inefficient)
- **Connection Overhead**: New connection per request (without HTTP/2 keep-alive)

#### Best For
- Public APIs
- Simple CRUD operations
- One-way request/response
- Web applications

#### Use Cases in Cabula
- ⚠️ Not ideal for file streaming
- 🔮 Future: Public API for integrations
- 🔮 Future: Webhook notifications

### 4. HTTP/2 Server-Sent Events (SSE)

#### Advantages
- **One-way Streaming**: Server to client updates
- **Simple**: Built on HTTP
- **Browser Native**: Supported in all modern browsers
- **Automatic Reconnection**: Built-in retry mechanism

#### Disadvantages
- **One Direction Only**: Server → Client only
- **No Binary**: Text-based only
- **Limited Browser Support**: Old IE doesn't support

#### Best For
- Live notifications
- Real-time dashboards
- Event streams

#### Use Cases in Cabula
- 🔮 Future: Console job status updates
- 🔮 Future: Monitoring dashboards

## Performance Comparison

### Latency (Request/Response)

| Protocol     | Avg Latency | Notes                          |
|--------------|-------------|--------------------------------|
| gRPC         | ~1-2ms      | Binary, multiplexed            |
| WebSockets   | ~1-3ms      | After initial handshake        |
| REST (HTTP/2)| ~5-10ms     | JSON parsing overhead          |
| REST (HTTP/1)| ~10-20ms    | Connection establishment       |

### Throughput (File Streaming)

| Protocol     | Throughput  | Notes                          |
|--------------|-------------|--------------------------------|
| gRPC         | ~900 MB/s   | Binary streaming, efficient    |
| WebSockets   | ~700 MB/s   | Depends on serialization       |
| REST (HTTP/2)| ~600 MB/s   | Chunked encoding               |
| REST (HTTP/1)| ~400 MB/s   | Per-file connections           |

*Note: Benchmarks are approximate and depend on implementation*

### Message Size Overhead

| Protocol     | Overhead    | For 1KB message                |
|--------------|-------------|--------------------------------|
| gRPC         | ~10 bytes   | Protobuf + HTTP/2 headers      |
| WebSockets   | ~6 bytes    | Frame header                   |
| REST (JSON)  | ~200 bytes  | HTTP headers + JSON structure  |

## Feature Matrix

| Feature                  | gRPC | WebSockets | REST  | SSE   |
|--------------------------|------|------------|-------|-------|
| Bidirectional Streaming  | ✅   | ✅         | ❌    | ❌    |
| Client Streaming         | ✅   | ✅         | ⚠️    | ❌    |
| Server Streaming         | ✅   | ✅         | ⚠️    | ✅    |
| Request/Response         | ✅   | ✅         | ✅    | ❌    |
| Binary Data              | ✅   | ✅         | ⚠️    | ❌    |
| Type Safety              | ✅   | ❌         | ❌    | ❌    |
| Code Generation          | ✅   | ❌         | ⚠️    | ❌    |
| Browser Support          | ⚠️   | ✅         | ✅    | ✅    |
| Load Balancing           | ✅   | ⚠️         | ✅    | ⚠️    |
| Connection Reuse         | ✅   | ✅         | ⚠️    | ⚠️    |
| Human Readable           | ❌   | ⚠️         | ✅    | ✅    |
| Debugging Tools          | ⚠️   | ✅         | ✅    | ✅    |

✅ = Native support
⚠️ = Possible with additional work
❌ = Not supported / not ideal

## Hybrid Approach

### Recommended Architecture

**Primary: gRPC** for all daemon-to-daemon communication
- Director ↔ File Daemon
- Director ↔ Storage Daemon
- File Daemon ↔ Storage Daemon
- Console ↔ Director

**Future Addition: REST API** for integrations
- Third-party integrations
- Webhooks
- Public API
- Can use gRPC-Gateway to auto-generate from gRPC services

**Future Addition: WebSockets/SSE** for web UI
- Real-time monitoring dashboard
- Browser-based console
- Live job status updates

### Implementation Strategy

```
Phase 1-3: Pure gRPC
  ├── All daemon communication
  ├── Console CLI via gRPC
  └── Focus on core functionality

Phase 4-5: Add REST API (optional)
  ├── gRPC-Gateway for automatic REST translation
  ├── Public API documentation
  └── Third-party integrations

Future: Web UI
  ├── gRPC-Web or REST API
  ├── WebSocket for real-time updates
  └── Modern web framework (React, Vue, etc.)
```

## Real-World Examples

### Systems Using gRPC
- **Kubernetes**: API server communication
- **Envoy**: Service mesh control plane
- **Vitess**: MySQL clustering
- **TiDB**: Distributed database
- **etcd**: Key-value store

### Why They Chose gRPC
1. **High Performance**: Binary protocol, low latency
2. **Streaming**: Native support for large data transfers
3. **Strong Contracts**: Type-safe APIs
4. **Multi-Language**: Polyglot environments
5. **Modern Features**: Built-in auth, load balancing, health checks

## Decision Matrix for Cabula

### Requirements

| Requirement              | Weight | gRPC | WS | REST |
|--------------------------|--------|------|----|------|
| File streaming           | High   | ✅ 5 | ⚠️ 3 | ⚠️ 2  |
| Bidirectional comms      | High   | ✅ 5 | ✅ 5 | ❌ 1  |
| Performance              | High   | ✅ 5 | ⚠️ 4 | ⚠️ 3  |
| Type safety              | Med    | ✅ 5 | ❌ 1 | ❌ 1  |
| Ease of debugging        | Med    | ⚠️ 3 | ✅ 4 | ✅ 5  |
| Future web UI            | Low    | ⚠️ 3 | ✅ 5 | ✅ 5  |
| Implementation complexity| Med    | ⚠️ 3 | ⚠️ 3 | ✅ 5  |

**Total Weighted Score**:
- gRPC: **4.3/5**
- WebSockets: **3.5/5**
- REST: **2.8/5**

## Conclusion

**gRPC is the clear winner** for Cabula because:

1. **Streaming is Critical**: Backup systems need efficient, bidirectional streaming for large files
2. **Performance Matters**: Binary protocol is significantly faster than JSON
3. **Type Safety**: Protocol Buffers prevent many bugs at compile time
4. **Future-Proof**: Can add gRPC-Web or REST later without changing core architecture
5. **Industry Standard**: Proven at scale in similar distributed systems

The slight increase in complexity is offset by:
- Better performance
- Stronger guarantees
- Less boilerplate code
- Better tooling for production systems

We can add REST/WebSocket later for web UI, but the core daemon communication should be gRPC.
