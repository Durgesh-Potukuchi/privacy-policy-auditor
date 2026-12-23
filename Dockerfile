# The API in a container. The models are downloaded from Hugging Face on first start and kept in the
# hf-cache volume (see compose.yaml), so later starts are quick and work offline.
FROM python:3.12-slim

RUN useradd -m -u 1000 user
USER user
ENV HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    AUDITOR_HOST=0.0.0.0 \
    AUDITOR_PORT=8000
WORKDIR /home/user/app

# CPU-only PyTorch keeps the image about 2 GB smaller than the default GPU build
COPY --chown=user requirements.txt .
RUN pip install --no-cache-dir --user torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu \
 && pip install --no-cache-dir --user -r requirements.txt

# made here, owned by this user, so the hf-cache volume mounted on it is writable
RUN mkdir -p /home/user/.cache/huggingface

COPY --chown=user auditor auditor
COPY --chown=user api api

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=10m --retries=3 \
  CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:%s/health' % os.environ['AUDITOR_PORT'], timeout=4)"
CMD ["python", "-m", "api"]
