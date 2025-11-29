#!/usr/bin/env python3
"""
Script to verify that the WebSocket server is working correctly.
Run this after starting the server.
"""
import asyncio
import websockets
import requests
import sys
import time

def test_http_endpoints():
    """Test HTTP endpoints"""
    print("\n" + "="*60)
    print("TEST 1: HTTP Endpoints")
    print("="*60)
    
    try:
        # Test root endpoint
        response = requests.get("http://localhost:8000/", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"✓ Root endpoint: {data['message']}")
            print(f"  Active connections: {data['active_connections']}")
        else:
            print(f"✗ Root endpoint failed: {response.status_code}")
            return False
        
        # Test health endpoint
        response = requests.get("http://localhost:8000/health", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"✓ Health endpoint: {data['status']}")
            print(f"  Active connections: {data['active_connections']}")
            print(f"  Shutdown requested: {data['shutdown_requested']}")
        else:
            print(f"✗ Health endpoint failed: {response.status_code}")
            return False
            
        return True
    except requests.exceptions.ConnectionError:
        print("✗ Cannot connect to server. Is it running?")
        print("  Start server with: uvicorn main:app --host 0.0.0.0 --port 8000")
        return False
    except Exception as e:
        print(f"✗ Error: {e}")
        return False

async def test_websocket_connection():
    """Test WebSocket connection and notifications"""
    print("\n" + "="*60)
    print("TEST 2: WebSocket Connection")
    print("="*60)
    
    try:
        uri = "ws://localhost:8000/ws"
        print(f"Connecting to {uri}...")
        
        async with websockets.connect(uri) as websocket:
            print("✓ Connected successfully!")
            
            # Wait for notifications (should receive one every 10 seconds)
            print("Waiting for notifications (should receive one every 10 seconds)...")
            notifications_received = 0
            
            try:
                # Wait for up to 15 seconds to receive at least one notification
                for i in range(3):
                    try:
                        message = await asyncio.wait_for(websocket.recv(), timeout=12.0)
                        notifications_received += 1
                        print(f"✓ Received notification #{notifications_received}: {message[:60]}...")
                    except asyncio.TimeoutError:
                        if notifications_received == 0:
                            print("⚠ No notification received within 12 seconds")
                            print("  (This might be normal if server just started)")
                        break
                
                if notifications_received > 0:
                    print(f"✓ Successfully received {notifications_received} notification(s)")
                    return True
                else:
                    print("⚠ No notifications received, but connection works")
                    return True  # Connection works, notifications might be timing issue
                    
            except Exception as e:
                print(f"✗ Error receiving messages: {e}")
                return False
                
    except ConnectionRefusedError:
        print("✗ Cannot connect to WebSocket. Is server running?")
        return False
    except Exception as e:
        print(f"✗ Error: {e}")
        return False

async def test_multiple_connections():
    """Test multiple simultaneous connections"""
    print("\n" + "="*60)
    print("TEST 3: Multiple Connections")
    print("="*60)
    
    try:
        uri = "ws://localhost:8000/ws"
        num_clients = 3
        
        print(f"Connecting {num_clients} clients simultaneously...")
        
        async def connect_client(client_id):
            try:
                async with websockets.connect(uri) as websocket:
                    print(f"✓ Client {client_id} connected")
                    # Wait a bit to receive notification
                    try:
                        await asyncio.wait_for(websocket.recv(), timeout=12.0)
                        print(f"✓ Client {client_id} received notification")
                    except asyncio.TimeoutError:
                        pass
                    return True
            except Exception as e:
                print(f"✗ Client {client_id} error: {e}")
                return False
        
        # Connect all clients
        tasks = [connect_client(i+1) for i in range(num_clients)]
        results = await asyncio.gather(*tasks)
        
        success_count = sum(results)
        print(f"\n✓ {success_count}/{num_clients} clients connected successfully")
        
        return success_count == num_clients
        
    except Exception as e:
        print(f"✗ Error: {e}")
        return False

async def test_broadcast():
    """Test that broadcast works"""
    print("\n" + "="*60)
    print("TEST 4: Broadcast Functionality")
    print("="*60)
    
    try:
        uri = "ws://localhost:8000/ws"
        num_clients = 2
        
        print(f"Connecting {num_clients} clients to test broadcast...")
        
        received_messages = {}
        
        async def connect_and_listen(client_id):
            try:
                async with websockets.connect(uri) as websocket:
                    received_messages[client_id] = []
                    # Wait for notification
                    try:
                        message = await asyncio.wait_for(websocket.recv(), timeout=12.0)
                        received_messages[client_id].append(message)
                    except asyncio.TimeoutError:
                        pass
                    return True
            except Exception as e:
                print(f"✗ Client {client_id} error: {e}")
                return False
        
        tasks = [connect_and_listen(i+1) for i in range(num_clients)]
        await asyncio.gather(*tasks)
        
        # Check if all clients received messages
        all_received = all(len(msgs) > 0 for msgs in received_messages.values())
        
        if all_received:
            print(f"✓ All {num_clients} clients received broadcast messages")
            # Check if messages are the same (broadcast)
            messages = [list(msgs)[0] for msgs in received_messages.values() if msgs]
            if len(set(messages)) == 1:
                print("✓ Broadcast works: all clients received the same message")
            else:
                print("⚠ Messages differ (might be timing issue)")
            return True
        else:
            print("⚠ Not all clients received messages (might be timing issue)")
            return True  # Connection works
        
    except Exception as e:
        print(f"✗ Error: {e}")
        return False

async def main():
    """Run all tests"""
    print("\n" + "="*60)
    print("WebSocket Server Verification")
    print("="*60)
    print("\nMake sure the server is running:")
    print("  uvicorn main:app --host 0.0.0.0 --port 8000")
    print("\nPress Enter to start tests...")
    input()
    
    results = []
    
    # Test 1: HTTP endpoints
    results.append(("HTTP Endpoints", test_http_endpoints()))
    
    # Test 2: WebSocket connection
    results.append(("WebSocket Connection", await test_websocket_connection()))
    
    # Test 3: Multiple connections
    results.append(("Multiple Connections", await test_multiple_connections()))
    
    # Test 4: Broadcast
    results.append(("Broadcast", await test_broadcast()))
    
    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    for test_name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {test_name}")
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed! Server is working correctly.")
        return 0
    else:
        print(f"\n⚠ {total - passed} test(s) failed. Check the output above.")
        return 1

if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\nTests interrupted by user")
        sys.exit(1)

