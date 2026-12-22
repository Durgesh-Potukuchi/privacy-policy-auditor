from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from auditor import config, models
from auditor.analysis import analyse_policy, check_dark_patterns


@asynccontextmanager
async def lifespan(app):
    # both models are loaded once at start-up so the first request is not slow
    models.load_practice_model()
    models.load_dark_model()
    yield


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
    return {"status": "ok", "device": config.pick_device(), "categories": models.get_categories(),
            "settings": config.public_settings()}


@app.post("/analyse")
def analyse(req: PolicyRequest):
    if not req.text.strip():
        raise HTTPException(400, "text is empty")
    if len(req.text) > config.MAX_CHARS:
        raise HTTPException(413, "text is longer than %d characters" % config.MAX_CHARS)
    return analyse_policy(req.text, "privbert", req.tuned)


@app.post("/dark-patterns")
def dark_patterns(req: DarkRequest):
    if len(req.texts) > config.MAX_STRINGS:
        raise HTTPException(413, "more than %d strings" % config.MAX_STRINGS)
    if req.threshold is not None and not 0 < req.threshold < 1:
        raise HTTPException(400, "threshold must be between 0 and 1")
    res = check_dark_patterns(req.texts, req.threshold, req.use_rules)
    return {"n_checked": len(res),
            "n_flagged": sum(1 for r in res if r["status"] == "dark"),
            "n_review": sum(1 for r in res if r["status"] == "review"),
            "n_skipped": sum(1 for r in res if r["status"] == "skipped"),
            "results": res}
