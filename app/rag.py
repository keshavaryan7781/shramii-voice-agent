from functools import lru_cache

from fastembed import TextEmbedding
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.vectorstores import InMemoryVectorStore

from app import llm
from app.config import ROOT


class LocalEmbeddings(Embeddings):
    def __init__(self):
        self.model = TextEmbedding("BAAI/bge-small-en-v1.5", cache_dir=str(ROOT / ".cache"))

    def embed_documents(self, texts):
        return [v.tolist() for v in self.model.embed(texts)]

    def embed_query(self, text):
        return next(iter(self.model.query_embed(text))).tolist()


def load_sections() -> list[Document]:
    docs = []
    for name in ("faq.md", "prices.md"):
        for section in (ROOT / "data" / name).read_text().split("## ")[1:]:
            docs.append(Document(section.strip(), metadata={"source": name, "title": section.splitlines()[0]}))
    return docs


@lru_cache
def retriever():
    store = InMemoryVectorStore(LocalEmbeddings())
    store.add_documents(load_sections())
    return store.as_retriever(search_kwargs={"k": 3})


def answer(question: str, language: str) -> tuple[str | None, list[str]]:
    docs = retriever().invoke(question)
    result = llm.answer_from_context(question, "\n\n".join(d.page_content for d in docs), language)
    return (result.answer if result.answerable and result.answer.strip() else None), [d.metadata["title"] for d in docs]
