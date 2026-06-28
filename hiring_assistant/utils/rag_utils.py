"""
utils/rag_utils.py
==================
RAG Utility Engine — SmartHire Gen AI Hiring Assistant

Implements Steps 1 to 5 and Step 7 of the Gen AI Pipeline:
    1. Document Loading (TXT, PDF, DOCX)
    2. Data Preprocessing & Text Cleaning
    3. Text Chunking (RecursiveCharacterTextSplitter)
    4. Embedding & Vector Database (Hugging Face + Chroma DB)
    5. Conversational Memory (MongoDB with local JSON fallback)
    7. RAG Evaluation Metrics (LLM-as-a-judge Hallucination & Relevancy checks)
"""

import os
import re
import json
import time
from typing import List, Dict, Tuple, Any, Optional
from datetime import datetime

# LangChain Imports
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import TextLoader, PyPDFLoader
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document

# MongoDB & Connection
import pymongo
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError

# ─────────────────────────────────────────────────────────────────────
# STEP 1: DATA SOURCES & DOCUMENT INGESTION
# ─────────────────────────────────────────────────────────────────────

def load_document(filepath: str) -> List[Document]:
    """
    Load document files based on their extension.
    Supports PDF (.pdf) and Plain Text (.txt) formats.
    """
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"File not found: {filepath}")

    ext = os.path.splitext(filepath)[1].lower()
    
    if ext == ".txt":
        try:
            loader = TextLoader(filepath, encoding="utf-8")
            return loader.load()
        except UnicodeDecodeError:
            loader = TextLoader(filepath, encoding="latin-1")
            return loader.load()
    elif ext == ".pdf":
        loader = PyPDFLoader(filepath)
        return loader.load()
    elif ext == ".docx":
        # Fallback Word document parsing in case docx2txt is missing
        try:
            import docx2txt
            text = docx2txt.process(filepath)
        except ImportError:
            # Basic fallback: read raw string blocks
            try:
                with open(filepath, "r", encoding="utf-8", errors="replace") as f:
                    text = f.read()
            except Exception as e:
                raise ImportError(f"docx2txt not installed and fallback read failed: {e}")
        
        return [Document(page_content=text, metadata={"source": filepath})]
    else:
        raise ValueError(f"Unsupported file format: {ext}. Please upload .txt, .pdf, or .docx")


# ─────────────────────────────────────────────────────────────────────
# STEP 2: DATA PREPROCESSING
# ─────────────────────────────────────────────────────────────────────

def clean_extracted_text(text: str) -> str:
    """
    Standardize raw text data.
    Removes control characters, normalizes linebreaks, collapses redundant
    whitespaces, and converts Unicode symbols into ASCII equivalents.
    """
    if not text:
        return ""
    
    # Replace Windows newlines and tabs
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\t", " ")
    
    # Replace non-breaking spaces and smart quotes
    text = text.replace("\u00a0", " ")
    text = text.replace("\u201c", '"').replace("\u201d", '"')
    text = text.replace("\u2018", "'").replace("\u2019", "'")
    text = text.replace("\u2013", "-").replace("\u2014", "-")
    text = text.replace("\u2022", "*") # bullet points
    
    # Strip trailing whitespaces on each line
    lines = [line.strip() for line in text.split("\n")]
    
    # Remove consecutive empty lines (limit to max 1 empty line)
    cleaned_lines = []
    prev_was_empty = False
    for line in lines:
        if line == "":
            if not prev_was_empty:
                cleaned_lines.append("")
                prev_was_empty = True
        else:
            cleaned_lines.append(line)
            prev_was_empty = False
            
    return "\n".join(cleaned_lines).strip()


# ─────────────────────────────────────────────────────────────────────
# STEP 3: SPLITTING & CHUNKING
# ─────────────────────────────────────────────────────────────────────

def split_documents_into_chunks(
    documents: List[Document],
    chunk_size: int = 1000,
    chunk_overlap: int = 200
) -> List[Document]:
    """
    Split LangChain Documents into semantically coherent overlapping chunks.
    Uses RecursiveCharacterTextSplitter to split by paragraphs and sentences.
    """
    # Preprocess text before splitting
    for doc in documents:
        doc.page_content = clean_extracted_text(doc.page_content)
        
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        length_function=len
    )
    return splitter.split_documents(documents)


# ─────────────────────────────────────────────────────────────────────
# STEP 4: EMBEDDINGS & VECTOR DATABASE CONSTRUCTION
# ─────────────────────────────────────────────────────────────────────

