import os
import numpy as np
import morecantile

from fastapi import FastAPI, HTTPException, Response, Query
from fastapi.staticfiles import StaticFiles
from starlette.middleware.cors import CORSMiddleware

from rio_tiler.io import Reader
from rio_tiler.utils import render
from rio_tiler.colormap import cmap as rio_cmap

app = FastAPI(title="Weather Prototype (Public-safe)")

# 1) 只允许你的前端域名（先用 * 跑通，部署后再改成你的 onrender 域名）
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "*").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET"],
    allow_headers=["*"],
)

# 2) 静态网页：根路径直接打开
# app.mount("/", StaticFiles(directory="static", html=True), name="static")

# 3) ✅ 白名单变量：外部只能选这几个
VAR_TO_PATH = {
    "dim-1": "data/dim-1.tif",
    "dim-2": "data/dim-2.tif",
    "dim-3": "data/dim-3.tif",
}

# 4) TileMatrixSet：与 OSM 一致
TMS = morecantile.tms.get("WebMercatorQuad")

# 5) 轻量“门票”：没有 token 就不给切瓦片
TILES_TOKEN = os.getenv("TILES_TOKEN", "")  # 在 Render 里设置
TILES_TOKEN = ""

def parse_rescale(s: str):
    try:
        a, b = s.split(",")
        return float(a), float(b)
    except Exception:
        raise HTTPException(status_code=400, detail="rescale must be 'min,max'")

@app.get("/tiles/{var}/{z}/{x}/{y}.png")
def tiles(
    var: str,
    z: int,
    x: int,
    y: int,
    colormap_name: str = "viridis",
    rescale: str = "0,50",
    token: str = Query(default="", description="Simple access token"),
):
    # --- (A) token 校验：最简单的公开防刷方式 ---
    if TILES_TOKEN and token != TILES_TOKEN:
        raise HTTPException(status_code=401, detail="unauthorized")

    # --- (B) 白名单变量 ---
    if var not in VAR_TO_PATH:
        raise HTTPException(status_code=404, detail="unknown var")

    # --- (C) 限制 zoom：避免高 zoom 高负载 ---
    if z < 0 or z > 8:
        raise HTTPException(status_code=400, detail="zoom out of range (0-8)")

    # --- (D) 参数校验 ---
    vmin, vmax = parse_rescale(rescale)
    if vmax <= vmin:
        raise HTTPException(status_code=400, detail="rescale max must be > min")

    if colormap_name not in rio_cmap.list():
        raise HTTPException(status_code=400, detail="unknown colormap_name")

    path = VAR_TO_PATH[var]

    # 计算瓦片 bbox（EPSG:3857）
    bbox = TMS.xy_bounds(x, y, z)
    bounds = (bbox.left, bbox.bottom, bbox.right, bbox.top)

    # 读取并重采样到 256x256
    with Reader(path) as src:
        img = src.part(
            bbox=bounds,
            bounds_crs="EPSG:3857",
            dst_crs="EPSG:3857",
            width=256,
            height=256,
        )

    data = img.data.astype(np.float32)
    mask = img.mask
    if mask is None:
        mask = np.ones((256, 256), dtype=np.uint8) * 255

    # rescale -> 0..1 -> 0..255
    data = (data - vmin) / (vmax - vmin + 1e-12)
    data = np.clip(data, 0.0, 1.0)

    gray = (data * 255.0).astype(np.uint8)
    if gray.ndim == 2:
        gray = gray[None, :, :]

    png = render(
        gray,
        mask=mask,
        colormap=rio_cmap.get(colormap_name),
        format="PNG",
    )

    # 缓存：同一瓦片 1 小时
    headers = {"Cache-Control": "public, max-age=3600"}
    return Response(png, media_type="image/png", headers=headers)

app.mount("/", StaticFiles(directory="static", html=True), name="static")