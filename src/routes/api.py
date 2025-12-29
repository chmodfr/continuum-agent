"""API routes for processing"""
import uuid
import asyncio
from pathlib import Path
from typing import Optional, List
from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks, Form
from fastapi.responses import FileResponse, Response
import aiofiles
import httpx

from src.config import settings
from src.models.schemas import (
    BookStructure, ProcessingConfig, ProcessingJob, JobStatus,
    TTSConfig, X4Profile
)
from src.services.epub_parser import parser
from src.services.paginator import paginator
from src.services.tts import create_tts, PiperTTS
from src.services.sync import sync_service
from src.services.output import create_output_generator

router = APIRouter()

# In-memory job storage
jobs: dict[str, ProcessingJob] = {}
book_structures: dict[str, BookStructure] = {}
batch_jobs: dict[str, dict] = {}


# ============================================
# Voice Management
# ============================================

@router.get("/voices")
async def list_voices():
    """List all available Piper voices"""
    voices = PiperTTS.list_available_voices()
    return {"voices": voices}


@router.get("/voices/{voice_id}/preview")
async def preview_voice(voice_id: str, text: Optional[str] = None):
    """Generate audio preview for a voice"""
    voices = PiperTTS.list_available_voices()
    
    voice = next((v for v in voices if v["id"] == voice_id), None)
    if not voice:
        raise HTTPException(404, "Voice not found")
    
    try:
        tts = create_tts(Path(voice["path"]), use_gpu=True)
        audio_bytes = tts.generate_preview(text)
        
        if audio_bytes:
            return Response(content=audio_bytes, media_type="audio/mpeg")
        else:
            raise HTTPException(500, "Failed to generate preview")
    except Exception as e:
        raise HTTPException(500, f"Error: {str(e)}")


# ============================================
# Single Book Processing
# ============================================

@router.post("/upload")
async def upload_epub(file: UploadFile = File(...)):
    """Upload EPUB and get parsed structure"""
    if not file.filename.endswith('.epub'):
        raise HTTPException(400, "File must be an EPUB")
    
    temp_path = settings.input_dir / file.filename
    async with aiofiles.open(temp_path, 'wb') as f:
        content = await file.read()
        await f.write(content)
    
    try:
        book = parser.parse(temp_path, settings.output_dir / "_temp")
        book_id = parser.generate_book_id(temp_path)
        
        book_structures[book_id] = book
        
        return {
            "book_id": book_id,
            "filename": file.filename,
            "structure": book.model_dump()
        }
    except Exception as e:
        raise HTTPException(500, f"Failed to parse EPUB: {str(e)}")


@router.post("/process")
async def start_processing(
    config: ProcessingConfig,
    background_tasks: BackgroundTasks
):
    """Start processing job"""
    if not config.book_id or config.book_id not in book_structures:
        raise HTTPException(400, "Invalid book_id. Upload EPUB first.")
    
    job_id = str(uuid.uuid4())[:8]
    job = ProcessingJob(job_id=job_id, status=JobStatus.PENDING)
    jobs[job_id] = job
    
    background_tasks.add_task(process_book, job_id, config)
    
    return {"job_id": job_id, "status": job.status}


