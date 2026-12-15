from contextlib import asynccontextmanager

from starlette.concurrency import run_in_threadpool

from backend.ai.model_registry import lifespan

from .examination_recovery import (
    recover_interrupted_analyses,
)

from .examination_storage import (
    initialize_storage,
)


@asynccontextmanager
async def application_lifespan(app):

    await run_in_threadpool(
        initialize_storage
    )

    await run_in_threadpool(
        recover_interrupted_analyses
    )

    async with lifespan(app):

        yield
