import logging
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional
import json

from .config import MODEL_NAME, DB_PATH, PDF_DIR, VECTOR_STORE_PATH
from .agent_graph import create_agent

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Hybrid RAG Agent API", version="1.0.0")

agent = None
chunks_cache = []


class QueryRequest(BaseModel):
    query: Optional[str] = None
    question: Optional[str] = None
    stream: bool = False
    disable_cache: bool = False
    
    def get_question(self) -> str:
        """Get question from either query or question field"""
        return self.query or self.question or ""


class QueryResponse(BaseModel):
    answer: str
    sources: list
    route: str
    sql_query: Optional[str] = None
    sql_valid: Optional[bool] = None
    cached: bool = False


def initialize_agent():
    global agent, chunks_cache
    logger.info("Initializing agent...")
    agent, chunks_cache = create_agent()
    logger.info("Agent initialized successfully")


@app.on_event("startup")
async def startup_event():
    initialize_agent()


@app.get("/")
async def root():
    return {"status": "ok", "service": "Hybrid RAG Agent", "model": MODEL_NAME}


@app.get("/health")
async def health():
    vector_count = 0
    if agent and hasattr(agent, 'retriever') and hasattr(agent.retriever, 'vector_store'):
        vector_count = agent.retriever.vector_store.get_count()
    
    chunks_count = max(len(chunks_cache), vector_count)
    
    return {
        "status": "ok",
        "db_exists": DB_PATH.exists(),
        "pdf_dir_exists": PDF_DIR.exists(),
        "vector_store_exists": VECTOR_STORE_PATH.exists(),
        "chunks_loaded": chunks_count,
    }


@app.post("/query", response_model=QueryResponse)
async def query(request: QueryRequest):
    if not agent:
        raise HTTPException(status_code=503, detail="Agent not initialized")

    q = request.get_question()
    if not q:
        raise HTTPException(status_code=422, detail="Field required: provide 'query' (preferred) or 'question'")

    if request.stream:
        return StreamingResponse(
            stream_query(q, disable_cache=request.disable_cache),
            media_type="text/event-stream",
        )

    result = agent.invoke(q, stream=False, disable_cache=request.disable_cache)
    
    # Ensure all required fields are present
    if "cached" not in result:
        result["cached"] = False
    if "sql_query" not in result:
        result["sql_query"] = None
    if "sql_valid" not in result:
        result["sql_valid"] = None

    return QueryResponse(**result)


def stream_query(q: str, disable_cache: bool = False):
    if not agent:
        yield f"data: {json.dumps({'error': 'Agent not initialized'})}\n\n"
        return

    try:
        result = agent.invoke(q, stream=False, disable_cache=disable_cache)
    except TypeError:
        result = agent.invoke(q, stream=False)

    answer = result.get("answer", "")
    words = answer.split()

    for i in range(0, len(words), 3):
        chunk = " ".join(words[i:i + 3]) + (" " if i + 3 < len(words) else "")
        yield f"data: {json.dumps({'chunk': chunk, 'done': False})}\n\n"

    yield f"data: {json.dumps({'chunk': '', 'done': True, 'answer': answer, 'sources': result.get('sources', []), 'route': result.get('route', ''), 'sql_query': result.get('sql_query'), 'sql_valid': result.get('sql_valid'), 'cached': result.get('cached', False)})}\n\n"


if __name__ == "__main__":
    import uvicorn
    from .config import API_HOST, API_PORT
    uvicorn.run(app, host=API_HOST, port=API_PORT)
