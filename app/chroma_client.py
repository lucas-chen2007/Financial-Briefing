from __future__ import annotations

import requests

from .config import settings


def embed_text(text: str) -> list[float]:
    response = requests.post(
        f'{settings.ollama_url}/api/embed',
        json={'model': settings.ollama_embed_model, 'input': text},
        timeout=300,
    )
    response.raise_for_status()
    data = response.json()
    if 'embedding' in data:
        return data['embedding']
    if data.get('embeddings'):
        return data['embeddings'][0]
    raise RuntimeError(f'Ollama returned no embedding: {data}')


def upsert_document(doc_id: str, document: str, embedding: list[float]) -> dict:
    response = requests.post(
        f'{settings.chroma_url}/api/v2/tenants/default_tenant/databases/default_database/collections/{settings.chroma_collection_id}/upsert',
        json={
            'ids': [doc_id],
            'documents': [document],
            'embeddings': [embedding],
            'metadatas': [{'timestamp': doc_id}],
        },
        headers={'Content-Type': 'application/json', 'Accept': 'application/json'},
        timeout=300,
    )
    response.raise_for_status()
    return response.json() if response.content else {'status': 'ok'}


def query_similar_context(embedding: list[float], n_results: int = 3) -> str:
    response = requests.post(
        f'{settings.chroma_url}/api/v2/tenants/default_tenant/databases/default_database/collections/{settings.chroma_collection_id}/query',
        json={'query_embeddings': [embedding], 'n_results': n_results},
        timeout=300,
    )
    response.raise_for_status()
    data = response.json()
    docs = data.get('documents', [[]])
    return '\n\n'.join(docs[0]) if docs and docs[0] else ''
