"""
Vision-Language Model (VLM) & Visual Document Understanding Service.
Uses pypdfium2 + Pillow for visual page rendering and ink-density analysis,
and Google Gemini multimodal VLM (via google-genai) when visual inspection is required.
Does NOT use traditional OCR (no Tesseract/pytesseract).
"""

import io
import json
import os
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
import concurrent.futures

import pypdfium2 as pdfium
from PIL import Image, ImageStat

from backend.app.core.config import settings
from backend.app.core.logging import logger


class VLMDocumentService:
    """
    Visual document inspection and Vision-Language Model (VLM) analysis service.
    Invoked selectively when PDFs lack embedded text or contain image-based pages
    (charts, diagrams, tables, scanned pages) to distinguish blank pages from
    meaningful visual information.
    """

    def __init__(self):
        self.provider = settings.VLM_PROVIDER or "gemini"
        self.model = settings.VLM_MODEL or "gemini-flash-latest"
        self.timeout_seconds = float(getattr(settings, "VLM_TIMEOUT_SECONDS", 20.0) or 20.0)

    def _get_gemini_api_key(self) -> str:
        if "GEMINI_API_KEY" in os.environ:
            return os.environ["GEMINI_API_KEY"].strip()
        return (getattr(settings, "GEMINI_API_KEY", "") or "").strip()

    def is_vlm_configured(self) -> bool:
        """Returns True only if a supported VLM API key is configured."""
        return bool(self._get_gemini_api_key())

    def inspect_pdf_visual_pages(
        self,
        file_path: Path,
        max_render_pages: int = 5
    ) -> Dict[str, Any]:
        """
        Renders PDF pages using pypdfium2 and computes pixel statistics to
        determine whether pages are truly blank or contain visual elements
        (diagrams, charts, tables, scanned images).
        """
        page_stats: List[Dict[str, Any]] = []
        rendered_images: List[Tuple[int, bytes]] = []

        try:
            pdf = pdfium.PdfDocument(str(file_path))
            total_pages = len(pdf)
            pages_to_check = min(total_pages, max_render_pages)

            for idx in range(pages_to_check):
                page = pdf[idx]
                bitmap = page.render(scale=1.5)
                pil_img = bitmap.to_pil().convert("RGB")

                # Compute grayscale pixel variance & non-white pixel ratio
                gray = pil_img.convert("L")
                stat = ImageStat.Stat(gray)
                pixel_std = float(stat.stddev[0]) if stat.stddev else 0.0

                # Sample down for fast ink-ratio calculation
                thumb = gray.resize((200, 260))
                pixels = list(thumb.get_flattened_data()) if hasattr(thumb, "get_flattened_data") else list(thumb.getdata())
                non_white = sum(1 for p in pixels if p < 245)
                ink_ratio = non_white / max(1, len(pixels))

                has_visual = (ink_ratio >= 0.002) or (pixel_std >= 4.0)
                page_stats.append({
                    "page_number": idx + 1,
                    "ink_ratio": round(ink_ratio, 5),
                    "pixel_std": round(pixel_std, 2),
                    "has_visual_content": has_visual
                })

                if has_visual:
                    buf = io.BytesIO()
                    pil_img.save(buf, format="PNG")
                    rendered_images.append((idx + 1, buf.getvalue()))

            pdf.close()

            visual_page_count = sum(1 for p in page_stats if p["has_visual_content"])
            return {
                "success": True,
                "total_pages": total_pages,
                "inspected_pages": pages_to_check,
                "visual_pages_count": visual_page_count,
                "all_pages_visually_blank": visual_page_count == 0,
                "page_stats": page_stats,
                "rendered_images": rendered_images
            }
        except Exception as e:
            logger.error(f"PDF visual rendering failed for {file_path.name}: {e}")
            return {
                "success": False,
                "error": str(e),
                "total_pages": 0,
                "inspected_pages": 0,
                "visual_pages_count": 0,
                "all_pages_visually_blank": False,
                "page_stats": [],
                "rendered_images": []
            }

    def analyze_visual_document(
        self,
        file_path: Path,
        filename: str,
        visual_scan: Optional[Dict[str, Any]] = None,
        timeout_override: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Analyzes image-based PDF pages using Vision-Language Model (Gemini multimodal).
        If VLM is unavailable (missing API key) or fails/times out, explicitly reports
        the limitation rather than pretending visual validation succeeded.
        """
        scan = visual_scan or self.inspect_pdf_visual_pages(file_path)
        if not scan.get("success"):
            return {
                "vlm_used": False,
                "vlm_available": self.is_vlm_configured(),
                "provider": self.provider,
                "model": self.model,
                "status": "render_error",
                "has_visual_content": False,
                "is_blank": False,
                "contains_meaningful_content": False,
                "content_types": [],
                "extracted_pages": [],
                "summary": f"Failed to render PDF pages for visual inspection: {scan.get('error', 'unknown error')}",
                "error": scan.get("error")
            }

        if scan.get("all_pages_visually_blank"):
            return {
                "vlm_used": False,
                "vlm_available": self.is_vlm_configured(),
                "provider": self.provider,
                "model": self.model,
                "status": "visually_blank_confirmed",
                "has_visual_content": False,
                "is_blank": True,
                "contains_meaningful_content": False,
                "content_types": ["blank"],
                "extracted_pages": [],
                "summary": f"Visual pixel inspection confirmed all {scan.get('inspected_pages', 0)} page(s) are blank.",
                "error": None
            }

        api_key = self._get_gemini_api_key()
        if not api_key:
            return {
                "vlm_used": False,
                "vlm_available": False,
                "provider": self.provider,
                "model": self.model,
                "status": "vlm_unavailable",
                "has_visual_content": True,
                "is_blank": False,
                "contains_meaningful_content": None,
                "content_types": ["image_or_visual_content"],
                "extracted_pages": [],
                "summary": (
                    f"Visual content (images/diagrams/charts/scanned pages) detected across "
                    f"{scan.get('visual_pages_count', 0)} page(s), but GEMINI_API_KEY is not configured "
                    f"to run Vision-Language Model ({self.model}) inspection. Routed for manual review."
                ),
                "error": "GEMINI_API_KEY is not configured."
            }

        timeout_sec = timeout_override if timeout_override is not None else self.timeout_seconds
        rendered_images = scan.get("rendered_images", [])[:4]

        def _invoke_gemini() -> Dict[str, Any]:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=api_key)
            prompt = (
                "You are inspecting a corporate document upload for an Enterprise Knowledge Management system.\n"
                f"Filename: {filename}\n"
                "Examine the provided document page images and respond ONLY with a valid JSON object matching:\n"
                "{\n"
                '  "is_blank": boolean,\n'
                '  "contains_meaningful_content": boolean,\n'
                '  "content_types": ["chart"|"table"|"diagram"|"scanned_text"|"photograph"|"noise"|"blank"],\n'
                '  "readability": "readable"|"partial"|"unreadable",\n'
                '  "relevance": "relevant"|"irrelevant"|"uncertain",\n'
                '  "summary": "concise factual description of what the document contains",\n'
                '  "extracted_pages": [{"page_number": int, "text": "detailed faithful transcription and description of visible text, tables, charts, or diagrams"}]\n'
                "}\n"
                "Do not invent content not visible in the images."
            )

            contents: List[Any] = [prompt]
            for page_num, img_bytes in rendered_images:
                contents.append(f"Page {page_num}:")
                contents.append(types.Part.from_bytes(data=img_bytes, mime_type="image/png"))

            try:
                response = client.models.generate_content(
                    model=self.model,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        temperature=0.1,
                        response_mime_type="application/json"
                    )
                )
            except Exception as err:
                err_str = str(err)
                if ("404" in err_str or "NOT_FOUND" in err_str) and self.model != "gemini-flash-latest":
                    logger.warning(f"Gemini VLM model '{self.model}' unavailable (404). Retrying with 'gemini-flash-latest'.")
                    response = client.models.generate_content(
                        model="gemini-flash-latest",
                        contents=contents,
                        config=types.GenerateContentConfig(
                            temperature=0.1,
                            response_mime_type="application/json"
                        )
                    )
                else:
                    raise
            raw_text = (response.text or "").strip()
            parsed = json.loads(raw_text)
            return parsed

        try:
            executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
            try:
                future = executor.submit(_invoke_gemini)
                parsed = future.result(timeout=timeout_sec)
            finally:
                executor.shutdown(wait=False, cancel_futures=True)

            return {
                "vlm_used": True,
                "vlm_available": True,
                "provider": self.provider,
                "model": self.model,
                "status": "completed",
                "has_visual_content": True,
                "is_blank": bool(parsed.get("is_blank", False)),
                "contains_meaningful_content": bool(parsed.get("contains_meaningful_content", False)),
                "content_types": parsed.get("content_types", []),
                "readability": parsed.get("readability", "readable"),
                "relevance": parsed.get("relevance", "uncertain"),
                "extracted_pages": parsed.get("extracted_pages", []),
                "summary": parsed.get("summary", "VLM visual analysis completed."),
                "error": None
            }
        except concurrent.futures.TimeoutError:
            logger.warning(f"VLM analysis timed out after {timeout_sec}s for {filename}")
            return {
                "vlm_used": True,
                "vlm_available": True,
                "provider": self.provider,
                "model": self.model,
                "status": "timeout",
                "has_visual_content": True,
                "is_blank": False,
                "contains_meaningful_content": None,
                "content_types": ["image_or_visual_content"],
                "extracted_pages": [],
                "summary": f"VLM visual inspection timed out after {timeout_sec:.1f}s. Routed for manual review.",
                "error": f"VLM API timeout after {timeout_sec:.1f}s"
            }
        except Exception as e:
            logger.error(f"VLM API error for {filename}: {e}")
            return {
                "vlm_used": True,
                "vlm_available": True,
                "provider": self.provider,
                "model": self.model,
                "status": "vlm_error",
                "has_visual_content": True,
                "is_blank": False,
                "contains_meaningful_content": None,
                "content_types": ["image_or_visual_content"],
                "extracted_pages": [],
                "summary": f"VLM API failed during visual analysis ({str(e)}). Routed for manual review.",
                "error": str(e)
            }


vlm_service = VLMDocumentService()
