# WebSocket Server on FastAPI

WebSocket server built with FastAPI that supports sending real-time notifications to connected clients. The server includes a graceful shutdown mechanism that ensures the service only stops when there are no active WebSocket connections or 30 minutes have passed since the shutdown signal was received.

## Requirements

### 1. WebSocket Server
- ✅ Use FastAPI to create a WebSocket endpoint (/ws)
- ✅ Track active WebSocket connections
- ✅ Send a test notification (e.g., every 10 seconds or on demand) to all active clients

### 2. Connection Management
- ✅ Implement a system to track connected clients
- ✅ Remove clients when they disconnect
- ✅ Allow broadcasting messages to all connected clients

### 3. Graceful Shutdown
- ✅ On receiving a SIGTERM or SIGINT signal:
  - Wait until all active WebSocket clients have disconnected OR
  - Force shutdown after 30 minutes, whichever happens first
- ✅ Log the shutdown progress (e.g., connection count, remaining time)
- ✅ Handle case when number of uvicorn workers more than 1

## Setup Instructions

### Prerequisites
- Python 3.8 or higher
- pip (Python package manager)

### Installation

1. **Clone or navigate to the project directory:**
```bash
cd websocket_server_on_fastapi
```

2. **Create a virtual environment (recommended):**
```bash
python -m venv venv
```

3. **Activate the virtual environment:**
   - On macOS/Linux:
     ```bash
     source venv/bin/activate
     ```
   - On Windows:
     ```bash
     venv\Scripts\activate
     ```

4. **Install dependencies:**
```bash
pip install -r requirements.txt
```

5. **Run the server:**
```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

For production with multiple workers:
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

## How to Test the WebSocket Endpoint

### Method 1: Using the Provided Test Script

1. **Start the server** (in one terminal):
```bash
source venv/bin/activate
uvicorn main:app --host 0.0.0.0 --port 8000
```

2. **Run the test script** (in another terminal):
```bash
source venv/bin/activate
python tests/test_websocket.py
```

The script will connect to the WebSocket server and display notifications received every 10 seconds.

### Method 2: Using Python with websockets library

```python
import asyncio
import websockets

async def test():
    uri = "ws://localhost:8000/ws"
    async with websockets.connect(uri) as websocket:
        print("Connected!")
        for i in range(5):
            message = await websocket.recv()
            print(f"Received: {message}")

asyncio.run(test())
```

### Method 3: Using JavaScript (Browser Console)

Open your browser's developer console and run:

```javascript
const ws = new WebSocket('ws://localhost:8000/ws');
ws.onmessage = (event) => {
    console.log('Received:', event.data);
};
ws.onopen = () => {
    console.log('Connected to WebSocket server');
};
ws.onerror = (error) => {
    console.error('WebSocket error:', error);
};
```

### Method 4: Using wscat (Command Line Tool)

1. **Install wscat globally:**
```bash
npm install -g wscat
```

2. **Connect to the server:**
```bash
wscat -c ws://localhost:8000/ws
```

### Testing Health Endpoint

You can also check the server status using the health endpoint:

```bash
curl http://localhost:8000/health
```

Response:
```json
{
  "status": "healthy",
  "active_connections": 0,
  "shutdown_requested": false
}
```

## Explanation of Graceful Shutdown Logic

The server implements a sophisticated graceful shutdown mechanism that ensures data integrity and proper connection handling:

### How It Works

1. **Signal Detection:**
   - The server listens for `SIGTERM` (termination signal) and `SIGINT` (interrupt signal, e.g., Ctrl+C)
   - When a signal is received, the graceful shutdown process is initiated

2. **Shutdown Initiation:**
   - The server sets `shutdown_requested = True`, preventing new WebSocket connections
   - All existing clients receive a notification: "Server is shutting down. Please disconnect."
   - Background notification tasks are cancelled

3. **Waiting for Clients:**
   - The server enters a waiting loop that checks every 5 seconds:
     - Current number of active connections
     - Elapsed time since shutdown started
     - Remaining time until forced shutdown (30 minutes)

4. **Logging Progress:**
   - Every 5 seconds, the server logs:
     ```
     Waiting for clients to disconnect. 
     Active: <count>, 
     Elapsed: <seconds>s, 
     Remaining: <seconds>s
     ```

5. **Completion Conditions:**
   - **Success:** All clients disconnect naturally → Server shuts down immediately
   - **Timeout:** 30 minutes pass with active connections → Server forces shutdown

6. **Multi-Worker Support:**
   - When running with multiple uvicorn workers (e.g., `--workers 4`), each worker:
     - Has its own `ConnectionManager` instance
     - Tracks only its own WebSocket connections
     - Performs graceful shutdown independently
   - This ensures that each worker waits for its own clients to disconnect before shutting down

### Example Shutdown Log Output

```
2025-11-27 21:15:00,000 - main - INFO - Received signal 2. Initiating graceful shutdown...
2025-11-27 21:15:00,001 - main - INFO - Graceful shutdown initiated. Active connections: 3
2025-11-27 21:15:05,002 - main - INFO - Waiting for clients to disconnect. Active: 2, Elapsed: 5.0s, Remaining: 1795.0s
2025-11-27 21:15:10,003 - main - INFO - Waiting for clients to disconnect. Active: 1, Elapsed: 10.0s, Remaining: 1790.0s
2025-11-27 21:15:12,500 - main - INFO - Client disconnected. Total connections: 0
2025-11-27 21:15:12,501 - main - INFO - Graceful shutdown complete. All clients disconnected or timeout reached.
```

### Key Features

- **Non-blocking:** Uses async/await for efficient resource management
- **Timeout Protection:** Prevents indefinite waiting (30-minute maximum)
- **Client Notification:** Informs clients about shutdown so they can disconnect gracefully
- **Progress Tracking:** Detailed logging for monitoring shutdown progress
- **Worker Isolation:** Each uvicorn worker handles its own connections independently

## Project Structure

```
websocket_server_on_fastapi/
├── main.py              # Main FastAPI application with WebSocket endpoint
├── requirements.txt     # Python dependencies
├── tests/               # Test scripts
│   ├── __init__.py
│   ├── test_websocket.py    # Test script for WebSocket connections
│   ├── test_graceful_shutdown.py  # Test script for graceful shutdown
│   └── verify.py        # Automated verification script
├── README.md           # This file
└── venv/               # Virtual environment (not in git)
```

## Deliverables

- ✅ A self-contained project (single or multi-file) runnable with uvicorn
- ✅ Basic README with:
  - ✅ Setup instructions
  - ✅ How to test the WebSocket endpoint
  - ✅ Explanation of graceful shutdown logic
