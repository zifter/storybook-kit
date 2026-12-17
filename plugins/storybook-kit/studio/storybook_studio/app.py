"""The Studio web application. Local use only: bind to 127.0.0.1, no authentication."""

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse

from .artbook import router as artbook_router
from .characters import router as characters_router
from .library import STATIC
from .library import router as library_router
from .variants import router as variants_router

STATIC_TYPES = {".css": "text/css", ".js": "application/javascript"}

app = FastAPI(title="Storybook Studio", docs_url=None, redoc_url=None, openapi_url=None)
app.include_router(library_router)
app.include_router(variants_router)
app.include_router(artbook_router)
app.include_router(characters_router)


@app.exception_handler(LookupError)
async def not_found(request, exc):
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(ValueError)
async def invalid(request, exc):
    return JSONResponse(status_code=422, content={"detail": str(exc)})


@app.get("/api/health")
def health():
    from .library import library_root

    return {"status": "ok", "library": str(library_root())}


@app.get("/static/{name}")
def static(name: str):
    path = STATIC / name
    media = STATIC_TYPES.get(path.suffix)
    if not media or "/" in name or not path.is_file():
        raise HTTPException(404, "Not found")
    return FileResponse(path, media_type=media, headers={"Cache-Control": "no-cache"})
