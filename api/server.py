from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from auditor import config, models
from auditor.analysis import analyse_policy, check_dark_patterns


@asynccontextmanager
async def lifespan(app):
    # both models are loaded once at start-up so the first request is not slow. If they cannot be
    # loaded the API still starts and answers every request with 503, and the reason goes to the log.
    app.state.ready = False
    try:
        models.load_practice_model()
        models.load_dark_model()
        app.state.ready = True
    except models.ModelError as e:
        print("Model loading failed:", e)
    yield


def require_models():
    if not app.state.ready:
        raise HTTPException(503, "Models not loaded.")


app = FastAPI(title="Privacy Policy Auditor API", lifespan=lifespan)

# only browser extensions may call the API from inside a browser
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"^(chrome-extension|moz-extension)://.*$",
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class PolicyRequest(BaseModel):
    text: str
    tuned: bool = False


class DarkRequest(BaseModel):
    texts: list[str]
    threshold: float | None = None
    use_rules: bool = True


@app.get("/health")
def health():
    require_models()
    return {"status": "ok", "device": config.pick_device(), "categories": models.get_categories(),
            "settings": config.public_settings()}


@app.post("/analyse")
def analyse(req: PolicyRequest):
    require_models()
    if not req.text.strip():
        raise HTTPException(400, "Text is empty.")
    if len(req.text) > config.MAX_CHARS:
        raise HTTPException(413, "Text is too long.")
    return analyse_policy(req.text, "transformer", req.tuned)


@app.post("/dark-patterns")
def dark_patterns(req: DarkRequest):
    require_models()
    if len(req.texts) > config.MAX_STRINGS:
        raise HTTPException(413, "Too many texts.")
    if req.threshold is not None and not 0 < req.threshold < 1:
        raise HTTPException(400, "Threshold must be between 0 and 1.")
    res = check_dark_patterns(req.texts, req.threshold, req.use_rules)
    return {"n_checked": len(res),
            "n_flagged": sum(1 for r in res if r["status"] == "dark"),
            "n_review": sum(1 for r in res if r["status"] == "review"),
            "n_skipped": sum(1 for r in res if r["status"] == "skipped"),
            "results": res}
