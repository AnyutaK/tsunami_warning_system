from fastapi import FastAPI
from backend.api.simulations import (
    router as simulation_router
)

from backend.api.earthquakes import (
    router as earthquake_router
)

from backend.api.bathymetry import (
    router as bathymetry_router
)

from backend.api.assessments import (
    router as assessment_router
)
from backend.api.propagation import (
    router as propagation_router
)
from backend.api.history import (
    router as history_router
)
from backend.api.warnings import (
    router as warning_router
)
from contextlib import asynccontextmanager

from backend.database import (
    initialize_database
)

from backend.services.monitoring_service import (
    start_monitoring,
    stop_monitoring
)
from backend.api.monitoring import (
    router as monitoring_router
)
from backend.api.notifications import (
    router as notification_router
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    start_monitoring()

    try:
        yield
    finally:
        stop_monitoring()
app = FastAPI(
    title="Tsunami Monitoring System",
    description=(
        "Experimental global seismic and tsunami "
        "monitoring platform. Not an official warning service."
    ),
    version="0.5.0",
    lifespan=lifespan
)

app.include_router(earthquake_router)
app.include_router(assessment_router)
app.include_router(simulation_router)
app.include_router(bathymetry_router)
app.include_router(propagation_router)
app.include_router(history_router)
app.include_router(warning_router)
app.include_router(monitoring_router)
app.include_router(notification_router)


@app.get("/")
def root():
    return {
        "system": "Tsunami Monitoring System",
        "status": "online",
        "version": "0.2.0"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }
