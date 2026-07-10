import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.api.v1.endpoints import router as integrate_router
from app.api.v1.status import router as status_router
from app.core.exceptions import global_exception_handler
from app.core.logging import setup_logging
from app.core.database import engine
from app.models.base import Base

setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting Integration Adapter for 1C")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    logger.info("Shutting down Integration Adapter for 1C")
    await engine.dispose()


app = FastAPI(title="Integration Adapter for 1C", lifespan=lifespan)

app.add_exception_handler(Exception, global_exception_handler)

app.include_router(integrate_router, prefix="/api/v1", tags=["Integration"])
app.include_router(status_router, prefix="/api/v1", tags=["Status"])
