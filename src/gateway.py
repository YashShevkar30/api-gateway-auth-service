"""API Gateway Reverse Proxy Routing."""
import httpx
from fastapi import APIRouter, Request, HTTPException, Depends
from src.auth import get_current_user

router = APIRouter()

# Example downstream microservices
SERVICES = {
    "orders": "http://localhost:8001",
    "payments": "http://localhost:8002",
    "inventory": "http://localhost:8003"
}

@router.api_route("/proxy/{service}/{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def proxy_request(service: str, path: str, request: Request, current_user = Depends(get_current_user)):
    """Route requests to downstream services (Requires JWT auth)."""
    if service not in SERVICES:
        raise HTTPException(status_code=404, detail="Service not found")
        
    url = f"{SERVICES[service]}/{path}"
    
    # Forward headers and append user info
    headers = dict(request.headers)
    headers["X-User-Id"] = str(current_user.id)
    headers["X-Username"] = current_user.username
    headers.pop("host", None)
    
    body = await request.body()
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.request(
                method=request.method,
                url=url,
                headers=headers,
                content=body,
                params=request.query_params
            )
            return response.json()
        except httpx.RequestError as exc:
            raise HTTPException(status_code=503, detail=f"Target service unreachable: {exc}")
