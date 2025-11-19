FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY cabula/ ./cabula/
COPY proto/ ./proto/

# Compile Protocol Buffers
RUN python -m grpc_tools.protoc \
    -I proto \
    --python_out=cabula/proto \
    --grpc_python_out=cabula/proto \
    --pyi_out=cabula/proto \
    proto/prototype.proto

# Set Python path
ENV PYTHONPATH=/app

# Default command (can be overridden)
CMD ["python", "-m", "cabula.director.prototype_server"]
