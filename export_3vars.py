import os
import numpy as np
import rasterio

SRC = "data/global_768.tif"
OUT_DIR = "data"

# TODO: change BANDS indices to match your three variables (1-based)
BANDS = {
    "wind_speed": 1,
    "precip": 2,
    "t2m": 3,
}

def export_one_band(src_path: str, out_path: str, band_index: int):
    with rasterio.open(src_path) as src:
        # read the band
        arr = src.read(band_index)  # shape (H, W)

        profile = src.profile.copy()
        profile.update(
            count=1,
            dtype=arr.dtype,
            compress="deflate",
            predictor=2 if np.issubdtype(arr.dtype, np.floating) else 1,
        )

        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with rasterio.open(out_path, "w", **profile) as dst:
            dst.write(arr, 1)

def main():
    for var, b in BANDS.items():
        out_path = os.path.join(OUT_DIR, f"{var}.tif")
        print(f"Exporting {var} (band {b}) -> {out_path}")
        export_one_band(SRC, out_path, b)

    print("Done.")

if __name__ == "__main__":
    main()
