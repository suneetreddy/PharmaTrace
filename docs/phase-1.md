# Phase 1 technical notes

The Streamlit interface and FastAPI routes share the service layer in `app/services.py`. Repository operations run in SQLAlchemy transactions. SQLite foreign keys are enabled on each connection.

## Verification

The deterministic engine compares the submitted name, manufacturer, batch and dates with the local registry. Missing fields are recorded alongside findings. Inconsistencies take precedence over expiry, which takes precedence over missing information. Expiry is a separate finding category. A registry match is not proof of authenticity or safety.

Image processing decodes PNG and JPEG files up to 8 MB and 16 million pixels, with a maximum dimension of 8192 pixels. It produces a grayscale, denoised, contrast-enhanced and sharpened preview. Brightness and Laplacian variance are descriptive image measurements.

## Schema

Manufacturers have unique codes and names. Medicines reference manufacturers and are unique by manufacturer, name and strength. Batches reference medicines and are unique by medicine and batch number. Verifications retain submitted names, outcomes and evidence, with optional batch and image references. Findings belong to verifications. Images retain local filenames, dimensions and format.

## Extension points

The verification engine in `core/verification.py` can later accept additional evidence sources. OCR, trained models and external supply-chain checks are outside Phase 1.
