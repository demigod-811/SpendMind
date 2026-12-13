import hmac
import os
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware

load_dotenv()

from routes import analyze, forecast, train, summary


def require_api_key(x_api_key: str = Header(default="")) -> None:
    """If AI_ENGINE_API_KEY is set, every request must send it as X-API-Key."""
    expected = os.getenv("AI_ENGINE_API_KEY", "")
    if expected and not hmac.compare_digest(x_api_key, expected):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


@asynccontextmanager
async def lifespan(app: FastAPI):
    os.makedirs(os.path.join(os.path.dirname(__file__), "saved_models"), exist_ok=True)
    yield


app = FastAPI(title="SpendMind AI Engine", version="2.0.0", lifespan=lifespan,
              dependencies=[Depends(require_api_key)])

_raw = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:5000")
ALLOWED_ORIGINS = [o.strip() for o in _raw.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(train.router,    prefix="/train",    tags=["Training"])
app.include_router(analyze.router,  prefix="/analyze",  tags=["Analysis"])
app.include_router(forecast.router, prefix="/forecast", tags=["Forecast"])
app.include_router(summary.router,  prefix="/summary",  tags=["Summary"])


@app.get("/")
def health_check():
    return {"status": "ok", "service": "SpendMind AI Engine", "version": "2.0.0"}