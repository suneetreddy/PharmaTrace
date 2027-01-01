# PharmaTrace

PharmaTrace is a Phase 1 research prototype for comparing pharmaceutical packaging details with a local registry. Counterfeit products can pose serious risks, and inconsistent batch information is one signal worth investigating. This prototype provides explainable preliminary comparisons and a reviewable history.

## Features

- Streamlit dashboard, registry management, batch registration and verification history with CSV export
- FastAPI REST endpoints and interactive Swagger documentation
- SQLite registry with SQLAlchemy relationships and integrity constraints
- PNG and JPEG previews, preprocessing and image quality measurements
- Deterministic findings for registry mismatches, missing information and expiry
- Reproducible fictional demonstration data and labeled packaging illustrations

## Architecture

```mermaid
flowchart LR
    UI[Streamlit] --> S[Shared services]
    API[FastAPI] --> S
    S --> R[Repository]
    S --> V[Verification rules]
    S --> I[Image processing]
    R --> DB[(SQLite)]
    V --> DB
```

The stack uses Python 3.12, Streamlit, FastAPI, SQLAlchemy, SQLite, Pillow, OpenCV and Pytest.

## Windows setup

From the repository directory, run:

```powershell
.\setup.bat
.\init-db.bat
.\run-ui.bat
```

The UI opens at http://127.0.0.1:8501. In a separate terminal, run `.\run-api.bat` to serve the API at http://127.0.0.1:8000 and Swagger at http://127.0.0.1:8000/docs.

The scripts use the virtual environment interpreter directly. If Python is unavailable, install Python 3.12 and ensure it is on PATH. For dependency problems, run `.\.venv\Scripts\python.exe -m pip check`. Windows application control should remain enabled.

## API

The API provides `/health`, `/system`, `/dashboard`, `/manufacturers`, `/medicines`, `/batches` and `/verifications`. The Swagger interface documents request fields and available operations. Submit an image with multipart form data to `/verifications/image`. Registry lists support query parameters for searching and filtering.

## Database and dataset

The local SQLite database is created on startup. Manufacturers own medicines, which own batches. Verifications retain findings and optional image and batch references. Uploaded images are stored locally in `uploads/`. Set `PHARMATRACE_DB` to a SQLAlchemy SQLite URL to select another database.

Initialization creates 10 fictional manufacturers, 30 medicines, 100 batches, 200 scenarios and 60 labeled demonstration images. See [dataset notes](datasets/README.md) and [technical notes](docs/phase-1.md).

## Tests

```powershell
.\run-tests.bat
.\.venv\Scripts\python.exe -m pip check
```

Tests use isolated temporary databases. GitHub Actions runs the suite on Windows with Python 3.12.

## Development phases and limitations

Phase 1 covers the local registry, image preprocessing and rule-based comparison. Future phases may evaluate OCR and anomaly detection. No trained model, external regulator integration or supply-chain verification is included. A registry match cannot establish authenticity, effectiveness or medical safety. This research and educational prototype must not guide clinical decisions.

## License

MIT. See [LICENSE](LICENSE).
