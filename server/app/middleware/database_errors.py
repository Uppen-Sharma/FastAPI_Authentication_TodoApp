import logging

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

logger = logging.getLogger("uvicorn.error")


# Database is down or returned an error
async def database_unavailable(request: Request, exception: Exception):
    logger.error("Database error: %s", exception)
    return JSONResponse({"detail": "Database unavailable"}, status_code=503)


# Database error handler
def add_database_errors(app: FastAPI) -> None:
    app.add_exception_handler(httpx.HTTPError, database_unavailable)
