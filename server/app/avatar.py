import os
from pathlib import Path
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .core.registry import ROOT

router = APIRouter()

@router.head("/avatar.vrm", include_in_schema=False)
@router.get("/avatar.vrm", include_in_schema=False)
def avatar():
    path = ROOT / Path(os.getenv("VANYA_AVATAR_PATH") or "assets/vanya.vrm")
    if path.suffix.lower() != ".vrm" or not path.is_file():
        raise HTTPException(404, "Set VANYA_AVATAR_PATH to a local VRM file.")
    return FileResponse(path, media_type="model/gltf-binary", headers={"Cache-Control": "no-store"})

@router.get("/emotion-recipes", include_in_schema=False)
def recipes():
    return FileResponse(ROOT / "personas/vanya/emotions.json")

def mount_assets(app):
    app.include_router(router)
    packages = ROOT / "client/node_modules"
    for url, directory in (("three/build", "three/build"), ("three/addons", "three/examples/jsm"),
                           ("vrm", "@pixiv/three-vrm/lib")):
        folder = packages / directory
        if folder.is_dir():
            app.mount("/vendor/" + url, StaticFiles(directory=folder))
