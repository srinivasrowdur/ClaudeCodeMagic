"""Document Service for processing contract files"""
import os
import logging
import hashlib
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path
import pdfplumber
from PyPDF2 import PdfReader
from docx import Document

logger = logging.getLogger(__name__)

# Upload directory
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


class DocumentService:
    """Service for processing and extracting text from contract documents"""

    SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".doc", ".txt"}
    MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB

    def __init__(self):
        """Initialize the document service"""
        self.upload_dir = UPLOAD_DIR

    async def save_uploaded_file(
        self,
        file_content: bytes,
        original_filename: str
    ) -> Tuple[str, str, int]:
        """
        Save uploaded file and return (filename, file_path, file_size)
        """
        # Validate file extension
        ext = Path(original_filename).suffix.lower()
        if ext not in self.SUPPORTED_EXTENSIONS:
            raise ValueError(f"Unsupported file type: {ext}")

        # Check file size
        file_size = len(file_content)
        if file_size > self.MAX_FILE_SIZE:
            raise ValueError(f"File too large: {file_size} bytes")

        # Generate unique filename
        file_hash = hashlib.md5(file_content).hexdigest()[:12]
        safe_name = "".join(c for c in original_filename if c.isalnum() or c in "._- ")
        filename = f"{file_hash}_{safe_name}"

        # Save file
        file_path = self.upload_dir / filename
        with open(file_path, "wb") as f:
            f.write(file_content)

        logger.info(f"Saved uploaded file: {filename}")
        return filename, str(file_path), file_size

    async def extract_text(self, file_path: str) -> str:
        """Extract text from a document file"""
        path = Path(file_path)
        ext = path.suffix.lower()

        if ext == ".pdf":
            return await self._extract_pdf_text(file_path)
        elif ext in {".docx", ".doc"}:
            return await self._extract_docx_text(file_path)
        elif ext == ".txt":
            return await self._extract_txt_text(file_path)
        else:
            raise ValueError(f"Unsupported file type: {ext}")

    async def _extract_pdf_text(self, file_path: str) -> str:
        """Extract text from PDF file"""
        text_parts = []

        try:
            # Try pdfplumber first (better for complex layouts)
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(page_text)
        except Exception as e:
            logger.warning(f"pdfplumber failed, trying PyPDF2: {e}")
            # Fallback to PyPDF2
            try:
                reader = PdfReader(file_path)
                for page in reader.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(page_text)
            except Exception as e2:
                logger.error(f"Failed to extract PDF text: {e2}")
                raise

        return "\n\n".join(text_parts)

    async def _extract_docx_text(self, file_path: str) -> str:
        """Extract text from DOCX file"""
        try:
            doc = Document(file_path)
            text_parts = []

            for para in doc.paragraphs:
                if para.text.strip():
                    text_parts.append(para.text)

            # Also extract text from tables
            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join(
                        cell.text.strip() for cell in row.cells if cell.text.strip()
                    )
                    if row_text:
                        text_parts.append(row_text)

            return "\n\n".join(text_parts)

        except Exception as e:
            logger.error(f"Failed to extract DOCX text: {e}")
            raise

    async def _extract_txt_text(self, file_path: str) -> str:
        """Extract text from plain text file"""
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read()
        except UnicodeDecodeError:
            # Try with different encoding
            with open(file_path, "r", encoding="latin-1") as f:
                return f.read()

    def chunk_text(
        self,
        text: str,
        chunk_size: int = 1000,
        overlap: int = 200
    ) -> List[Dict[str, Any]]:
        """Split text into overlapping chunks for embedding"""
        chunks = []
        start = 0

        while start < len(text):
            end = start + chunk_size

            # Try to break at sentence boundary
            if end < len(text):
                # Look for sentence end
                for sep in [". ", ".\n", "!\n", "?\n", "\n\n"]:
                    last_sep = text[start:end].rfind(sep)
                    if last_sep > chunk_size // 2:
                        end = start + last_sep + len(sep)
                        break

            chunk_text = text[start:end].strip()

            if chunk_text:
                chunks.append({
                    "content": chunk_text,
                    "start_char": start,
                    "end_char": end,
                    "type": "text"
                })

            start = end - overlap

        logger.info(f"Created {len(chunks)} text chunks")
        return chunks

    def extract_sections(self, text: str) -> List[Dict[str, Any]]:
        """Extract document sections based on common patterns"""
        sections = []
        current_section = None
        current_content = []

        # Common section patterns
        import re
        section_patterns = [
            r'^(?:ARTICLE|Article|SECTION|Section)\s+[\dIVXivx]+[.:]?\s*(.+)$',
            r'^(?:\d+\.)+\s+(.+)$',
            r'^[A-Z][A-Z\s]+:?\s*$',
        ]

        lines = text.split('\n')

        for line in lines:
            is_section_header = False

            for pattern in section_patterns:
                match = re.match(pattern, line.strip())
                if match:
                    # Save previous section
                    if current_section:
                        sections.append({
                            "title": current_section,
                            "content": "\n".join(current_content).strip(),
                            "type": "section"
                        })

                    current_section = line.strip()
                    current_content = []
                    is_section_header = True
                    break

            if not is_section_header:
                current_content.append(line)

        # Save last section
        if current_section:
            sections.append({
                "title": current_section,
                "content": "\n".join(current_content).strip(),
                "type": "section"
            })

        # If no sections found, treat whole text as one section
        if not sections:
            sections.append({
                "title": "Full Document",
                "content": text,
                "type": "document"
            })

        return sections

    async def delete_file(self, file_path: str):
        """Delete a file from storage"""
        try:
            path = Path(file_path)
            if path.exists():
                os.remove(path)
                logger.info(f"Deleted file: {file_path}")
        except Exception as e:
            logger.error(f"Error deleting file: {e}")

    def get_file_info(self, file_path: str) -> Dict[str, Any]:
        """Get file metadata"""
        path = Path(file_path)

        if not path.exists():
            return {"exists": False}

        stat = path.stat()
        return {
            "exists": True,
            "filename": path.name,
            "size": stat.st_size,
            "extension": path.suffix.lower(),
            "created": stat.st_ctime,
            "modified": stat.st_mtime
        }
