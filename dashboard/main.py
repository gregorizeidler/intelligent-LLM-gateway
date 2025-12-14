"""Dashboard server for Real-Time Web UI."""
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import uvicorn

app = FastAPI()

# Serve static files
app.mount("/static", StaticFiles(directory="dashboard/static"), name="static")


@app.get("/")
async def dashboard():
    """Serve dashboard HTML."""
    return FileResponse("dashboard/static/index.html")


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8080)

