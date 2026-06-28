# SmartHire: Advanced Hybrid RAG Candidate Screening Platform

SmartHire is a production-grade Intelligent Hiring Assistant that bridges **deterministic mathematical scoring** with **Semantic Retrieval-Augmented Generation (RAG)** to screen, index, match, and audit candidate resume databases.

---

## 🎥 Video Demonstration

Click the link below to watch a 3-minute walkthrough of the SmartHire platform in action, demonstrating document ingestion, the hybrid match engine, interactive candidate chat, and the real-time system auditor:

👉 **[Watch the SmartHire Demo Video on YouTube](https://youtu.be/ECIMmK0tzRU?si=ZCDECWqSol8AdwPp)**

---

Unlike typical wrapper projects that blindly feed candidate resumes to LLMs—resulting in hallucinations, math errors, and high operational costs—SmartHire implements a **dual-engine scoring strategy** alongside a real-time **LLM-as-a-Judge audit loop** to ensure compliance, consistency, and absolute factual accuracy.

---

## 🛠️ Key Architectural Innovations

### 1. Hybrid Evaluation Pipeline
The matching engine decouples quantitative evaluation (which computers do best) from qualitative review (which language models do best):
* **Deterministic Engine**: Runs programmatic checks for skill overlaps (fuzzy string set matching), experience criteria (numerical gap analysis), and education alignment (discrete rank-comparison scale).
* **Semantic RAG Engine**: Indexes parsed text chunks into a local vector store and uses dense retrieval to extract concrete evidence backing candidate claims.

### 2. Guardrailed LLM-as-a-Judge (System Audit)
Every screening report and chat interaction is checked by a real-time audit layer using Llama 3.1. It validates output text against raw resume chunks to score:
* **Faithfulness (Hallucination Guard)**: Ensures the summary contains zero fabricated claims.
* **Answer Relevancy**: Verifies the AI focused strictly on the user query.

### 3. Persistent Memory Sync
Maintains multi-turn context for conversational chat queries, saving conversation transcripts and contextual logs dynamically to MongoDB.

---

## 📐 System Architecture

### Document Ingestion & Vector Indexing Pipeline
```mermaid
flowchart TD
    A[Raw Resume File: PDF/DOCX/TXT] --> B{File Type Dispatcher}
    B -->|.txt| C[UTF-8 Text Reader]
    B -->|.pdf| D[PyPDF Document Extractor]
    B -->|.docx| E[Docx2Txt Parser]
    
    C & D & E --> F[Regex Section Boundary Splitter]
    F --> G[Known Skill Keyword Set Analysis]
    F --> H[Academic Date Block Filter]
    
    G --> I[Structured Candidate Model]
    H --> J[Recursive Character Text Splitter]
    
    J --> K[SentenceTransformer Embeddings]
    K --> L[(Chroma Vector DB Store)]
```

### Screening & Auditing Loop
```mermaid
flowchart LR
    Job[Job Description JSON] & Cand[Parsed Candidate Data] --> Match[Deterministic Matcher]
    Match -->|Quant Scores| Output[Screening Dashboard]
    
    Job & Cand --> RAG[Chroma Vector Search]
    RAG -->|Relevant Context Chunks| LLM[Llama 3.1 LLM]
    LLM -->|Qualitative Review| Output
    
    Output --> Judge[LLM-as-a-Judge Audit]
    Judge -->|Faithfulness & Relevancy Checks| Audit[Audit Dashboard]
```

---

## 📦 Technical Stack
* **UI Interface**: Streamlit (Zinc Minimalist Design Theme)
* **API Engine**: Flask Restful API
* **Database & Vector Store**: MongoDB (Chat & System logs), Chroma DB (Semantic document embeddings)
* **Embedding Model**: `sentence-transformers/all-MiniLM-L6-v2`
* **LLM Engine**: Llama 3.1 via Groq API (High-performance inference)
* **File Parsers**: PyPDF, Docx2txt

---

## 📂 Code Directory Structure

```text
├── hiring_assistant/
│   ├── core/
│   │   ├── parser.py          # Native text extractor & regex structured parser
│   │   ├── matcher.py         # Deterministic matching & strategy algorithms
│   │   ├── models.py          # Data validation schemas & Dataclasses
│   │   └── ai_prompts.py      # System prompts & LLM instruction templates
│   ├── utils/
│   │   ├── rag_utils.py       # Chroma database indexing, loading & retrieval
│   │   ├── mongo_utils.py     # MongoDB connection & chat memory persistence
│   │   ├── exporter.py        # Automated report export engine (HTML/TXT/JSON)
│   │   └── job_generator.py   # Job description generator script
│   ├── data/
│   │   ├── resumes/           # Sourced resumes library (.pdf, .docx, .txt)
│   │   ├── jobs/              # Preloaded library of 110+ job profiles (.json)
│   │   └── outputs/           # Exported HTML/JSON candidate reviews
│   ├── streamlit_app.py       # Main Streamlit web application
│   ├── app.py                 # REST API Server
│   └── main.py                # Command-Line Interface (CLI)
├── requirements.txt           # Unified project dependency specs
└── README.md                  # System documentation
```

---

## 🚀 Getting Started

### 1. Prerequisites
Ensure you have Python 3.10+ installed.

### 2. Installation
Clone the repository and install the unified dependencies:
```bash
pip install -r requirements.txt
```

### 3. Setup Environment Variables
Create a `.env` file in the root directory:
```env
GROQ_API_KEY=your_groq_api_key_here
MONGO_URI=mongodb://localhost:27017/hiring_assistant
```

### 4. Running the Applications

#### Option A: Streamlit Dashboard (Web Interface)
Launch the primary GUI dashboard:
```bash
python -m streamlit run hiring_assistant/streamlit_app.py
```

#### Option B: Flask API Server (REST Endpoints)
Start the backend server for integration testing:
```bash
python hiring_assistant/app.py
```

#### Option C: Main Command-Line Interface (CLI)
Verify scores and configurations directly from your terminal:
```bash
# View available commands
python hiring_assistant/main.py --help

# Run match analysis between a candidate and job description
python hiring_assistant/main.py match Resume.. (4).pdf junior_full_stack_developer.json
```

---

## 🛡️ Rigorous Testing Suite
The platform includes an automated testing suite covering regex tokenizers, parser boundary conditions, scoring strategies, and vector index configurations:

```bash
python -m unittest discover -s hiring_assistant/tests -p "test_*.py"
```

---

## 📈 Key Portfolio Highlights for Interviewers
* **Strategy Design Pattern**: Implemented interchangeability for matching algorithms (`BasicScoring` vs `WeightedScoring`) to support side-by-side A/B evaluation.
* **Complex Data Extraction**: Wrote a custom parser incorporating fuzzy string distance matching (Levensthein) for skill verification and date section parsing.
* **Production Observability**: Configured continuous quality auditing (Retrieval Precision, Faithfulness, Relevancy) to measure and record system stability.
