#!/usr/bin/env python3
"""Simple test script for WebSocket connection verification"""
import asyncio
import websockets
import sys

async def test_websocket():
    uri = "ws://localhost:8000/ws"
    try:
        print(f"Connecting to {uri}...")
        async with websockets.connect(uri) as websocket:
            print("✓ Connected successfully!")
            print("Waiting for messages (press Ctrl+C to exit)...")
            try:
                for i in range(5):
                    message = await websocket.recv()
                    print(f"Received message {i+1}: {message}")
            except (KeyboardInterrupt, asyncio.CancelledError):
                print("\n✓ Exiting...")
    except ConnectionRefusedError:
        print("✗ Error: Server is not available. Make sure the server is running.")
        sys.exit(1)
    except Exception as e:
        print(f"✗ Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    try:
        asyncio.run(test_websocket())
    except KeyboardInterrupt:
        print("\n✓ Test interrupted by user")
        sys.exit(0)
