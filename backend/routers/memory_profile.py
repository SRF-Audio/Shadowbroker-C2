import asyncio

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from auth import require_local_operator
from services import memory_profile

router = APIRouter()


class TracemallocControl(BaseModel):
    action: str
    frames: int = 1


@router.get("/api/debug/memory", dependencies=[Depends(require_local_operator)])
async def api_memory_report(
    include_gc: bool = Query(False),
    trim: bool = Query(False),
    heap: bool = Query(False),
    top: int = Query(30, ge=1, le=200),
):
    return await asyncio.to_thread(
        memory_profile.memory_report, include_gc=include_gc, trim=trim, heap=heap, top=top
    )


@router.get("/api/debug/memory/tracemalloc", dependencies=[Depends(require_local_operator)])
async def api_tracemalloc_report(top: int = Query(30, ge=1, le=200)):
    return await asyncio.to_thread(memory_profile.tracemalloc_report, top)


@router.post("/api/debug/memory/tracemalloc", dependencies=[Depends(require_local_operator)])
async def api_tracemalloc_control(body: TracemallocControl):
    if body.action == "start":
        await asyncio.to_thread(memory_profile.tracemalloc_start, body.frames)
    elif body.action == "stop":
        await asyncio.to_thread(memory_profile.tracemalloc_stop)
    else:
        return {"ok": False, "detail": "action must be start or stop"}
    return {"ok": True, "active": body.action == "start"}
