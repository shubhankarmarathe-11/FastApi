from fastapi import APIRouter,WebSocket,WebSocketDisconnect


socketroute = APIRouter()


class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        await websocket.send_text("Connected to client")

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, file_bytes: bytes):

        disconnected = []

        for connection in self.active_connections:
            try:
                await connection.send_bytes(file_bytes)

            except Exception:
                disconnected.append(connection)

        for connection in disconnected:
            self.disconnect(connection)

        



manager = ConnectionManager()


@socketroute.websocket("/sharefile")
async def Share_File_With_Web_Socket(websocket:WebSocket):

    try:

        await manager.connect(websocket)

        while True:
            data = await websocket.receive_bytes()
            await manager.broadcast(data)

    except WebSocketDisconnect:

        manager.disconnect(websocket)

        print("Client disconnected")

    except Exception as e:

        manager.disconnect(websocket)

        print(f"WebSocket Error: {e}")

