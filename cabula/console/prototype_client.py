#!/usr/bin/env python3
"""
Prototype Console Client - gRPC Demo

Simple console client to test gRPC communication with Director.
Demonstrates:
- Simple request/response (Ping)
- Streaming (Heartbeat)
- Status queries
"""

import logging
import time
from typing import Optional

import grpc
from rich.console import Console
from rich.live import Live
from rich.table import Table
from rich.panel import Panel
from rich.layout import Layout

from cabula.proto import prototype_pb2, prototype_pb2_grpc

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Rich console for beautiful output
console = Console()


class DirectorClient:
    """
    gRPC client for connecting to Director.
    """

    def __init__(self, address: str = 'localhost:9101'):
        self.address = address
        self.channel: Optional[grpc.Channel] = None
        self.stub: Optional[prototype_pb2_grpc.DirectorServiceStub] = None

    def connect(self):
        """
        Connect to Director.
        """
        console.print(f"[cyan]Connecting to Director at {self.address}...[/cyan]")

        try:
            # Create channel
            self.channel = grpc.insecure_channel(self.address)

            # Create stub
            self.stub = prototype_pb2_grpc.DirectorServiceStub(self.channel)

            # Test connection with ping
            response = self.stub.Ping(
                prototype_pb2.PingRequest(message="Connection test")
            )

            console.print(f"[green]✓ Connected to Director![/green]")
            console.print(f"  Response: {response.message}")

            return True

        except grpc.RpcError as e:
            console.print(f"[red]✗ Connection failed: {e.details()}[/red]")
            return False

    def ping(self, message: str = "Hello"):
        """
        Send a ping message.
        """
        if not self.stub:
            console.print("[red]Not connected![/red]")
            return

        try:
            response = self.stub.Ping(
                prototype_pb2.PingRequest(message=message)
            )

            console.print(Panel(
                f"[green]{response.message}[/green]\n"
                f"Timestamp: {response.timestamp}",
                title="Ping Response",
                border_style="green"
            ))

        except grpc.RpcError as e:
            console.print(f"[red]Ping failed: {e.details()}[/red]")

    def get_status(self):
        """
        Get Director status.
        """
        if not self.stub:
            console.print("[red]Not connected![/red]")
            return

        try:
            response = self.stub.GetStatus(prototype_pb2.StatusRequest())

            # Create status table
            table = Table(title="Director Status", show_header=False)
            table.add_column("Property", style="cyan")
            table.add_column("Value", style="green")

            table.add_row("Version", response.version)
            table.add_row("Status", response.status)
            table.add_row("Uptime", f"{response.uptime_seconds} seconds")
            table.add_row("Active Jobs", str(response.active_jobs))
            table.add_row("Total Jobs", str(response.total_jobs))

            console.print(table)

        except grpc.RpcError as e:
            console.print(f"[red]Status request failed: {e.details()}[/red]")

    def monitor_heartbeat(self, interval: int = 2, duration: int = 30):
        """
        Monitor heartbeat stream from Director.
        Demonstrates server-side streaming.
        """
        if not self.stub:
            console.print("[red]Not connected![/red]")
            return

        console.print(f"[cyan]Starting heartbeat monitor (interval={interval}s, duration={duration}s)...[/cyan]")
        console.print("[yellow]Press Ctrl+C to stop[/yellow]\n")

        try:
            # Request heartbeat stream
            request = prototype_pb2.HeartbeatRequest(interval_seconds=interval)
            heartbeats = self.stub.StreamHeartbeat(request)

            start_time = time.time()
            count = 0

            # Create live table
            def generate_table(heartbeat):
                table = Table(title=f"Heartbeat Monitor (#{count})")
                table.add_column("Property", style="cyan")
                table.add_column("Value", style="green")

                table.add_row("Timestamp", str(heartbeat.timestamp))
                table.add_row("Status", heartbeat.status)
                table.add_row("Active Jobs", str(heartbeat.active_jobs))
                table.add_row("Queued Jobs", str(heartbeat.queued_jobs))
                table.add_row("Elapsed", f"{int(time.time() - start_time)}s")

                return table

            # Stream heartbeats
            with Live(console=console, refresh_per_second=4) as live:
                for heartbeat in heartbeats:
                    count += 1

                    # Update display
                    live.update(generate_table(heartbeat))

                    logger.debug(f"Heartbeat {count}: {heartbeat.status}, "
                               f"active={heartbeat.active_jobs}, "
                               f"queued={heartbeat.queued_jobs}")

                    # Stop after duration
                    if time.time() - start_time > duration:
                        console.print(f"\n[yellow]Stopping after {duration}s[/yellow]")
                        break

            console.print(f"\n[green]✓ Received {count} heartbeats[/green]")

        except grpc.RpcError as e:
            console.print(f"\n[red]Heartbeat stream error: {e.details()}[/red]")
        except KeyboardInterrupt:
            console.print(f"\n[yellow]Heartbeat monitoring stopped by user[/yellow]")

    def close(self):
        """
        Close connection to Director.
        """
        if self.channel:
            self.channel.close()
            console.print("[yellow]Connection closed[/yellow]")


