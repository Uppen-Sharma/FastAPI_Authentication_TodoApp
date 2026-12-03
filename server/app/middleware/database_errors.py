import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

logger = logging.getLogger("uvicorn.error")


# Database is down or returned an error
async def database_unavailable(request: Request, exception: Exception):
    # Log the cause only, not the saved values
    logger.error("Database error: %s", getattr(exception, "orig", None) or type(exception).__name__)
    return JSONResponse({"detail": "Database unavailable"}, status_code=503)


# Database error handler
def add_database_errors(app: FastAPI) -> None:
    app.add_exception_handler(SQLAlchemyError, database_unavailable)