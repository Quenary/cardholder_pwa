import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from starlette.types import ASGIApp, Receive, Scope, Send

from backend.api import (
    admin_router,
    auth_router,
    card_router,
    card_share_router,
    password_recovery_router,
    public_router,
    two_factor_router,
    user_router,
)
from backend.config import Config
from backend.core.owner_setup import issue_owner_setup_token
from backend.core.two_factor_core import warn_if_two_factor_key_unusable
from backend.db.cleanup import cleanup
from backend.db.session import _async_session_maker

logging.basicConfig(
    level=Config.LOG_LEVEL,
    format="BACKEND - %(levelname)s - %(name)s: %(message)s",
    force=True,
)

uvicorn_logger = logging.getLogger("uvicorn.access")
uvicorn_logger.setLevel(Config.LOG_LEVEL)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await warn_if_two_factor_key_unusable()
    async with _async_session_maker() as session:
        await issue_owner_setup_token(session)
    task = asyncio.create_task(cleanup())

    yield  # app runs

    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass


class ApiRootPathMiddleware:
    """Publish `Config.API_PATH` as the ASGI root path.

    Starlette then strips that prefix before matching routes, so `/api/user`
    and `/user` hit the same handler. Uvicorn's `root_path` is not this: it
    prepends the prefix to the path the proxy already forwarded.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] in ("http", "websocket") and Config.API_PATH:
            scope["root_path"] = Config.API_PATH
        await self.app(scope, receive, send)


app = FastAPI(lifespan=lifespan)
app.add_middleware(ApiRootPathMiddleware)


@app.exception_handler(RequestValidationError)
async def log_request_validation_error(request: Request, exc: RequestValidationError):
    # FastAPI 422s never reach the route, so they used to show up as a bare
    # access-log line. Log loc/type/msg only: `input` can be the whole body.
    logger = logging.getLogger("backend.validation")
    logger.info(
        "422 %s %s: %s",
        request.method,
        request.url.path,
        [
            {k: err[k] for k in ("type", "loc", "msg") if k in err}
            for err in exc.errors()
        ],
    )
    return await request_validation_exception_handler(request, exc)


app.include_router(auth_router)
app.include_router(user_router)
app.include_router(two_factor_router)
app.include_router(card_share_router)
app.include_router(card_router)
app.include_router(password_recovery_router)
app.include_router(public_router)
app.include_router(admin_router)
