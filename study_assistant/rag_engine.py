# rag_engine.py
# Handles: multi-format loading (PDF, DOCX, PPTX, XLSX, CSV)
#          → chunking → batched embedding → FAISS indexing → QA chain
# Uses modern LangChain LCEL — no deprecated imports

import os
import math
import pandas as pd

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_ollama import OllamaEmbeddings, OllamaLLM
from langchain_core.prompts import PromptTemplate
from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser


# ── Constants ──────────────────────────────────────────────────────────────────
EMBED_MODEL   = "nomic-embed-text"
LLM_MODEL     = "gemma3:4b"
CHUNK_SIZE    = 600
CHUNK_OVERLAP = 80
TOP_K_CHUNKS  = 3
EMBED_BATCH   = 64

SUPPORTED_EXTS = {".pdf", ".docx", ".pptx", ".xlsx", ".csv",
                  ".jpg", ".jpeg", ".png", ".webp", ".gif"}

IMAGE_EXTS     = {".jpg", ".jpeg", ".png", ".webp", ".gif"}


# ── Prompt: Notes Only mode ────────────────────────────────────────────────────
QA_PROMPT = PromptTemplate(
    input_variables=["history", "context", "question"],
    template="""You are a focused and helpful study assistant with memory of this conversation.
Your job is to answer questions using ONLY the content from the student's own uploaded notes.

Rules:
- Answer clearly and concisely.
- If the answer is not present in the context, respond exactly with:
  "I couldn't find this in your uploaded notes."
- Never make up information.
- Use bullet points for multi-part answers.
- If the student refers to something from earlier in the conversation (e.g. "explain that more",
  "what about the previous topic", "continue"), use the conversation history to understand
  what they mean and respond accordingly.

---
Conversation so far (most recent last):
{history}

---
Context (from uploaded notes):
{context}

---
Current question: {question}

Answer:"""
)

# ── Prompt: Solve Mode ─────────────────────────────────────────────────────────
SOLVE_PROMPT = PromptTemplate(
    input_variables=["history", "context", "question"],
    template="""You are an expert study assistant and problem solver with memory of this conversation.
The student has uploaded their own notes and study material. Use them as your reference base.
Then apply your full reasoning ability to answer the question — even if it requires
solving a new problem, deriving a formula, working through calculations, or explaining
a concept that may not be explicitly written in the notes.

Guidelines:
- If the student refers to something from earlier (e.g. "solve the next part", "use the same formula",
  "what about this variation"), use the conversation history to understand the full context.
- First check if the notes contain relevant theory, formulas, or examples.
- If they do — use that as your foundation and build upon it to solve the problem.
- If the notes don't cover it directly — use your own knowledge to answer fully.
- Show step-by-step working for numerical or derivation problems.
- Clearly state formulas before using them.
- Use bullet points or numbered steps for clarity.
- At the end, briefly mention whether the answer was based on the notes, your reasoning, or both.

---
Conversation so far (most recent last):
{history}

---
Reference material (from student's uploaded notes):
{context}

---
Current question / problem to solve:
{question}

Solution:"""
)


# ══════════════════════════════════════════════════════════════════════════════
# FORMAT-SPECIFIC LOADERS
# ══════════════════════════════════════════════════════════════════════════════

def _load_pdf(path: str) -> list[Document]:
    return PyPDFLoader(path).load()


def _load_docx(path: str) -> list[Document]:
    import docx
    doc   = docx.Document(path)
    paras = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    text  = "\n\n".join(paras)
    return [Document(page_content=text, metadata={"source": path, "page": 1, "type": "docx"})]


def _load_pptx(path: str) -> list[Document]:
    from pptx import Presentation
    prs  = Presentation(path)
    docs = []
    for i, slide in enumerate(prs.slides, start=1):
        texts = [shape.text.strip() for shape in slide.shapes if hasattr(shape, "text") and shape.text.strip()]
        if texts:
            docs.append(Document(
                page_content="\n".join(texts),
                metadata={"source": path, "page": i, "type": "pptx"}
            ))
    return docs


def _load_xlsx(path: str) -> list[Document]:
    docs = []
    xl   = pd.ExcelFile(path)
    for sheet in xl.sheet_names:
        df   = xl.parse(sheet).fillna("")
        text = f"Sheet: {sheet}\n\n" + df.to_string(index=False)
        docs.append(Document(page_content=text, metadata={"source": path, "page": 1, "type": "xlsx", "sheet": sheet}))
    return docs


def _load_csv(path: str) -> list[Document]:
    df   = pd.read_csv(path).fillna("")
    text = df.to_string(index=False)
    return [Document(page_content=text, metadata={"source": path, "page": 1, "type": "csv"})]


def _load_image(path: str) -> list[Document]:
    """
    Send image to Gemma 3 4B vision model via Ollama.
    Gemma reads the image and returns a detailed text description
    covering all visible text, diagrams, formulas, tables, and content.
    That description is stored as a Document for RAG retrieval.
    """
    import ollama

    with open(path, "rb") as f:
        img_bytes = f.read()

    print(f"[INFO] Sending image to {LLM_MODEL} vision model for analysis...")

    try:
        response = ollama.chat(
            model=LLM_MODEL,
            messages=[{
                "role": "user",
                "content": (
                    "You are a study assistant helping a student index their study materials. "
                    "Carefully examine this image and provide a thorough, detailed description of:\n"
                    "- All text visible (transcribe it exactly)\n"
                    "- All diagrams, charts, or figures (describe them in detail)\n"
                    "- All mathematical formulas or equations (write them out clearly)\n"
                    "- Any tables (describe structure and content)\n"
                    "- Any labels, annotations, or captions\n"
                    "Be as detailed and complete as possible so this content can be searched and used for study."
                ),
                "images": [img_bytes]
            }]
        )
        description = response["message"]["content"]
        print(f"[INFO] Image analysis complete — {len(description)} characters extracted")
    except Exception as e:
        description = f"[Image could not be analysed: {e}]"
        print(f"[WARNING] Image analysis failed: {e}")

    return [Document(
        page_content=description,
        metadata={"source": path, "page": 1, "type": "image"}
    )]


