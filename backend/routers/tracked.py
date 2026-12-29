from fastapi import APIRouter, Request

from limiter import limiter

router = APIRouter()


@router.get("/api/tracked/catalog")
@limiter.limit("60/minute")
async def tracked_catalog(request: Request) -> dict:
    from services.fetchers.plane_alert import tracked_catalog as build_catalog

    return build_catalog()