# Global cache to avoid reloading embeddings multiple times
_embeddings_instance = None

def get_embeddings_model():
    """
    Instantiate and cache Hugging Face Embeddings.
    Uses sentence-transformers/all-MiniLM-L6-v2 which is free and runs locally.
    """
    global _embeddings_instance
    if _embeddings_instance is None:
        # Load local HuggingFace embeddings
        _embeddings_instance = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            model_kwargs={"device": "cpu"}
        )
    return _embeddings_instance


def build_vector_store(
    chunks: List[Document],
    persist_directory: str
) -> Chroma:
    """
    Create a local Chroma Vector Database index from text chunks.
    """
    embeddings = get_embeddings_model()
    
    # Ensure parent output dir exists
    os.makedirs(persist_directory, exist_ok=True)
    
    vector_store = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=persist_directory
    )
    return vector_store


def load_vector_store(persist_directory: str) -> Optional[Chroma]:
    """
    Load an existing Chroma Vector Database from disk.
    """
    if not os.path.exists(persist_directory) or not os.listdir(persist_directory):
        return None
    
    embeddings = get_embeddings_model()
    return Chroma(
        persist_directory=persist_directory,
        embedding_function=embeddings
    )


# ─────────────────────────────────────────────────────────────────────
# STEP 5: HYBRID CHAT MEMORY MANAGER (MongoDB + local JSON)
# ─────────────────────────────────────────────────────────────────────

