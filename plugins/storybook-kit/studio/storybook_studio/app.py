"""The Studio web application. Local use only: bind to 127.0.0.1, no authentication."""

from html import escape

from fastapi import FastAPI, HTTPException, Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.responses import FileResponse, JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from .artbook import router as artbook_router
from .characters import router as characters_router
from .history import router as history_router
from .library import STATIC, page
from .library import router as library_router
from .overview import router as overview_router
from .previews import router as previews_router
from .variants import router as variants_router

STATIC_TYPES = {".css": "text/css", ".js": "application/javascript"}

app = FastAPI(title="Storybook Studio", docs_url=None, redoc_url=None, openapi_url=None)
app.include_router(overview_router)
app.include_router(library_router)
app.include_router(variants_router)
app.include_router(artbook_router)
app.include_router(characters_router)
app.include_router(history_router)
app.include_router(previews_router)


def wants_page(request: Request) -> bool:
    """A browser opening a page (not a script calling the API or workspace endpoints)."""
    path = request.url.path
    return (
        request.method == "GET"
        and "text/html" in request.headers.get("accept", "")
        and "/api/" not in path
        and "/workspace/" not in path
        and request.query_params.get("raw") != "1"
    )


def error_page(request: Request, status: int, detail: str):
    parts = request.url.path.split("/")
    book = parts[2] if len(parts) > 2 and parts[1] == "storybook" and parts[2] else None
    links = '<a href="/">Library</a>'
    if book:
        links = f'<a href="/storybook/{escape(book)}">Back to the book</a> · ' + links
    heading = "Not found" if status == 404 else "This request cannot be shown"
    response = page(
        heading,
        f"<h1>{heading}</h1><p>{escape(detail)}</p><p>{links}</p>",
    )
    response.status_code = status
    return response


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: StarletteHTTPException):
    if wants_page(request) and exc.status_code in (404, 422):
        return error_page(request, exc.status_code, str(exc.detail))
    return await http_exception_handler(request, exc)


@app.exception_handler(LookupError)
async def not_found(request: Request, exc):
    if wants_page(request):
        return error_page(request, 404, str(exc))
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(ValueError)
async def invalid(request: Request, exc):
    if wants_page(request):
        return error_page(request, 422, str(exc))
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
