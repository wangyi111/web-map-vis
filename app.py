from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.cors import CORSMiddleware

from titiler.core.factory import TilerFactory

app = FastAPI(title="Weather Prototype")

# Allow CORS during development (useful for local testing)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# TiTiler: dynamically tile GeoTIFF/COG into /tiles/{z}/{x}/{y}.png
cog = TilerFactory()
app.include_router(cog.router, prefix="/cog", tags=["COG"])

# Expose static directories: web assets (served under /map) and data
# app.mount("/", StaticFiles(directory="map", html=True), name="map")
app.mount("/map", StaticFiles(directory="map", html=True), name="map")
app.mount("/data", StaticFiles(directory="data"), name="data")

# Also serve the `map` site at the root path so `/` shows the map page.
app.mount("/", StaticFiles(directory="map", html=True), name="root")
