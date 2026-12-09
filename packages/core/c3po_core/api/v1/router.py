from fastapi import APIRouter

router = APIRouter(prefix="/v1", tags=["v1"])


@router.get("/health")
async def health_check() -> dict[str, str]:
    """Endpoint base de verificação de saúde da API v1 do núcleo C3PO."""
    return {"status": "ok", "service": "c3po-core"}
