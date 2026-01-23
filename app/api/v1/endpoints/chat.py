from collections import defaultdict
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, UploadFile, Form
from typing import Literal, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.ai.agent.graph import get_app_graph, initialize_graph
from app.constants.dietary_preferences import DietaryPreference
from app.db.database import get_db
from app.schemas.personalized import AITone, SupportType
from app.core.logger import get_logger
import os, shutil, asyncio
from uuid import uuid4
from concurrent.futures import ThreadPoolExecutor
from app.db.memory_repo import count_today_messages
import traceback

logger = get_logger(__name__)
router = APIRouter(tags=["MamaBot"])

_graph_initialized = False
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Thread pool for blocking I/O
executor = ThreadPoolExecutor(max_workers=2)


def extract_pdf_text(file_path: str) -> str:
    """Extract text from PDF (blocking operation)"""
    try:
        logger.info(f"[extract_pdf_text] Starting PDF extraction: {file_path}")
        from PyPDF2 import PdfReader
        reader = PdfReader(file_path)
        logger.debug(f"[extract_pdf_text] PDF has {len(reader.pages)} pages")
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
        result = text if text.strip() else ""
        logger.info(f"[extract_pdf_text] Extracted {len(result)} characters")
        return result
    except Exception as e:
        logger.error(f"[extract_pdf_text] ERROR: {type(e).__name__}: {e}", exc_info=True)
        return ""


def extract_docx_text(file_path: str) -> str:
    """Extract text from DOCX (blocking operation)"""
    try:
        logger.info(f"[extract_docx_text] Starting DOCX extraction: {file_path}")
        from docx import Document
        doc = Document(file_path)
        text = "\n".join(p.text for p in doc.paragraphs)
        result = text if text.strip() else ""
        logger.info(f"[extract_docx_text] Extracted {len(result)} characters")
        return result
    except Exception as e:
        logger.error(f"[extract_docx_text] ERROR: {type(e).__name__}: {e}", exc_info=True)
        return ""




@router.post("/chat")
async def chat(
    user_id: str = Form(...),
    chat_id: str = Form(...),
    daily_query_limit: int = Form(10),
    message: Optional[str] = Form(None),
    mode: Literal["pregnancy", "postpartum"] = Form(...),
    pregnancy_week: Optional[int] = Form(None),
    postpartum_day: Optional[int] = Form(None),
    delivery_type: Optional[Literal["vaginal", "cesarean"]] = Form(None),
    language: Optional[str] = Form("de"),
    country: Optional[str] = Form(None),
    tone_of_ai: Optional[AITone] = Form(AITone.EMPATHETIC),
    support_type: Optional[SupportType] = Form(SupportType.EMOTIONAL),
    dietary_preferences: Optional[DietaryPreference] = Form(None),
    image: Optional[UploadFile] = None,
    file: Optional[UploadFile] = None,
    db: AsyncSession = Depends(get_db)
):
    global _graph_initialized
    try:

        if not _graph_initialized:
            initialize_graph()
            _graph_initialized = True

        graph = get_app_graph()

        # =========================
        # DAILY QUOTA CHECK
        # =========================
        used_today = await count_today_messages(db, user_id)

        if used_today >= daily_query_limit:
            return {
                "response": "You’ve reached your daily message limit. Please try again tomorrow.",
                "is_emergency": False,
                "quota_exceeded": True,
                "used_today": used_today,
                "limit": daily_query_limit,
            }



        def save_file(upload: UploadFile) -> Optional[str]:
            if not upload:
                return None
            ext = os.path.splitext(upload.filename)[1]
            file_path = os.path.join(UPLOAD_DIR, f"{uuid4().hex}{ext}")
            try:
                with open(file_path, "wb") as f:
                    shutil.copyfileobj(upload.file, f)
                return file_path
            except Exception as e:
                logger.error(f"Error saving file: {e}", exc_info=True)
                return None
            finally:
                upload.file.close()

        image_path = save_file(image)
        file_path = save_file(file)

        # Extract file text in thread pool (non-blocking)
        file_text = None
        if file_path:
            ext = os.path.splitext(file_path)[1].lower()
            try:
                loop = asyncio.get_running_loop()
                if ext == ".pdf":
                    file_text = await asyncio.wait_for(
                        loop.run_in_executor(executor, extract_pdf_text, file_path),
                        timeout=30.0
                    )
                elif ext in [".docx", ".doc"]:
                    file_text = await asyncio.wait_for(
                        loop.run_in_executor(executor, extract_docx_text, file_path),
                        timeout=30.0
                    )
                logger.info(f"File extracted: {len(file_text) if file_text else 0} chars")
            except asyncio.TimeoutError:
                logger.warning("File extraction timed out")
                file_text = None
            except Exception as e:
                logger.error(f"Error extracting file text: {e}", exc_info=True)
                file_text = None

        if mode == "pregnancy" and pregnancy_week is None:
            raise ValueError("pregnancy_week is required for pregnancy mode")

        if mode == "postpartum" and postpartum_day is None:
            raise ValueError("postpartum_day is required for postpartum mode")
        
        state_input = {
            "user_id": user_id,
            "chat_id": chat_id,
            "message": message,
            "image_path": image_path,
            "file_text": file_text,
            "mode": mode,
            "pregnancy_week": pregnancy_week,
            "postpartum_day": postpartum_day,
            "delivery_type": delivery_type,
            "language": language,
            "country": country,
            "tone_of_ai": tone_of_ai,
            "support_type": support_type,
            "dietary_preferences": dietary_preferences,
            "is_emergency": False,
            "db": db,
        }

        result = await asyncio.wait_for(
            graph.ainvoke(state_input, config={"configurable": {"thread_id": f"{user_id}:{chat_id}"}}),
            timeout=60.0
        )
        if image_path is not None and os.path.exists(image_path):
            os.remove(image_path)
        if file_path is not None and os.path.exists(file_path):
            os.remove(file_path)
        return {
            "response": result.get("response"),
            "is_emergency": result.get("is_emergency", False),
            "quota_exceeded": False,
            "used_today": used_today + 1,
            "limit": daily_query_limit,
        }

    except asyncio.TimeoutError:
        logger.error("ERROR: Graph invocation timed out")
        raise HTTPException(status_code=504, detail="Request timeout - processing took too long")
    except ValueError as e:
        logger.warning(f"Validation error: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception(f"ERROR: {type(e).__name__}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")