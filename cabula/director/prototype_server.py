#!/usr/bin/env python3
"""
Prototype Director Server - gRPC Demo

This is a simple Director daemon to demonstrate gRPC communication.
It provides:
- Ping/pong functionality
- Streaming heartbeat messages
- Status reporting
"""

import logging
import time
from concurrent import futures

import grpc
from cabula.proto import prototype_pb2, prototype_pb2_grpc

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DirectorServicer(prototype_pb2_grpc.DirectorServiceServicer):
    """
    Director gRPC service implementation.
    """

    def __init__(self):
        self.start_time = time.time()
        self.active_jobs = 0
        self.queued_jobs = 0
        self.total_jobs = 0
        logger.info("Director service initialized")

    def Ping(self, request, context):
        """
        Simple ping/pong to test connectivity.
        """
        logger.info(f"Ping received: {request.message}")

        response = prototype_pb2.PingResponse(
            message=f"Pong! You said: '{request.message}'",
            timestamp=int(time.time())
        )

        return response

    def StreamHeartbeat(self, request, context):
        """
        Stream heartbeat messages at regular intervals.
        This demonstrates server-side streaming.
        """
        interval = request.interval_seconds if request.interval_seconds > 0 else 5
        logger.info(f"Starting heartbeat stream with interval={interval}s")

        try:
            while context.is_active():
                # Create heartbeat message
                heartbeat = prototype_pb2.HeartbeatMessage(
                    timestamp=int(time.time()),
                    status="healthy",
                    active_jobs=self.active_jobs,
                    queued_jobs=self.queued_jobs
                )

                yield heartbeat
                logger.debug(f"Sent heartbeat: active={self.active_jobs}, queued={self.queued_jobs}")

                # Wait for next interval
                time.sleep(interval)

                # Simulate job activity (for demo purposes)
                if self.queued_jobs > 0:
                    self.queued_jobs -= 1
                    self.active_jobs += 1
                elif self.active_jobs > 0:
                    self.active_jobs -= 1
                    self.total_jobs += 1
                else:
                    # Add some random jobs
                    import random
                    if random.random() > 0.7:
                        self.queued_jobs = random.randint(1, 5)

        except Exception as e:
            logger.error(f"Heartbeat stream error: {e}")
            context.abort(grpc.StatusCode.INTERNAL, str(e))

    def GetStatus(self, request, context):
        """
        Get current Director status.
        """
        uptime = int(time.time() - self.start_time)

        response = prototype_pb2.StatusResponse(
            version="0.1.0-prototype",
            uptime_seconds=uptime,
            status="running",
            active_jobs=self.active_jobs,
            total_jobs=self.total_jobs
        )

        logger.info(f"Status request: uptime={uptime}s, jobs={self.total_jobs}")
        return response


def serve(port: int = 9101):
    """
    Start the gRPC server.
    """
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))

    # Add our service
    prototype_pb2_grpc.add_DirectorServiceServicer_to_server(
        DirectorServicer(), server
    )

    # Bind to port
    server.add_insecure_port(f'[::]:{port}')

    # Start server
    server.start()
    logger.info(f"✓ Director server started on port {port}")
    logger.info(f"  - Ready to accept connections")
    logger.info(f"  - Press Ctrl+C to stop")

    # Keep running
    server.wait_for_termination()


def main():
    """
    Main entry point.
    """
    import argparse

    parser = argparse.ArgumentParser(description='Cabula Director Prototype')
    parser.add_argument('--port', type=int, default=9101, help='Port to listen on')
    parser.add_argument('--debug', action='store_true', help='Enable debug logging')

    args = parser.parse_args()

    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)

    logger.info("=" * 60)
    logger.info("Cabula Director Prototype Server")
    logger.info("=" * 60)

    try:
        serve(args.port)
    except KeyboardInterrupt:
        logger.info("\nShutting down gracefully...")
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        return 1

    return 0


if __name__ == '__main__':
    exit(main())