class MongoDBOrLocalHistory:
    """
    Manages chat history memory.
    Tries to store logs inside a local MongoDB database ('smarthire_db').
    If MongoDB is offline, it automatically falls back to saving logs as 
    structured JSON files under the outputs directory.
    """

    def __init__(self, session_id: str, local_dir: str = "data/outputs/chat_history"):
        self.session_id = session_id
        self.local_dir = local_dir
        self.mongo_client = None
        self.db = None
        self.collection = None
        self.use_mongo = False
        
        os.makedirs(local_dir, exist_ok=True)
        self._init_mongodb()

    def _init_mongodb(self):
        """Try connecting to MongoDB server."""
        try:
            # Short timeout to fail fast if offline
            self.mongo_client = pymongo.MongoClient(
                "mongodb://localhost:27017/",
                serverSelectionTimeoutMS=2000
            )
            # Trigger call to verify connection
            self.mongo_client.server_info()
            self.db = self.mongo_client["smarthire_db"]
            self.collection = self.db["chat_logs"]
            self.use_mongo = True
            print("[RAG Memory] MongoDB connected successfully.")
        except (ConnectionFailure, ServerSelectionTimeoutError, Exception) as e:
            self.use_mongo = False
            print(f"[RAG Memory Warning] MongoDB connection failed ({str(e)}). Falling back to JSON files.")

    def add_message(self, role: str, content: str):
        """Append a message to the active session history."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        message = {
            "role": role,
            "content": content,
            "timestamp": timestamp
        }

        if self.use_mongo:
            try:
                self.collection.update_one(
                    {"session_id": self.session_id},
                    {
                        "$push": {"messages": message},
                        "$set": {"last_updated": timestamp}
                    },
                    upsert=True
                )
                return
            except Exception as e:
                print(f"[RAG Memory Error] MongoDB write failed, using JSON backup: {e}")
        
        # Local JSON Fallback
        filepath = os.path.join(self.local_dir, f"{self.session_id}.json")
        history = self.get_messages()
        history.append(message)
        
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump({
                "session_id": self.session_id,
                "last_updated": timestamp,
                "messages": history
            }, f, indent=2, ensure_ascii=False)

    def get_messages(self) -> List[Dict[str, str]]:
        """Retrieve all messages for this session."""
        if self.use_mongo:
            try:
                doc = self.collection.find_one({"session_id": self.session_id})
                if doc:
                    return doc.get("messages", [])
                return []
            except Exception as e:
                print(f"[RAG Memory Error] MongoDB read failed, reading JSON backup: {e}")

        # Local JSON Fallback
        filepath = os.path.join(self.local_dir, f"{self.session_id}.json")
        if os.path.exists(filepath):
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    return data.get("messages", [])
            except Exception:
                return []
        return []

    def clear(self):
        """Clear memory for the current session."""
        if self.use_mongo:
            try:
                self.collection.delete_one({"session_id": self.session_id})
                return
            except Exception:
                pass
        
        filepath = os.path.join(self.local_dir, f"{self.session_id}.json")
        if os.path.exists(filepath):
            try:
                os.remove(filepath)
            except Exception:
                pass


# ─────────────────────────────────────────────────────────────────────
# STEP 7: TESTING & RAG OPTIMIZATION (LLM-AS-A-JUDGE EVALUATION)
# ─────────────────────────────────────────────────────────────────────

def evaluate_rag_pipeline(
    query: str,
    answer: str,
    retrieved_docs: List[Document],
    llm: Any # Passed from app
) -> Dict[str, Any]:
    """
    Evaluate retrieval and answer accuracy using LLM-as-a-judge metrics.
    
    Metrics:
        1. Retrieval Context Relevance: Fraction of chunks that match query words.
        2. Answer Faithful score (0-100%): Measures if answer has hallucinated facts.
        3. Answer Relevance score (0-100%): Checks if answer answers the query.
    """
    # 1. Basic Semantic Match in Chunks
    query_words = set(re.findall(r'\w+', query.lower()))
    relevant_chunks_count = 0
    
    for doc in retrieved_docs:
        doc_words = set(re.findall(r'\w+', doc.page_content.lower()))
        overlap = query_words.intersection(doc_words)
        # If chunk contains at least some overlap, count it
        if len(overlap) > 0:
            relevant_chunks_count += 1
            
    retretval_precision = (
        (relevant_chunks_count / len(retrieved_docs) * 100)
        if retrieved_docs else 0.0
    )

    # 2. LLM-as-a-judge Evaluation (Faithfulness & Hallucination Check)
    chunks_list = []
    for i, doc in enumerate(retrieved_docs):
        chunks_list.append(f"--- Chunk {i+1} ---\n{doc.page_content}")
    context_str = "\n\n".join(chunks_list)

    eval_prompt_faithfulness = f"""
    You are an AI Quality Auditor. Evaluate if the generated answer is strictly supported by the retrieved context. 
    Look for any facts, numbers, or claims in the answer that are NOT in the context (hallucinations).
    
    Context:
    {context_str}
    
    Generated Answer:
    {answer}
    
    Output ONLY a single JSON block structured exactly as follows. Do not include markdown headers or extra words:
    {{
      "faithfulness_score": 85,
      "reasoning": "Brief explanation of claims supported or unsupported"
    }}
    """
    
    faithfulness_score = 100.0
    faithfulness_reason = "No hallucinations detected."
    
    try:
        response = llm.invoke(eval_prompt_faithfulness)
        raw_content = response.content.strip()
        # Clean JSON markdown blocks if present
        clean_json_str = re.sub(r'^```json\s*|```$', '', raw_content, flags=re.MULTILINE).strip()
        eval_data = json.loads(clean_json_str)
        faithfulness_score = float(eval_data.get("faithfulness_score", 100.0))
        faithfulness_reason = eval_data.get("reasoning", "Evaluated successfully.")
    except Exception as e:
        faithfulness_reason = f"Auditor evaluation error: {str(e)}"

    # 3. LLM-as-a-judge Evaluation (Answer Relevancy)
    eval_prompt_relevancy = f"""
    You are an AI Quality Auditor. Evaluate if the generated answer directly addresses the user query and is helpful.
    
    User Query:
    {query}
    
    Generated Answer:
    {answer}
    
    Output ONLY a single JSON block structured exactly as follows. Do not include markdown headers or extra words:
    {{
      "relevancy_score": 90,
      "reasoning": "Explanation of whether the query was fully answered or if important details were missed"
    }}
    """
    
    relevancy_score = 100.0
    relevancy_reason = "Answer is highly relevant."
    
    try:
        response = llm.invoke(eval_prompt_relevancy)
        raw_content = response.content.strip()
        clean_json_str = re.sub(r'^```json\s*|```$', '', raw_content, flags=re.MULTILINE).strip()
        eval_data = json.loads(clean_json_str)
        relevancy_score = float(eval_data.get("relevancy_score", 100.0))
        relevancy_reason = eval_data.get("reasoning", "Evaluated successfully.")
    except Exception as e:
        relevancy_reason = f"Auditor evaluation error: {str(e)}"

    return {
        "retrieval_precision": round(retretval_precision, 1),
        "faithfulness": {
            "score": faithfulness_score,
            "reason": faithfulness_reason
        },
        "relevancy": {
            "score": relevancy_score,
            "reason": relevancy_reason
        },
        "score_average": round((retretval_precision + faithfulness_score + relevancy_score) / 3.0, 1)
    }