def interactive_menu(client: DirectorClient):
    """
    Interactive menu for testing.
    """
    while True:
        console.print("\n" + "=" * 60)
        console.print("[bold cyan]Cabula Console Prototype - Main Menu[/bold cyan]")
        console.print("=" * 60)
        console.print("1. Ping Director")
        console.print("2. Get Status")
        console.print("3. Monitor Heartbeat (30s)")
        console.print("4. Custom Ping Message")
        console.print("5. Exit")
        console.print()

        choice = console.input("[cyan]Select option [1-5]:[/cyan] ").strip()

        if choice == '1':
            client.ping()
        elif choice == '2':
            client.get_status()
        elif choice == '3':
            client.monitor_heartbeat(interval=2, duration=30)
        elif choice == '4':
            msg = console.input("[cyan]Enter message:[/cyan] ")
            client.ping(msg)
        elif choice == '5':
            break
        else:
            console.print("[red]Invalid choice![/red]")


def main():
    """
    Main entry point.
    """
    import argparse

    parser = argparse.ArgumentParser(description='Cabula Console Prototype')
    parser.add_argument('--director', default='localhost:9101',
                       help='Director address (default: localhost:9101)')
    parser.add_argument('--debug', action='store_true',
                       help='Enable debug logging')

    # Commands
    subparsers = parser.add_subparsers(dest='command', help='Command to execute')

    # Ping command
    ping_parser = subparsers.add_parser('ping', help='Send ping to Director')
    ping_parser.add_argument('message', nargs='?', default='Hello',
                            help='Ping message')

    # Status command
    subparsers.add_parser('status', help='Get Director status')

    # Heartbeat command
    hb_parser = subparsers.add_parser('heartbeat', help='Monitor heartbeat')
    hb_parser.add_argument('--interval', type=int, default=2,
                          help='Heartbeat interval in seconds')
    hb_parser.add_argument('--duration', type=int, default=30,
                          help='Duration to monitor in seconds')

    # Interactive mode
    subparsers.add_parser('interactive', help='Interactive menu')

    args = parser.parse_args()

    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)

    # Print banner
    console.print("\n[bold green]Cabula Console Prototype[/bold green]")
    console.print(f"Director: {args.director}\n")

    # Create client
    client = DirectorClient(args.director)

    # Connect to Director
    if not client.connect():
        return 1

    try:
        # Execute command or interactive mode
        if args.command == 'ping':
            client.ping(args.message)
        elif args.command == 'status':
            client.get_status()
        elif args.command == 'heartbeat':
            client.monitor_heartbeat(args.interval, args.duration)
        elif args.command == 'interactive':
            interactive_menu(client)
        else:
            # Default to interactive
            interactive_menu(client)

    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        logger.error(f"Fatal error: {e}", exc_info=True)
        return 1
    finally:
        client.close()

    return 0


if __name__ == '__main__':
    exit(main())
