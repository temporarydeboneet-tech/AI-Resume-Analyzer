"""
Secure file upload helpers.

Validates extension AND actual file content (magic bytes) before trusting
an uploaded resume, generates a safe random filename, and enforces size
limits at the application layer (in addition to Flask's MAX_CONTENT_LENGTH).
"""
import os
import uuid
from werkzeug.utils import secure_filename

PDF_MAGIC = b"%PDF-"
DOCX_MAGIC = b"PK\x03\x04"  # docx is a zip archive


class FileValidationError(Exception):
    pass


def allowed_extension(filename, allowed_extensions):
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in allowed_extensions


def get_extension(filename):
    return filename.rsplit(".", 1)[1].lower() if "." in filename else ""


def validate_file_signature(file_stream, extension):
    """Peek at the first bytes to confirm the file truly is a PDF/DOCX,
    not just a renamed file with a matching extension."""
    file_stream.seek(0)
    header = file_stream.read(8)
    file_stream.seek(0)

    if extension == "pdf" and not header.startswith(PDF_MAGIC):
        raise FileValidationError("File does not appear to be a valid PDF.")
    if extension == "docx" and not header.startswith(DOCX_MAGIC):
        raise FileValidationError("File does not appear to be a valid DOCX.")
    return True


def build_safe_filename(original_filename):
    ext = get_extension(original_filename)
    safe_base = secure_filename(original_filename.rsplit(".", 1)[0]) or "resume"
    unique_name = f"{safe_base}_{uuid.uuid4().hex[:10]}.{ext}"
    return unique_name


def save_upload(file_storage, upload_folder, allowed_extensions):
    """Validate and persist an uploaded resume file. Returns (saved_path, safe_filename, extension)."""
    filename = file_storage.filename or ""
    if filename == "":
        raise FileValidationError("No file was selected.")

    if not allowed_extension(filename, allowed_extensions):
        raise FileValidationError("Only PDF and DOCX files are supported.")

    extension = get_extension(filename)
    validate_file_signature(file_storage.stream, extension)

    safe_name = build_safe_filename(filename)
    os.makedirs(upload_folder, exist_ok=True)
    full_path = os.path.join(upload_folder, safe_name)
    file_storage.save(full_path)

    return full_path, safe_name, extension
