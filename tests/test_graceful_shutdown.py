#!/usr/bin/env python3
"""
Script for testing graceful shutdown.
Run the server in one terminal, and this script in another.
"""
import asyncio
import websockets
import sys
import signal

clients = []
running = True

def signal_handler(sig, frame):
    global running
    print("\n✓ Received termination signal. Closing connections...")
    running = False

signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

async def connect_client(client_id):
    """Connect a single client"""
    uri = "ws://localhost:8000/ws"
    try:
        async with websockets.connect(uri) as websocket:
            print(f"✓ Client {client_id} connected")
            clients.append(websocket)
            
            # Wait for messages
            while running:
                try:
                    message = await asyncio.wait_for(websocket.recv(), timeout=1.0)
                    print(f"  Client {client_id} received: {message[:50]}...")
                except asyncio.TimeoutError:
                    continue
                except websockets.exceptions.ConnectionClosed:
                    print(f"  Client {client_id} disconnected by server")
                    break
                    
    except ConnectionRefusedError:
        print(f"✗ Error: Server is not available for client {client_id}")
    except Exception as e:
        print(f"✗ Client {client_id} error: {e}")

async def main():
    """Main function"""
    num_clients = 3
    
    print("=" * 60)
    print("Graceful Shutdown Test")
    print("=" * 60)
    print(f"\nConnecting {num_clients} clients to ws://localhost:8000/ws")
    print("After all clients are connected:")
    print("  1. Press Ctrl+C in the terminal with the server")
    print("  2. Observe the server logs")
    print("  3. The server should wait for all clients to disconnect")
    print("\nPress Ctrl+C here to exit\n")
    
    # Connect multiple clients
    tasks = [connect_client(i+1) for i in range(num_clients)]
    await asyncio.gather(*tasks)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n✓ Test completed")
