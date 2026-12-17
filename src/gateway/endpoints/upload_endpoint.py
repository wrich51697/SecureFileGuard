# src/gateway/endpoints/upload_endpoint.py
# Author: William Richmond
# Date: 2024-12-08
# Class: CYBR-260-45
# Assignment: Final Project
# Description: Upload endpoint for SecureFileGuard FastAPI backend.
# Revised on: 2024-12-08

from pathlib import Path
import tempfile
from fastapi import APIRouter, UploadFile, HTTPException
from src.core.processing import process_file
from src.db import DatabaseManager
from src.file_upload import MAX_FILE_SIZE, validate_filename

router = APIRouter()


@router.post('/upload')
def upload_file(file: UploadFile):
    # Sync endpoint: FastAPI runs blocking scanning and database work in a worker thread.
    try:
        name = validate_filename(file.filename)
        data = file.file.read(MAX_FILE_SIZE + 1)
        if len(data) > MAX_FILE_SIZE:
            raise HTTPException(status_code=413, detail='File size exceeds limit')
        with tempfile.TemporaryDirectory(prefix='securefileguard-') as directory:
            source = Path(directory) / ('upload' + Path(name).suffix.lower())
            source.write_bytes(data)
            metadata = DatabaseManager('file_metadata.db')
            storage = DatabaseManager('secure_storage.db')
            metadata.initialize()
            storage.initialize(is_secure_storage=True)
            return process_file(metadata, storage, source, original_filename=name)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    finally:
        file.file.close()
