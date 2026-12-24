from pathlib import Path
import threading,os,httpx
from functools import lru_cache
os.environ.setdefault("ANONYMIZED_TELEMETRY","False")
lock=threading.Lock()
def embed(texts):
    with httpx.Client(timeout=20,trust_env=False) as c:
        return c.post("http://127.0.0.1:11434/api/embed",json={"model":"all-minilm","input":texts}).raise_for_status().json()["embeddings"]

@lru_cache(maxsize=1)
def index():
    import chromadb
    db=chromadb.EphemeralClient()
    collection=db.get_or_create_collection("dwell_runbooks",embedding_function=None,metadata={"hnsw:space":"cosine"})
    files=sorted((Path(__file__).parent/"history").glob("*.md"))
    docs=[f.read_text()[:3000] for f in files]
    collection.upsert(ids=[f.name for f in files],documents=docs,embeddings=embed(docs))
    return collection

def search(text):
    with lock:
        hits=index().query(query_embeddings=embed([text[:1200]]),n_results=2)
        return [dict(file=f,excerpt=d,similarity=round(1-dist,3)) for f,d,dist in zip(hits["ids"][0],hits["documents"][0],hits["distances"][0])]
