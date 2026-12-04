"""Lance l'API (et le frontend compile s'il existe) sur http://localhost:8000."""
import sys
from pathlib import Path

import uvicorn

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

if __name__ == "__main__":
    uvicorn.run("backend_api.app.main:create_app", factory=True, host="127.0.0.1", port=8000)
