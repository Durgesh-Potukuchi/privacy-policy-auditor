import uvicorn
from auditor import config

# python -m api starts the API on the host and port from auditor/config.py (AUDITOR_HOST, AUDITOR_PORT)
uvicorn.run("api.server:app", host=config.API_HOST, port=config.API_PORT)
