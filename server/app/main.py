import os
import yaml
from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .core.metrics import Meter
from .core.registry import ROOT, PRICES, configured
from .session import serve
from .avatar import mount_assets
from starlette.middleware.trustedhost import TrustedHostMiddleware
from .stages.conversation import STAGES

load_dotenv(ROOT / ".env")
cfg = yaml.safe_load((ROOT / "server/config.yaml").read_text())
adapters = configured(cfg)
meter = Meter(adapters.pop("metrics"), PRICES, float(os.getenv("VANYA_DAILY_CAP", cfg["daily_cap"])))
stage_names = cfg["stages"]
if getattr(adapters["llm"], "model", None):
    stage_names = [name for name in stage_names if name != "tts"]  # Phase 1 paid path is text-only.
stages = [STAGES[key] for key in stage_names]
app = FastAPI(title="Vanya")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])
mount_assets(app)

@app.websocket("/ws/v1")
async def websocket(socket: WebSocket):
    if socket.headers.get("origin") and socket.headers["origin"] != "http://" + socket.headers["host"]:
        await socket.close(code=1008)
        return
    await socket.accept()
    try:
        await serve(socket.receive_text, socket.send_json, adapters, meter, stages)
    except WebSocketDisconnect:
        return

@app.get("/", include_in_schema=False)
async def console():
    return FileResponse(ROOT / "client/index.html")

app.mount("/src", StaticFiles(directory=ROOT / "client/src"), name="client-source")