async def process_book(job_id: str, config: ProcessingConfig):
    """Background task to process book"""
    job = jobs[job_id]
    book = book_structures[config.book_id]
    output_gen = create_output_generator()
    
    try:
        job.status = JobStatus.PARSING
        job.message = "Paginando conteudo..."
        
        included = config.included_chapters if config.included_chapters else list(range(len(book.chapters)))
        pages = paginator.paginate(book, included)
        job.progress = 0.1
        
        output_gen.save_pages(config.book_id, pages)
        job.progress = 0.2
        
        audio_info = None
        if config.generate_audio:
            job.status = JobStatus.GENERATING_AUDIO
            job.message = "Gerando audio..."
            
            text_for_tts = paginator.get_text_for_tts(pages)
            paragraphs = text_for_tts.split('\n')
            
            book_dir = settings.output_dir / config.book_id
            book_dir.mkdir(parents=True, exist_ok=True)
            text_path = book_dir / "text.txt"
            with open(text_path, 'w', encoding='utf-8') as f:
                f.write(text_for_tts)
            
            # Find voice model
            voices = PiperTTS.list_available_voices()
            voice = next((v for v in voices if v["id"] == config.tts.voice), None)
            model_path = Path(voice["path"]) if voice else None
            
            tts = create_tts(model_path, config.tts.use_gpu)
            audio_path = book_dir / "audio" / "full.mp3"
            audio_path.parent.mkdir(parents=True, exist_ok=True)
            
            def progress_callback(current, total, message):
                job.progress = 0.2 + (current / total) * 0.5
                job.message = message
                return job.status != JobStatus.CANCELLED
            
            audio_info = tts.generate_audiobook(paragraphs, audio_path, progress_callback)
            audio_info['voice'] = config.tts.voice
            
            # Sync
            job.status = JobStatus.SYNCING
            job.message = "Sincronizando texto e audio..."
            job.progress = 0.75
            
            sync_output = book_dir / "sync_raw.json"
            sync = sync_service.generate_sync(audio_path, text_path, sync_output)
            
            if sync:
                paragraphs_flat = paginator.get_paragraphs_flat(pages)
                sync = sync_service.map_sync_to_pages(sync, paragraphs_flat)
                output_gen.save_sync(config.book_id, sync)
            
            text_path.unlink(missing_ok=True)
            sync_output.unlink(missing_ok=True)
        
        job.status = JobStatus.PACKAGING
        job.message = "Empacotando..."
        job.progress = 0.9
        
        meta = output_gen.generate_meta(config.book_id, book, pages, audio_info)
        output_gen.save_meta(config.book_id, meta)
        output_gen.save_progress(config.book_id)
        
        zip_path = output_gen.create_zip(config.book_id)
        
        job.status = JobStatus.COMPLETED
        job.progress = 1.0
        job.message = "Concluido!"
        job.output_path = str(zip_path)
        
    except Exception as e:
        job.status = JobStatus.FAILED
        job.error = str(e)
        job.message = f"Erro: {str(e)}"


@router.get("/status/{job_id}")
async def get_job_status(job_id: str):
    """Get job status"""
    if job_id not in jobs:
        raise HTTPException(404, "Job not found")
    return jobs[job_id].model_dump()


@router.post("/cancel/{job_id}")
async def cancel_job(job_id: str):
    """Cancel a running job"""
    if job_id not in jobs:
        raise HTTPException(404, "Job not found")
    jobs[job_id].status = JobStatus.CANCELLED
    return {"message": "Job cancelled"}


@router.get("/download/{job_id}")
async def download_result(job_id: str):
    """Download processed ZIP"""
    if job_id not in jobs:
        raise HTTPException(404, "Job not found")
    
    job = jobs[job_id]
    if job.status != JobStatus.COMPLETED:
        raise HTTPException(400, f"Job not completed. Status: {job.status}")
    
    if not job.output_path or not Path(job.output_path).exists():
        raise HTTPException(404, "Output file not found")
    
    return FileResponse(
        job.output_path,
        media_type="application/zip",
        filename=Path(job.output_path).name
    )


@router.post("/send-to-server/{job_id}")
async def send_to_server(job_id: str):
    """Send processed book to Continuum Server"""
    if job_id not in jobs:
        raise HTTPException(404, "Job not found")
    
    job = jobs[job_id]
    if job.status != JobStatus.COMPLETED:
        raise HTTPException(400, f"Job not completed")
    
    try:
        async with httpx.AsyncClient() as client:
            with open(job.output_path, 'rb') as f:
                files = {'file': (Path(job.output_path).name, f, 'application/zip')}
                response = await client.post(
                    f"{settings.server_url}/api/books/upload",
                    files=files,
                    timeout=60.0
                )
            
            if response.status_code == 200:
                return {"success": True, "data": response.json()}
            else:
                raise HTTPException(response.status_code, response.text)
                
    except httpx.RequestError as e:
        raise HTTPException(500, f"Server connection error: {str(e)}")


# ============================================
# Batch Processing
# ============================================

@router.post("/batch/upload")
async def batch_upload(files: List[UploadFile] = File(...)):
    """Upload multiple EPUBs for batch processing"""
    results = []
    
    for file in files:
        if not file.filename.endswith('.epub'):
            results.append({"filename": file.filename, "error": "Not an EPUB"})
            continue
        
        temp_path = settings.input_dir / file.filename
        async with aiofiles.open(temp_path, 'wb') as f:
            content = await file.read()
            await f.write(content)
        
        try:
            book = parser.parse(temp_path, settings.output_dir / "_temp")
            book_id = parser.generate_book_id(temp_path)
            book_structures[book_id] = book
            
            results.append({
                "filename": file.filename,
                "book_id": book_id,
                "title": book.title,
                "author": book.author,
                "chapters": len(book.chapters),
                "words": book.total_words
            })
        except Exception as e:
            results.append({"filename": file.filename, "error": str(e)})
    
    return {"uploaded": results}


