from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from contextlib import asynccontextmanager
from typing import Set
import asyncio
import logging
import signal
import sys
from datetime import datetime, timedelta

# Logging configuration
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# Connection manager
# Note: When using multiple uvicorn workers, each worker has its own
# ConnectionManager instance. Each worker independently handles its connections
# and performs graceful shutdown for its clients.
class ConnectionManager:
    def __init__(self):
        self.active_connections: Set[WebSocket] = set()
        self.shutdown_requested = False
        self.shutdown_start_time = None
        
    async def connect(self, websocket: WebSocket):
        """Add a new connection"""
        if self.shutdown_requested:
            await websocket.close(code=1001, reason="Server is shutting down")
            return False
        await websocket.accept()
        self.active_connections.add(websocket)
        logger.info(f"Client connected. Total connections: {len(self.active_connections)}")
        return True
        
    def disconnect(self, websocket: WebSocket):
        """Remove a connection"""
        self.active_connections.discard(websocket)
        logger.info(f"Client disconnected. Total connections: {len(self.active_connections)}")
        
    async def broadcast(self, message: str):
        """Send a message to all connected clients"""
        disconnected = set()
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception as e:
                logger.warning(f"Failed to send message to client: {e}")
                disconnected.add(connection)
        
        # Remove inactive connections
        for connection in disconnected:
            self.disconnect(connection)
            
    def get_connection_count(self) -> int:
        """Get the number of active connections"""
        return len(self.active_connections)
        
    def request_shutdown(self):
        """Request graceful shutdown"""
        self.shutdown_requested = True
        self.shutdown_start_time = datetime.now()
        logger.info("Shutdown requested. No new connections will be accepted.")

# Global connection manager
manager = ConnectionManager()

# Background task for test notifications
notification_task = None
shutdown_event = None
shutdown_task = None

async def send_periodic_notifications():
    """Send test notifications every 10 seconds"""
    while not manager.shutdown_requested:
        try:
            await asyncio.sleep(10)
            if not manager.shutdown_requested and manager.get_connection_count() > 0:
                message = f"Test notification at {datetime.now().isoformat()}"
                await manager.broadcast(message)
                logger.info(f"Sent notification to {manager.get_connection_count()} clients")
        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.error(f"Error in notification task: {e}")

async def graceful_shutdown():
    """Graceful shutdown: wait until all clients disconnect or 30 minutes pass"""
    if manager.shutdown_requested:
        return  # Shutdown already in progress
        
    manager.request_shutdown()
    shutdown_timeout = timedelta(minutes=30)
    start_time = datetime.now()
    
    logger.info(
        f"Graceful shutdown initiated. "
        f"Active connections: {manager.get_connection_count()}"
    )
    
    # Send shutdown message to all clients
    await manager.broadcast("Server is shutting down. Please disconnect.")
    
    # Wait until all clients disconnect
    while manager.get_connection_count() > 0:
        elapsed = datetime.now() - start_time
        remaining = shutdown_timeout - elapsed
        
        if remaining.total_seconds() <= 0:
            logger.warning(
                f"Shutdown timeout reached (30 minutes). "
                f"Forcing shutdown with {manager.get_connection_count()} active connections."
            )
            break
            
        logger.info(
            f"Waiting for clients to disconnect. "
            f"Active: {manager.get_connection_count()}, "
            f"Elapsed: {elapsed.total_seconds():.1f}s, "
            f"Remaining: {remaining.total_seconds():.1f}s"
        )
        await asyncio.sleep(5)  # Check every 5 seconds
    
    logger.info(f"Graceful shutdown complete. All clients disconnected or timeout reached.")
    # Signal shutdown completion
    global shutdown_event
    if shutdown_event is not None:
        shutdown_event.set()

def setup_signal_handlers():
    """Setup signal handlers for graceful shutdown"""
    def signal_handler(signum, frame):
        logger.info(f"Received signal {signum}. Initiating graceful shutdown...")
        # Create task for graceful shutdown in current event loop
        try:
            loop = asyncio.get_running_loop()
            global shutdown_task
            if shutdown_task is None or shutdown_task.done():
                shutdown_task = loop.create_task(graceful_shutdown())
        except RuntimeError:
            # If event loop is not running, create a new one
            logger.warning("Event loop not running, creating new one for shutdown")
            asyncio.run(graceful_shutdown())
    
    # Set up signal handlers
    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for application lifecycle management"""
    global notification_task, shutdown_event
    
    # Initialize shutdown_event
    shutdown_event = asyncio.Event()
    
    # Startup
    notification_task = asyncio.create_task(send_periodic_notifications())
    setup_signal_handlers()
    logger.info("Server started. Notification task running.")
    
    yield
    
    # Shutdown phase
    logger.info("Lifespan shutdown initiated.")
    
    # Stop background task for notifications
    if notification_task and not notification_task.done():
        notification_task.cancel()
        try:
            await notification_task
        except asyncio.CancelledError:
            pass
    
    # Perform graceful shutdown if not already initiated
    if not manager.shutdown_requested:
        await graceful_shutdown()
    else:
        # If shutdown was already initiated via signal, wait for its completion
        # or execute it if not yet completed
        if shutdown_task and not shutdown_task.done():
            await shutdown_task
        elif shutdown_task is None:
            await graceful_shutdown()
    
    # Wait for shutdown process completion (maximum 30 minutes)
    if shutdown_event is not None:
        try:
            await asyncio.wait_for(shutdown_event.wait(), timeout=1800.0)  # 30 minutes
        except asyncio.TimeoutError:
            logger.warning("Shutdown event wait timeout")
    
    logger.info("Server shutdown complete.")

app = FastAPI(title="WebSocket Server on FastAPI", lifespan=lifespan)

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for client connections"""
    connected = await manager.connect(websocket)
    if not connected:
        return
        
    try:
        while True:
            # Wait for message from client (optional)
            data = await websocket.receive_text()
            logger.info(f"Received from client: {data}")
            # Can add message processing from client
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(websocket)

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "WebSocket Server on FastAPI",
        "active_connections": manager.get_connection_count(),
        "status": "running"
    }

@app.get("/health")
async def health():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "active_connections": manager.get_connection_count(),
        "shutdown_requested": manager.shutdown_requested
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

