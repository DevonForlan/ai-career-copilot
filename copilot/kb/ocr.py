"""Local OCR for scanned resume PDFs: pypdfium2 renders pages → Windows.Media.Ocr (built into Windows 10/11).

Nothing leaves the machine (no cloud OCR). Languages: whatever recognizers Windows has installed
(here en-US and zh-Hant-TW). Windows OCR returns no confidence score, so each line gets a heuristic
quality flag (odd-symbol ratio, mixed scripts, very short fragments); flagged lines are kept but marked
`low_confidence` and the imported records stay `unverified`.
Licences: pypdfium2 (Apache-2.0/BSD-3), PDFium (BSD), Windows OCR (part of Windows).
"""
from __future__ import annotations

import asyncio
import io
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class OcrLine:
    page: int
    text: str
    low_confidence: bool
    reason: str = ""


@dataclass
class OcrResult:
    file_name: str
    pages: int
    language: str
    lines: list[OcrLine] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "\n".join(l.text for l in self.lines)

    def stats(self) -> dict:
        low = sum(l.low_confidence for l in self.lines)
        return {"file_name": self.file_name, "pages": self.pages, "language": self.language, "lines": len(self.lines),
                "low_confidence_lines": low, "chars": len(self.text)}

    def to_dict(self):
        return asdict(self) | {"stats": self.stats()}


def available_languages() -> list[str]:
    try:
        import winrt.windows.media.ocr as ocr
        return [l.language_tag for l in ocr.OcrEngine.available_recognizer_languages]
    except Exception:  # noqa: BLE001
        return []


def _quality(text: str) -> tuple[bool, str]:
    t = text.strip()
    if len(t) <= 2:
        return True, "fragment"
    odd = len(re.findall(r"[^\w\s一-鿿.,:;()\-–/&@+%'’\"|#•·、，。：；（）]", t))
    if odd / len(t) > 0.15:
        return True, "many unusual symbols"
    cjk = len(re.findall(r"[一-鿿]", t))
    latin = len(re.findall(r"[A-Za-z]", t))
    if cjk and latin and min(cjk, latin) <= 2 and len(t) < 12:
        return True, "mixed-script fragment"
    if re.search(r"(.)\1{4,}", t):
        return True, "repeated characters"
    return False, ""


async def _ocr_png(png: bytes, lang: str):
    from winrt.windows.globalization import Language
    from winrt.windows.graphics.imaging import BitmapDecoder
    from winrt.windows.media.ocr import OcrEngine
    from winrt.windows.storage.streams import DataWriter, InMemoryRandomAccessStream
    stream = InMemoryRandomAccessStream()
    writer = DataWriter(stream)
    writer.write_bytes(png)
    await writer.store_async()
    await writer.flush_async()
    writer.detach_stream()
    stream.seek(0)
    decoder = await BitmapDecoder.create_async(stream)
    bmp = await decoder.get_software_bitmap_async()
    engine = OcrEngine.try_create_from_language(Language(lang))
    if engine is None:
        raise RuntimeError(f"OCR language {lang} not installed")
    res = await engine.recognize_async(bmp)
    return [ln.text for ln in res.lines]


def ocr_pdf(path: str | Path, lang: str = "zh-Hant-TW", scale: float = 3.0, max_side: int = 9000) -> OcrResult:
    import pypdfium2 as pdfium
    path = Path(path)
    pdf = pdfium.PdfDocument(str(path))
    out = OcrResult(path.name, len(pdf), lang)
    for i in range(len(pdf)):
        page = pdf[i]
        w, h = page.get_size()
        s = min(scale, max_side / max(w, h))          # Windows OCR max image dimension is limited
        img = page.render(scale=s).to_pil()
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        for text in asyncio.run(_ocr_png(buf.getvalue(), lang)):
            if lang.startswith("zh"):
                text = re.sub(r"(?<=[一-鿿])\s+(?=[一-鿿])", "", text)   # Windows OCR spaces CJK chars
                # a dash between Latin/digits is often read as the CJK "一" (U+4E00) — e.g. "2022.03 一 Present"
                text = re.sub(r"(?<=[\dA-Za-z.])\s*一\s*(?=[A-Za-z\d])", " - ", text)
                text = re.sub(r"(?<=[a-z])(?=(?:19|20)\d{2}[./])", " ", text)            # "Engineer2022.03"
            low, why = _quality(text)
            out.lines.append(OcrLine(i + 1, text, low, why))
    pdf.close()
    return out


def needs_ocr(path: Path, min_chars: int = 50) -> bool:
    if path.suffix.lower() != ".pdf":
        return False
    from pypdf import PdfReader
    return len("".join((p.extract_text() or "") for p in PdfReader(str(path)).pages).strip()) < min_chars
