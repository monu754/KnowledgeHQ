from dataclasses import dataclass
from io import BytesIO, StringIO
import csv
import re
import zipfile


class DocumentError(ValueError):
    pass


@dataclass(frozen=True)
class Section:
    locator: str
    content: str


def validate_file(extension: str, data: bytes):
    if not data: raise DocumentError('The file is empty')
    if extension == '.pdf':
        if not data.startswith(b'%PDF-'): raise DocumentError('Invalid PDF signature')
    elif extension == '.docx':
        try:
            with zipfile.ZipFile(BytesIO(data)) as z:
                members = z.infolist()
                if len(members) > 2000 or sum(x.file_size for x in members) > 40_000_000:
                    raise DocumentError('DOCX decompression limit exceeded')
                if 'word/document.xml' not in z.namelist() or '[Content_Types].xml' not in z.namelist():
                    raise DocumentError('Invalid DOCX structure')
        except zipfile.BadZipFile as exc:
            raise DocumentError('Invalid DOCX file') from exc
    elif extension in ('.txt','.csv'):
        try:
            decoded = data.decode('utf-8-sig')
        except UnicodeDecodeError as exc:
            raise DocumentError('Text and CSV files must be UTF-8 encoded') from exc
        if '\x00' in decoded: raise DocumentError('Invalid text file')
    else: raise DocumentError('Unsupported file type. Use PDF, DOCX, TXT or CSV.')


def extract(extension: str, data: bytes, max_chars: int) -> list[Section]:
    validate_file(extension,data)
    result: list[Section] = []
    total = 0

    def add(locator, text):
        nonlocal total
        text = text.strip()
        if text:
            total += len(text)
            if total > max_chars: raise DocumentError('Document exceeds the extracted text limit')
            result.append(Section(locator[:160], text))

    if extension == '.pdf':
        from pypdf import PdfReader
        pdf = PdfReader(BytesIO(data))
        if pdf.is_encrypted: raise DocumentError('Encrypted PDFs are not supported')
        if len(pdf.pages) > 500: raise DocumentError('PDF exceeds the 500-page limit')
        for i,page in enumerate(pdf.pages,1): add(f'Page {i}', page.extract_text() or '')
    elif extension == '.docx':
        from docx import Document
        document = Document(BytesIO(data))
        heading, paragraphs = 'Document', []
        for p in document.paragraphs:
            if p.style and p.style.name.startswith('Heading'):
                add(heading,'\n'.join(paragraphs)); heading, paragraphs = p.text, [p.text]
            else: paragraphs.append(p.text)
        add(heading,'\n'.join(paragraphs))
        for i,table in enumerate(document.tables,1):
            add(f'Table {i}','\n'.join(' | '.join(c.text for c in row.cells) for row in table.rows))
    elif extension == '.csv':
        rows = csv.reader(StringIO(data.decode('utf-8-sig')),strict=True)
        headers = next(rows, None)
        if headers:
            for number,row in enumerate(rows,2):
                if len(row) != len(headers): raise DocumentError(f'CSV row {number} has the wrong number of columns')
                add(f'Row {number}', ' | '.join(f'{h}: {v}' for h,v in zip(headers,row)))
    else:
        content = data.decode('utf-8-sig')
        # Keep paragraph and labeled policy sections distinct, with precise line spans.
        all_lines = content.splitlines()
        lines=[]; start=1
        def flush():
            if lines:
                end=start+len(lines)-1
                add(f'Lines {start}\u2013{end}' if start!=end else f'Line {start}','\n'.join(lines))
        for number,line in enumerate(all_lines,1):
            boundary=bool(re.match(r'^[\w][\w /()-]{1,55}:\s',line))
            if not line.strip() or boundary or len(lines)>=40:
                flush(); lines=[]; start=number
            if line.strip():
                if not lines: start=number
                lines.append(line)
        flush()
    if not result: raise DocumentError('No extractable text found; scanned PDFs require OCR')
    return result


def chunk_sections(sections: list[Section], size: int, overlap: int) -> list[Section]:
    if not 0 <= overlap < size: raise ValueError('Invalid chunk settings')
    chunks = []
    for section in sections:
        text = re.sub(r'[^\S\n]+',' ',section.content).strip()
        start = 0
        while start < len(text):
            end = min(start+size,len(text))
            if end < len(text):
                sentence=max(text.rfind('. ',start+size//2,end),text.rfind('! ',start+size//2,end),text.rfind('? ',start+size//2,end))
                boundary=max(text.rfind('\n',start+size//2,end),sentence+1 if sentence>=0 else -1)
                if boundary<=start+overlap: boundary=text.rfind(' ',start+size//2,end)
                if boundary > start+overlap: end = boundary
            content = text[start:end].strip()
            if content: chunks.append(Section(section.locator,content))
            if end == len(text): break
            start = max(start+1,end-overlap)
    return chunks
