"""
Safe DOCX Text Extraction Service for CareerLens 2.0 (Module 1).
Matches the return contract of PDFService.extract_text() while validating ZIP/DOCX
integrity and capping extracted paragraphs/table cells for Render 512MB safety.
"""

import os
import re
import gc
import logging
import zipfile

logger = logging.getLogger(__name__)

MAX_PARAGRAPHS = 1000
MAX_TABLE_CELLS = 1000
MAX_UNCOMPRESSED_BYTES = 20 * 1024 * 1024  # 20 MB zip-bomb safety ceiling


class DocxService:
    @staticmethod
    def is_valid_docx_bytes(raw_bytes: bytes) -> bool:
        """Verify ZIP magic bytes and presence of word/document.xml inside the archive."""
        if not raw_bytes or len(raw_bytes) < 4 or not raw_bytes.startswith(b"PK\x03\x04"):
            return False
        try:
            import io
            with zipfile.ZipFile(io.BytesIO(raw_bytes), "r") as zf:
                names = set(zf.namelist())
                if "word/document.xml" not in names:
                    return False
                total_uncompressed = sum(info.file_size for info in zf.infolist())
                if total_uncompressed > MAX_UNCOMPRESSED_BYTES:
                    return False
            return True
        except Exception:
            return False

    @staticmethod
    def _normalize_text(text: str) -> str:
        if not text:
            return ""
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        text = text.replace("\xa0", " ").replace("\t", " ")
        text = re.sub(r"\n{3,}", "\n\n", text)
        lines = [line.strip() for line in text.split("\n")]
        return "\n".join(lines).strip()

    @staticmethod
    def extract_text(file_path: str) -> dict:
        """Extract text from paragraphs and tables of a .docx resume safely."""
        if not file_path or not os.path.exists(file_path):
            return {
                "text": "",
                "page_count": 0,
                "is_valid": False,
                "status": "DOCX_FILE_NOT_FOUND",
                "message": "The uploaded DOCX file could not be found on the server.",
                "extraction_method": None,
                "extracted_char_count": 0,
                "extracted_word_count": 0,
                "error_details": "File not found",
            }

        try:
            with zipfile.ZipFile(file_path, "r") as zf:
                names = set(zf.namelist())
                if "word/document.xml" not in names:
                    return {
                        "text": "",
                        "page_count": 0,
                        "is_valid": False,
                        "status": "DOCX_CORRUPTED",
                        "message": "This DOCX file is corrupted or missing document content. Please re-save it as .docx or .pdf.",
                        "extraction_method": None,
                        "extracted_char_count": 0,
                        "extracted_word_count": 0,
                        "error_details": "Missing word/document.xml",
                    }
                total_uncompressed = sum(info.file_size for info in zf.infolist())
                if total_uncompressed > MAX_UNCOMPRESSED_BYTES:
                    return {
                        "text": "",
                        "page_count": 0,
                        "is_valid": False,
                        "status": "DOCX_TOO_LARGE",
                        "message": "The uncompressed DOCX content exceeds safe processing limits.",
                        "extraction_method": None,
                        "extracted_char_count": 0,
                        "extracted_word_count": 0,
                        "error_details": "Archive exceeds uncompressed size limit",
                    }
        except zipfile.BadZipFile:
            return {
                "text": "",
                "page_count": 0,
                "is_valid": False,
                "status": "DOCX_CORRUPTED",
                "message": "This file is not a valid DOCX document. Please upload a valid .pdf or .docx resume.",
                "extraction_method": None,
                "extracted_char_count": 0,
                "extracted_word_count": 0,
                "error_details": "BadZipFile",
            }

        try:
            from docx import Document

            doc = Document(file_path)
            chunks = []

            for p in doc.paragraphs[:MAX_PARAGRAPHS]:
                txt = (p.text or "").replace("\x00", "").strip()
                if txt:
                    chunks.append(txt)

            cells_seen = 0
            for table in doc.tables:
                for row in table.rows:
                    row_vals = []
                    for cell in row.cells:
                        if cells_seen >= MAX_TABLE_CELLS:
                            break
                        cells_seen += 1
                        ct = (cell.text or "").replace("\x00", "").strip()
                        if ct and (not row_vals or ct != row_vals[-1]):
                            row_vals.append(ct)
                    if row_vals:
                        chunks.append(" | ".join(row_vals))
                    if cells_seen >= MAX_TABLE_CELLS:
                        break
                if cells_seen >= MAX_TABLE_CELLS:
                    break

            doc = None
            gc.collect()

            combined = DocxService._normalize_text("\n".join(chunks))
            char_count = len(combined)
            word_count = len(re.findall(r"\b[a-zA-Z0-9\-\+\.#]+\b", combined))

            if char_count < 30 or word_count < 6:
                return {
                    "text": "",
                    "page_count": 1,
                    "is_valid": False,
                    "status": "DOCX_EMPTY",
                    "message": "This DOCX file does not contain enough readable resume text.",
                    "extraction_method": "python-docx",
                    "extracted_char_count": char_count,
                    "extracted_word_count": word_count,
                    "error_details": "Insufficient readable text",
                }

            logger.info(
                "DOCX_TEXT_EXTRACTION_SUCCESS: char_count=%d, word_count=%d",
                char_count,
                word_count,
            )
            return {
                "text": combined,
                "page_count": max(1, (word_count // 450) + 1),
                "is_valid": True,
                "status": "SUCCESS",
                "message": "Text extracted successfully from DOCX.",
                "extraction_method": "python-docx",
                "extracted_char_count": char_count,
                "extracted_word_count": word_count,
                "error_details": None,
            }
        except Exception as err:
            logger.error("DOCX_EXTRACTION_FAILED: %s", type(err).__name__)
            return {
                "text": "",
                "page_count": 0,
                "is_valid": False,
                "status": "DOCX_EXTRACTION_FAILED",
                "message": "Could not read this DOCX file. Please try exporting as a new .docx or .pdf.",
                "extraction_method": None,
                "extracted_char_count": 0,
                "extracted_word_count": 0,
                "error_details": type(err).__name__,
            }
