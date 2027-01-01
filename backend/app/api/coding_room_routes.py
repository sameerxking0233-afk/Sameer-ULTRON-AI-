from fastapi import APIRouter, Depends, HTTPException, Query

from ..core.security import require_auth
from ..services.coding_room_service import CodingRoomService


router = APIRouter(
    prefix="/coding-room",
    tags=["Coding Room"],
    dependencies=[Depends(require_auth)],
)

coding_room = CodingRoomService()


@router.get("/tree")
async def coding_room_tree(
    path: str = Query(default=".", max_length=1000),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0, le=100000),
):
    try:
        return coding_room.list_directory(
            relative_path=path,
            limit=limit,
            offset=offset,
        )
    except FileNotFoundError:
        raise HTTPException(404, "Project path not found")
    except PermissionError:
        raise HTTPException(403, "Project path is restricted")
    except NotADirectoryError:
        raise HTTPException(400, "Path is not a directory")
    except ValueError as exc:
        raise HTTPException(400, str(exc))


@router.get("/file")
async def coding_room_file(
    path: str = Query(..., min_length=1, max_length=1000),
):
    try:
        return coding_room.read_file(path)
    except FileNotFoundError:
        raise HTTPException(404, "Project file not found")
    except PermissionError:
        raise HTTPException(403, "File access is restricted")
    except ValueError as exc:
        raise HTTPException(400, str(exc))
