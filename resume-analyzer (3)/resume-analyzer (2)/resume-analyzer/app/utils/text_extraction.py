"""
Resume text extraction for PDF and DOCX files.
"""
import pdfplumber
import docx


class ExtractionError(Exception):
    pass


def extract_text_from_pdf(filepath):
    text_parts = []
    try:
        with pdfplumber.open(filepath) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text() or ""
                text_parts.append(page_text)
    except Exception as exc:
        raise ExtractionError(f"Could not read PDF file: {exc}")

    text = "\n".join(text_parts).strip()
    if not text:
        raise ExtractionError(
            "No text could be extracted from this PDF. It may be a scanned image without OCR text."
        )
    return text


def extract_text_from_docx(filepath):
    try:
        document = docx.Document(filepath)
        paragraphs = [p.text for p in document.paragraphs]

        # Also pull text out of tables, since resumes sometimes use them for layout
        for table in document.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text:
                        paragraphs.append(cell.text)

        text = "\n".join(p for p in paragraphs if p and p.strip())
    except Exception as exc:
        raise ExtractionError(f"Could not read DOCX file: {exc}")

    if not text.strip():
        raise ExtractionError("No text could be extracted from this DOCX file.")
    return text.strip()


def extract_resume_text(filepath, extension):
    if extension == "pdf":
        return extract_text_from_pdf(filepath)
    elif extension == "docx":
        return extract_text_from_docx(filepath)
    raise ExtractionError("Unsupported file type for extraction.")