_LOADERS = {
    ".pdf":  _load_pdf,
    ".docx": _load_docx,
    ".pptx": _load_pptx,
    ".xlsx": _load_xlsx,
    ".csv":  _load_csv,
    ".jpg":  _load_image,
    ".jpeg": _load_image,
    ".png":  _load_image,
    ".webp": _load_image,
    ".gif":  _load_image,
}


# ══════════════════════════════════════════════════════════════════════════════
# STEP 1 — Load & Chunk
# ══════════════════════════════════════════════════════════════════════════════
def load_and_split(file_paths: list) -> list[Document]:
    """
    Accepts either:
      - list of str paths (legacy), OR
      - list of (temp_path, original_name) tuples

    Stores the original filename in metadata["source"] so source cards
    display the real name (e.g. "abc.pdf") not the temp name.
    """
    all_docs: list[Document] = []

    for item in file_paths:
        # Support both plain path strings and (path, original_name) tuples
        if isinstance(item, tuple):
            path, original_name = item
        else:
            path, original_name = item, os.path.basename(item)

        ext    = os.path.splitext(path)[1].lower()
        loader = _LOADERS.get(ext)
        if loader is None:
            print(f"[WARNING] Unsupported format, skipping: {original_name}")
            continue
        try:
            docs = loader(path)
            # ── Overwrite source metadata with the original filename ──────────
            for doc in docs:
                doc.metadata["source"] = original_name
            all_docs.extend(docs)
            print(f"[INFO] Loaded {len(docs)} section(s) from {original_name}")
        except Exception as e:
            print(f"[WARNING] Could not read {original_name}: {e}")

    if not all_docs:
        raise ValueError(
            "Could not extract text from any uploaded file. "
            "Make sure files are not password-protected or corrupted."
        )

    splitter = RecursiveCharacterTextSplitter(
        chunk_size    = CHUNK_SIZE,
        chunk_overlap = CHUNK_OVERLAP,
        separators    = ["\n\n", "\n", ". ", " ", ""]
    )
    chunks = splitter.split_documents(all_docs)
    print(f"[INFO] Total: {len(all_docs)} sections → {len(chunks)} chunks")
    return chunks


# ══════════════════════════════════════════════════════════════════════════════
# STEP 2 — Build FAISS Vectorstore (batched)
# ══════════════════════════════════════════════════════════════════════════════
def build_vectorstore(
    chunks: list[Document],
    progress_callback=None
) -> FAISS:
    embeddings  = OllamaEmbeddings(model=EMBED_MODEL)
    total       = len(chunks)
    num_batches = math.ceil(total / EMBED_BATCH)
    vectorstore = None

    for i in range(num_batches):
        start = i * EMBED_BATCH
        end   = min(start + EMBED_BATCH, total)
        batch = chunks[start:end]
        try:
            if vectorstore is None:
                vectorstore = FAISS.from_documents(batch, embeddings)
            else:
                vectorstore.merge_from(FAISS.from_documents(batch, embeddings))
            if progress_callback:
                progress_callback(end, total)
        except Exception as e:
            raise RuntimeError(
                f"Embedding failed at batch {i+1}/{num_batches}. "
                f"Make sure Ollama is running.\nDetails: {e}"
            )

    print(f"[INFO] FAISS index complete — {total} vectors")
    return vectorstore


# ══════════════════════════════════════════════════════════════════════════════
# STEP 3 — QA Chain
# Accepts: {"query": str, "mode": "notes"|"solve", "history": list[dict]}
# history format: [{"question": "...", "answer": "..."}, ...]
# Returns: {"result": str, "source_documents": list[Document]}
# ══════════════════════════════════════════════════════════════════════════════

# How many past Q&A pairs to include in context (keep low for small model)
MAX_HISTORY = 1

def get_qa_chain(vectorstore: FAISS):
    retriever = vectorstore.as_retriever(search_kwargs={"k": TOP_K_CHUNKS})
    llm       = OllamaLLM(model=LLM_MODEL, temperature=0.2, num_ctx=2048)

    def format_docs(docs: list[Document]) -> str:
        return "\n\n".join(doc.page_content for doc in docs)

    def format_history(history: list[dict]) -> str:
        """
        Convert last MAX_HISTORY Q&A pairs into a readable string for the prompt.
        Returns 'No prior conversation.' if history is empty.
        """
        if not history:
            return "No prior conversation."
        # Take only the last MAX_HISTORY exchanges
        recent = history[-MAX_HISTORY:]
        lines  = []
        for i, entry in enumerate(recent, start=1):
            lines.append(f"Q{i}: {entry['question']}")
            lines.append(f"A{i}: {entry['answer']}\n")
        return "\n".join(lines)

    class RAGChain:
        def invoke(self, inputs: dict) -> dict:
            query    = inputs["query"]
            mode     = inputs.get("mode", "notes")
            history  = inputs.get("history", [])    # list of past {"question","answer"} dicts

            src_docs = retriever.invoke(query)
            context  = format_docs(src_docs)
            hist_str = format_history(history)

            prompt = SOLVE_PROMPT if mode == "solve" else QA_PROMPT
            filled = prompt.format(
                history  = hist_str,
                context  = context,
                question = query
            )
            answer = llm.invoke(filled)

            return {
                "result":           answer,
                "source_documents": src_docs
            }

    return RAGChain()
