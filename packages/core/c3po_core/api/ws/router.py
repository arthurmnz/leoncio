from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter(prefix="/ws", tags=["ws"])


@router.websocket("/events")
async def websocket_events(websocket: WebSocket) -> None:
    """Canal WebSocket base para eventos em tempo real entre o núcleo e frentes conectadas."""
    await websocket.accept()
    try:
        while True:
            message = await websocket.receive_text()
            if message.strip().lower() == "ping":
                await websocket.send_json({"type": "pong"})
            else:
                await websocket.send_json({"type": "ack", "payload": message})
    except WebSocketDisconnect:
        return