@router.post("/batch/process")
async def start_batch_processing(
    book_ids: List[str],
    generate_audio: bool = True,
    voice_id: str = None,
    use_gpu: bool = True,
    background_tasks: BackgroundTasks = None
):
    """Start batch processing for multiple books"""
    batch_id = str(uuid.uuid4())[:8]
    
    batch_jobs[batch_id] = {
        "batch_id": batch_id,
        "status": "processing",
        "total": len(book_ids),
        "completed": 0,
        "failed": 0,
        "current_book": None,
        "results": []
    }
    
    background_tasks.add_task(
        process_batch, 
        batch_id, 
        book_ids, 
        generate_audio, 
        voice_id, 
        use_gpu
    )
    
    return {"batch_id": batch_id, "total": len(book_ids)}


async def process_batch(
    batch_id: str,
    book_ids: List[str],
    generate_audio: bool,
    voice_id: str,
    use_gpu: bool
):
    """Background task for batch processing"""
    batch = batch_jobs[batch_id]
    
    for book_id in book_ids:
        if book_id not in book_structures:
            batch["failed"] += 1
            batch["results"].append({"book_id": book_id, "error": "Book not found"})
            continue
        
        batch["current_book"] = book_structures[book_id].title
        
        try:
            # Create job config
            config = ProcessingConfig(
                book_id=book_id,
                generate_audio=generate_audio,
                tts=TTSConfig(voice=voice_id or "pt_BR-faber-medium", use_gpu=use_gpu)
            )
            
            # Create individual job
            job_id = str(uuid.uuid4())[:8]
            job = ProcessingJob(job_id=job_id, status=JobStatus.PENDING)
            jobs[job_id] = job
            
            # Process synchronously in batch context
            await asyncio.get_event_loop().run_in_executor(
                None, 
                lambda: asyncio.run(process_book_sync(job_id, config))
            )
            
            batch["completed"] += 1
            batch["results"].append({
                "book_id": book_id,
                "job_id": job_id,
                "status": jobs[job_id].status,
                "output": jobs[job_id].output_path
            })
            
        except Exception as e:
            batch["failed"] += 1
            batch["results"].append({"book_id": book_id, "error": str(e)})
    
    batch["status"] = "completed"
    batch["current_book"] = None


async def process_book_sync(job_id: str, config: ProcessingConfig):
    """Synchronous wrapper for process_book"""
    await process_book(job_id, config)


@router.get("/batch/status/{batch_id}")
async def get_batch_status(batch_id: str):
    """Get batch processing status"""
    if batch_id not in batch_jobs:
        raise HTTPException(404, "Batch not found")
    return batch_jobs[batch_id]


@router.get("/batch/download/{batch_id}")
async def download_batch(batch_id: str):
    """Download all completed books from batch as single ZIP"""
    import zipfile
    
    if batch_id not in batch_jobs:
        raise HTTPException(404, "Batch not found")
    
    batch = batch_jobs[batch_id]
    if batch["status"] != "completed":
        raise HTTPException(400, "Batch not completed")
    
    # Create combined ZIP
    combined_zip_path = settings.output_dir / f"batch_{batch_id}.zip"
    
    with zipfile.ZipFile(combined_zip_path, 'w') as combined_zip:
        for result in batch["results"]:
            if "output" in result and result["output"]:
                output_path = Path(result["output"])
                if output_path.exists():
                    combined_zip.write(output_path, output_path.name)
    
    return FileResponse(
        combined_zip_path,
        media_type="application/zip",
        filename=f"batch_{batch_id}.zip"
    )


# ============================================
# X4 Preview
# ============================================

@router.get("/x4-preview/{book_id}/{page_num}")
async def get_x4_preview(book_id: str, page_num: int, profile: str = "x4_fast"):
    """Get X4 preview image for a page"""
    from src.services.x4_preview import create_preview
    from src.models.x4_profiles import get_profile
    
    if book_id not in book_structures:
        raise HTTPException(404, "Book not found")
    
    book = book_structures[book_id]
    pages = paginator.paginate(book)
    
    if page_num >= len(pages):
        raise HTTPException(404, "Page not found")
    
    page = pages[page_num]
    text = '\n\n'.join(block.text for block in page.content if block.type == "text")
    
    x4_profile = get_profile(profile)
    preview = create_preview(x4_profile)
    img_bytes = preview.render_to_bytes(text, page_num, len(pages))
    
    return Response(content=img_bytes, media_type="image/png")
