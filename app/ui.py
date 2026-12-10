"""Mount the browser UI on the existing FastAPI application."""
from pathlib import Path
from fastapi.responses import FileResponse

def register_ui(app):
    index = Path(__file__).resolve().parent / 'static' / 'index.html'

    @app.get('/', include_in_schema=False)
    def home():
        return FileResponse(index)
