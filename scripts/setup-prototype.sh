#!/bin/bash
set -e

echo "=== Setting up Cabula Prototype ==="

# Install dependencies
echo "Installing Python dependencies..."
pip install -q grpcio grpcio-tools protobuf typer rich pyyaml

# Compile proto files
echo "Compiling Protocol Buffers..."
python -m grpc_tools.protoc \
    -I proto \
    --python_out=cabula/proto \
    --grpc_python_out=cabula/proto \
    --pyi_out=cabula/proto \
    proto/prototype.proto

echo "✓ Prototype setup complete!"
echo ""
echo "Next steps:"
echo "  1. Run Director: python -m cabula.director.prototype_server"
echo "  2. Run Console: python -m cabula.console.prototype_client"
