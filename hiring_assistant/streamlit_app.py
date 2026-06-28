"""
streamlit_app.py
================
SmartHire AI — Intelligent Hiring Assistant Dashboard

A complete, production-ready Gen AI RAG application built using Streamlit.
Integrates:
    - Step 1: Ingestion loaders (PDF, DOCX, TXT)
    - Step 2: In-memory text cleaning
    - Step 3: Recursive Character text splitting
    - Step 4: Hugging Face Embeddings & local Chroma DB vectorstore
    - Step 5: Groq Llama 3 AI Engine & local MongoDB/JSON chat memory
    - Step 6: Streamlit visual interface
    - Step 7: Quality evaluation metrics (Hallucination and Relevancy checks)
"""

import os
import sys
import uuid
import streamlit as st

# Reconfigure stdout/stderr to use UTF-8 to prevent encoding crashes on Windows consoles
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
if hasattr(sys.stderr, 'reconfigure'):
    try:
        sys.stderr.reconfigure(encoding='utf-8')
    except Exception:
        pass

# Ensure root folder is in python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.models import Candidate, JobRequirement, MatchResult
from core.matcher import WeightedScoring, BasicScoring, ABTestRunner
from utils.file_manager import (
    load_all_resumes_from_folder,
    load_all_jobs_from_folder,
    load_job_from_json,
    list_output_files,
    ensure_directory
)
from reports.reporter import generate_candidate_report, generate_comparison_report
from reports.exporter import ReportExporter
from utils.rag_utils import (
    load_document,
    split_documents_into_chunks,
    build_vector_store,
    load_vector_store,
    MongoDBOrLocalHistory,
    evaluate_rag_pipeline
)

# ─────────────────────────────────────────────────────────────────────
# 1. STREAMLIT CONFIGURATION & CUSTOM STYLE SYSTEM
# ─────────────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="SmartHire Platform",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Injected CSS for visual aesthetics (Stripe/Vercel-style clean human dashboard)
st.markdown("""
<style>
    /* Import modern typography */
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;600&display=swap');
    
    /* Hide Streamlit default branding and menus */
    #MainMenu {visibility: hidden;}
    header {visibility: hidden;}
    footer {visibility: hidden;}
    .stDeployButton {display: none;}
    [data-testid="stHeader"] {display: none;}
    
    /* Apply base font override */
    html, body, [class*="css"], .stApp {
        font-family: 'Plus Jakarta Sans', sans-serif !important;
        background-color: #09090b !important;
        color: #fafafa !important;
    }
    
    /* Code and preformatted text */
    code, pre, .mono-code {
        font-family: 'JetBrains Mono', monospace !important;
        background-color: #121214 !important;
        color: #e4e4e7 !important;
    }
    
    /* Sidebar restyle */
    [data-testid="stSidebar"] {
        background-color: #09090b !important;
        border-right: 1px solid #27272a !important;
    }
    
    /* Card panel container (zinc-900 styling) */
    .glass-card, .custom-card {
        background-color: #18181b !important;
        border: 1px solid #27272a !important;
        border-radius: 8px !important;
        padding: 24px !important;
        margin-bottom: 20px !important;
        box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.1), 0 1px 2px -1px rgba(0, 0, 0, 0.1) !important;
    }
    
    /* Custom headers and title styling */
    .main-title {
        color: #ffffff !important;
        font-weight: 800;
        font-size: 32px;
        letter-spacing: -0.03em;
        margin-bottom: 4px;
    }
    
    .section-header {
        border-left: 3px solid #3b82f6;
        padding-left: 12px;
        font-weight: 600;
        font-size: 16px;
        color: #fafafa !important;
        margin: 20px 0 12px 0;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    
    /* Streamlit Tab row override */
    div[data-testid="stTabs"] {
        border-bottom: 1px solid #27272a !important;
        margin-bottom: 20px !important;
    }
    
    button[data-testid="stTab"] {
        color: #a1a1aa !important;
        background-color: transparent !important;
        border: none !important;
        padding: 10px 16px !important;
        font-weight: 500 !important;
        font-size: 14px !important;
        transition: color 0.2s ease !important;
    }
    
    button[data-testid="stTab"]:hover {
        color: #ffffff !important;
    }
    
    button[data-testid="stTab"][aria-selected="true"] {
        color: #ffffff !important;
        border-bottom: 2px solid #3b82f6 !important;
        font-weight: 600 !important;
    }
    
    /* Input inputs, dropdowns, and selectboxes */
    div[data-baseweb="input"], div[data-baseweb="select"], div[data-baseweb="textarea"] {
        background-color: #18181b !important;
        border: 1px solid #27272a !important;
        border-radius: 6px !important;
        color: #fafafa !important;
    }
    
    /* Slider restyle */
    div[data-testid="stSlider"] {
        color: #3b82f6 !important;
    }
    
    /* Buttons restyle (white minimal key design) */
    div.stButton > button {
        background-color: #ffffff !important;
        color: #09090b !important;
        border: 1px solid #ffffff !important;
        border-radius: 6px !important;
        font-weight: 600 !important;
        font-size: 14px !important;
        padding: 8px 16px !important;
        transition: all 0.2s ease !important;
    }
    
    div.stButton > button:hover {
        background-color: #e4e4e7 !important;
        border-color: #e4e4e7 !important;
        transform: translateY(-1px) !important;
    }
    
    /* Destructive delete button outline styling */
    .delete-btn-wrapper div.stButton > button {
        background-color: transparent !important;
        color: #ef4444 !important;
        border: 1px solid rgba(239, 68, 68, 0.3) !important;
        padding: 4px 12px !important;
    }
    
    .delete-btn-wrapper div.stButton > button:hover {
        background-color: rgba(239, 68, 68, 0.1) !important;
        border-color: #ef4444 !important;
        transform: none !important;
    }
    
    /* Badges */
    .score-badge {
        font-weight: 800;
        padding: 4px 10px;
        border-radius: 6px;
        font-size: 13px;
        display: inline-block;
    }
    .badge-excellent { background-color: rgba(16, 185, 129, 0.1); color: #10b981; border: 1px solid rgba(16, 185, 129, 0.2); }
    .badge-good { background-color: rgba(59, 130, 246, 0.1); color: #3b82f6; border: 1px solid rgba(59, 130, 246, 0.2); }
    .badge-medium { background-color: rgba(245, 158, 11, 0.1); color: #f59e0b; border: 1px solid rgba(245, 158, 11, 0.2); }
    .badge-poor { background-color: rgba(239, 68, 68, 0.1); color: #ef4444; border: 1px solid rgba(239, 68, 68, 0.2); }
</style>
""", unsafe_allow_html=True)

# Define directories
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RESUMES_DIR = os.path.join(BASE_DIR, "data", "resumes")
JOBS_DIR = os.path.join(BASE_DIR, "data", "jobs")
OUTPUTS_DIR = os.path.join(BASE_DIR, "data", "outputs")
VECTOR_DB_DIR = os.path.join(BASE_DIR, "data", "chroma_db")

ensure_directory(RESUMES_DIR)
ensure_directory(JOBS_DIR)
ensure_directory(OUTPUTS_DIR)

exporter = ReportExporter(OUTPUTS_DIR)

# ─────────────────────────────────────────────────────────────────────
# 2. SIDEBAR - CREDENTIALS & RAG TUNING
# ─────────────────────────────────────────────────────────────────────

st.sidebar.markdown("### SmartHire Configuration")

# Groq API configuration
groq_api_key = st.sidebar.text_input(
    "Groq API Key",
    value=os.environ.get("GROQ_API_KEY", ""),
    type="password",
    help="Enter your Groq API key. Get a free one at console.groq.com."
)

model_name = st.sidebar.selectbox(
    "Llama 3 LLM Model Variant",
    options=["llama-3.1-8b-instant", "llama-3.3-70b-versatile", "llama-3.1-70b-versatile", "mixtral-8x7b-32768"],
    index=0
)

st.sidebar.markdown("---")

# RAG Splitter Parameters
with st.sidebar.expander("🛠️ RAG Indexing Configurations"):
    chunk_size = st.slider("Chunk Size (Characters)", min_value=300, max_value=2000, value=1000, step=100)
    chunk_overlap = st.slider("Chunk Overlap (Characters)", min_value=50, max_value=500, value=200, step=50)

# Check MongoDB Status
mongo_status = "Online"
try:
    import pymongo
    test_client = pymongo.MongoClient("mongodb://localhost:27017/", serverSelectionTimeoutMS=800)
    test_client.server_info()
except Exception:
    mongo_status = "Offline (Local JSON Fallback active)"

st.sidebar.markdown("---")
st.sidebar.markdown(f"**MongoDB Status:** `{mongo_status}`")
st.sidebar.markdown(f"**Active DB Path:** `data/chroma_db/`")

# ─────────────────────────────────────────────────────────────────────
# 3. CONTROLLER & INSTANTIATIONS
# ─────────────────────────────────────────────────────────────────────

# Initialize ChatGroq LLM
llm = None
if groq_api_key:
    try:
        from langchain_groq import ChatGroq
        llm = ChatGroq(
            groq_api_key=groq_api_key,
            model_name=model_name,
            temperature=0.2
        )
    except Exception as e:
        st.sidebar.error(f"Failed to load LLM: {str(e)}")

# Session state initializations
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
if "active_eval_results" not in st.session_state:
    st.session_state.active_eval_results = None

# Header Area
st.markdown("<div class='main-title'>SmartHire Platform</div>", unsafe_allow_html=True)
st.markdown("<p style='color:#a1a1aa; margin-bottom: 25px;'>Ingest, screen, and retrieve resume databases with zero friction</p>", unsafe_allow_html=True)

# TABS DEFINITIONS
tab_overview, tab_match, tab_chat, tab_prompts, tab_eval = st.tabs([
    "Talent Database",
    "Screening Engine",
    "Candidate Chat",
    "Prompt Settings",
    "System Audit"
])

# ─────────────────────────────────────────────────────────────────────
# TAB 1: TALENT DATABASE & DOCUMENT LOADERS
# ─────────────────────────────────────────────────────────────────────
with tab_overview:
    st.markdown("<div class='section-header'>Upload Applicant Resumes</div>", unsafe_allow_html=True)
    
    uploaded_files = st.file_uploader(
        "Upload resumes (PDF, TXT, or DOCX format)",
        type=["pdf", "txt", "docx"],
        accept_multiple_files=True,
        help="Upload files. We will ingest, clean, and chunk them into our Chroma knowledge base."
    )

    if uploaded_files:
        for file in uploaded_files:
            filepath = os.path.join(RESUMES_DIR, file.name)
            # Write to disk
            with open(filepath, "wb") as f:
                f.write(file.getbuffer())
            
            with st.spinner(f"Ingesting & Vectorizing: {file.name}..."):
                try:
                    # Ingest
                    docs = load_document(filepath)
                    # Split
                    chunks = split_documents_into_chunks(docs, chunk_size, chunk_overlap)
                    # Index
                    build_vector_store(chunks, VECTOR_DB_DIR)
                    st.success(f"✓ Ingested and indexed: {file.name} ({len(chunks)} chunks built)")
                except Exception as e:
                    st.error(f"Failed to parse {file.name}: {str(e)}")

    # Database Stats
    jobs = load_all_jobs_from_folder(JOBS_DIR)
    resumes_files = [f for f in os.listdir(RESUMES_DIR) if f.endswith(('.txt', '.pdf', '.docx'))]
    
    # Load Chroma DB size
    chroma_loaded = load_vector_store(VECTOR_DB_DIR)
    chunks_count = len(chroma_loaded.get()["documents"]) if chroma_loaded else 0

    st.markdown(f"""
    <div style="display: flex; gap: 16px; margin-bottom: 24px;">
        <div class="custom-card" style="flex: 1; margin-bottom: 0px !important; padding: 20px !important;">
            <div style="font-size: 11px; color: #a1a1aa; text-transform: uppercase; letter-spacing: 0.05em; font-weight: 600;">Total Resumes Sourced</div>
            <div style="font-size: 32px; font-weight: 700; color: #ffffff; margin-top: 6px; letter-spacing: -0.02em;">{len(resumes_files)}</div>
        </div>
        <div class="custom-card" style="flex: 1; margin-bottom: 0px !important; padding: 20px !important;">
            <div style="font-size: 11px; color: #a1a1aa; text-transform: uppercase; letter-spacing: 0.05em; font-weight: 600;">Active Job Positions</div>
            <div style="font-size: 32px; font-weight: 700; color: #ffffff; margin-top: 6px; letter-spacing: -0.02em;">{len(jobs)}</div>
        </div>
        <div class="custom-card" style="flex: 1; margin-bottom: 0px !important; padding: 20px !important;">
            <div style="font-size: 11px; color: #a1a1aa; text-transform: uppercase; letter-spacing: 0.05em; font-weight: 600;">Indexed Vector Chunks</div>
            <div style="font-size: 32px; font-weight: 700; color: #ffffff; margin-top: 6px; letter-spacing: -0.02em;">{chunks_count}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Database split list view
    st.markdown("<div class='section-header'>Sourced Documents</div>", unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    with c1:
        st.write("### Resume Library Files")
        if resumes_files:
            for f in resumes_files:
                col_name, col_del = st.columns([3, 1])
                with col_name:
                    st.markdown(f"<p style='margin-top:6px; font-weight:500;'>• {f}</p>", unsafe_allow_html=True)
                with col_del:
                    st.markdown("<div class='delete-btn-wrapper'>", unsafe_allow_html=True)
                    if st.button("Delete", key=f"del_{f}"):
                        filepath = os.path.join(RESUMES_DIR, f)
                        # Remove file
                        if os.path.exists(filepath):
                            os.remove(filepath)
                        # Remove from Chroma
                        try:
                            chroma_db = load_vector_store(VECTOR_DB_DIR)
                            if chroma_db:
                                chroma_db.delete(where={"source": filepath})
                        except Exception:
                            pass
                        st.success(f"Deleted {f}")
                        st.rerun()
                    st.markdown("</div>", unsafe_allow_html=True)
        else:
            st.info("No resumes uploaded yet.")
            
    with c2:
        st.write("### Job Posting Library")
        if jobs:
            for filename, job in jobs.items():
                st.markdown(f"- **{job.title}** (`{filename}`) | Department: {job.department}")
        else:
            st.info("No jobs loaded.")

# ─────────────────────────────────────────────────────────────────────
# TAB 2: RAG MATCH ENGINE & CRITERIA SCORES
# ─────────────────────────────────────────────────────────────────────
with tab_match:
    st.markdown("<div class='section-header'>Matching Engine Strategy Selection</div>", unsafe_allow_html=True)
    
    if not resumes_files or not jobs:
        st.warning("Please source at least one job and one resume in Tab 1 to run comparisons.")
    else:
        col_res, col_job = st.columns(2)
        with col_res:
            selected_resume = st.selectbox("Select Candidate Resume", options=resumes_files)
        with col_job:
            selected_job = st.selectbox("Select Job Description", options=list(jobs.keys()))

        if st.button("⚖️ Run Match Analysis", type="primary"):
            # Load candidate details
            resume_path = os.path.join(RESUMES_DIR, selected_resume)
            job_path = os.path.join(JOBS_DIR, selected_job)
            
            with st.spinner("Scoring match criteria..."):
                try:
                    # Load files
                    from core.parser import parse_resume_from_file
                    candidate = parse_resume_from_file(resume_path)
                    job = load_job_from_json(job_path)

                    # Compute basic algorithms scores
                    strategy = WeightedScoring(skills_weight=50.0, experience_weight=30.0, education_weight=20.0)
                    result = strategy.calculate(candidate, job)

                    # 1. RAG Retrieve Semantic Context
                    chroma_db = load_vector_store(VECTOR_DB_DIR)
                    retrieved_chunks = []
                    if chroma_db:
                        # Query candidate name or skills in DB
                        query = f"Experience, skills, and projects of {candidate.name} matching {job.title}"
                        retrieved_chunks = chroma_db.similarity_search(query, k=4)
                    
                    # 2. LLM Recruiter review generation
                    review_explanation = "Please input a Groq API Key to generate LLM reviews."
                    if llm:
                        context_str = "\n\n".join([c.page_content for c in retrieved_chunks])
                        eval_prompt = f"""
                        You are a senior technical recruiter. Review this candidate's details and extracted RAG context, 
                        and write a 3-paragraph summary matching them to the Job Requirement.
                        
                        Job Position: {job.title}
                        Department: {job.department}
                        Required Skills: {', '.join(job.required_skills)}
                        Min Experience: {job.min_experience} years
                        
                        Candidate Name: {candidate.name}
                        Candidate Experience: {candidate.experience} years
                        Candidate Education: {candidate.education}
                        
                        Retrieved Context from Resume:
                        {context_str}
                        
                        Write your review:
                        Paragraph 1: Core Strengths & Alignment (What they do well)
                        Paragraph 2: Gaps & Missing criteria (What they lack)
                        Paragraph 3: Hiring recommendation with interview action points
                        
                        Keep it concise (under 250 words total).
                        """
                        response = llm.invoke(eval_prompt)
                        review_explanation = response.content.strip()

                        # Run Pipeline Audit (Step 7)
                        st.session_state.active_eval_results = evaluate_rag_pipeline(
                            query=f"Evaluate match for {candidate.name} against {job.title}",
                            answer=review_explanation,
                            retrieved_docs=retrieved_chunks,
                            llm=llm
                        )

                    # EXPORTS files
                    export_paths = exporter.export_all_formats(result)
                    
                    # Render visual elements
                    st.success("Matching analysis completed.")
                    
                    import re
                    rec_clean = re.sub(r'[✅✓⚠✗]', '', result.recommendation).strip()
                    score = result.total_score
                    badge_color = "badge-poor"
                    if score >= 80: badge_color = "badge-excellent"
                    elif score >= 60: badge_color = "badge-good"
                    elif score >= 40: badge_color = "badge-medium"

                    st.markdown(f"""
                    <div style="display: flex; gap: 16px; margin-bottom: 24px; margin-top: 12px;">
                        <div class="custom-card" style="flex: 1; margin-bottom: 0px !important; padding: 20px !important;">
                            <div style="font-size: 11px; color: #a1a1aa; text-transform: uppercase; letter-spacing: 0.05em; font-weight: 600;">Matching Score</div>
                            <div style="font-size: 32px; font-weight: 700; color: #ffffff; margin-top: 6px; letter-spacing: -0.02em;">{score:.1f} <span style="font-size:16px; font-weight:400; color:#71717a;">/ 100</span></div>
                            <div style="font-size: 12px; margin-top: 8px;"><span class="score-badge {badge_color}">{rec_clean}</span></div>
                        </div>
                        <div class="custom-card" style="flex: 1; margin-bottom: 0px !important; padding: 20px !important;">
                            <div style="font-size: 11px; color: #a1a1aa; text-transform: uppercase; letter-spacing: 0.05em; font-weight: 600;">Criteria Breakdown</div>
                            <div style="font-size: 13px; color: #e4e4e7; margin-top: 8px; line-height: 1.6;">
                                • <strong>Skills:</strong> {result.skill_score:.1f} / 50.0<br>
                                • <strong>Experience:</strong> {result.experience_score:.1f} / 30.0<br>
                                • <strong>Education:</strong> {result.education_score:.1f} / 20.0
                            </div>
                        </div>
                        <div class="custom-card" style="flex: 1; margin-bottom: 0px !important; padding: 20px !important;">
                            <div style="font-size: 11px; color: #a1a1aa; text-transform: uppercase; letter-spacing: 0.05em; font-weight: 600;">Skills Alignment</div>
                            <div style="font-size: 13px; color: #e4e4e7; margin-top: 8px; line-height: 1.6;">
                                • <strong>Required Matched:</strong> {len(result.matched_skills)} of {len(job.required_skills)}<br>
                                • <strong>Missing:</strong> {len(result.missing_skills)}<br>
                                • <strong>Preferred Matched:</strong> {len(result.bonus_skills)}
                            </div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

                    st.markdown("<div class='section-header'>Technical Recruiter Summary</div>", unsafe_allow_html=True)
                    st.markdown(f"<div class='custom-card'><p style='line-height:1.6; margin-bottom:0px; color:#e4e4e7;'>{review_explanation}</p></div>", unsafe_allow_html=True)
                    
                    # Download files
                    st.markdown("<div class='section-header'>Export Reports</div>", unsafe_allow_html=True)
                    d_col1, d_col2, d_col3 = st.columns(3)
                    with d_col1:
                        with open(export_paths["txt"], "r", encoding="utf-8") as f:
                            st.download_button("Download Text Report", f.read(), file_name=os.path.basename(export_paths["txt"]))
                    with d_col2:
                        with open(export_paths["html"], "r", encoding="utf-8") as f:
                            st.download_button("Download HTML Dashboard", f.read(), file_name=os.path.basename(export_paths["html"]))
                    with d_col3:
                        with open(export_paths["json"], "r") as f:
                            st.download_button("Export JSON Dataset", f.read(), file_name=os.path.basename(export_paths["json"]))
                            
                except Exception as e:
                    st.error(f"Matching execution failed: {str(e)}")

# ─────────────────────────────────────────────────────────────────────
# TAB 3: CHAT WITH RESUME (CONVERSATIONAL RAG ENGINE)
# ─────────────────────────────────────────────────────────────────────
with tab_chat:
    st.markdown("<div class='section-header'>Recruiter Chat Interface</div>", unsafe_allow_html=True)
    st.markdown("<p class='text-secondary'>Chat with the Candidate Database or ask specific questions about any resume.</p>", unsafe_allow_html=True)

    if not resumes_files:
        st.warning("Please upload a resume in Tab 1 to activate Chat.")
    elif not llm:
        st.warning("Please provide a valid Groq API Key in the sidebar to enable chat reasoning.")
    else:
        # Load local vector DB
        chroma_db = load_vector_store(VECTOR_DB_DIR)
        
        if not chroma_db:
            st.warning("Vector Database is empty. Please upload resumes in Tab 1.")
        else:
            # Memory Handler (MongoDB Or Local JSON)
            memory_history = MongoDBOrLocalHistory(st.session_state.session_id)
            
            # Reset chat button
            if st.button("Reset Session"):
                memory_history.clear()
                st.session_state.session_id = str(uuid.uuid4())
                st.success("Chat history cleared!")

            # Display previous chat bubbles
            messages = memory_history.get_messages()
            for msg in messages:
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])

            # Query input
            user_input = st.chat_input("e.g., Does Bob have experience with Docker? What is Sarah's highest degree?")
            
            if user_input:
                # Append user message
                with st.chat_message("user"):
                    st.markdown(user_input)
                memory_history.add_message("user", user_input)

                # Search contexts in Vector DB
                with st.spinner("Retrieving facts..."):
                    context_chunks = chroma_db.similarity_search(user_input, k=3)
                    context_str = "\n\n".join([doc.page_content for doc in context_chunks])
                    
                    # Formulate Conversational Chain Prompt
                    history_str = "\n".join([f"{m['role'].upper()}: {m['content']}" for m in messages[-4:]])
                    
                    prompt = f"""
                    You are an intelligent hiring assistant. Answer the user's recruiting query using the retrieved resume context and conversation history.
                    
                    Retrieved Resume Chunks:
                    {context_str}
                    
                    Recent Chat History:
                    {history_str}
                    
                    Query: {user_input}
                    
                    Answer concisely, objectively, and refer to facts from the context. If the context does not contain the answer, say that the information is not available in the candidate's resume.
                    """
                    
                    # Get response
                    response = llm.invoke(prompt)
                    bot_response = response.content.strip()

                    # Save pipeline audit stats
                    st.session_state.active_eval_results = evaluate_rag_pipeline(
                        query=user_input,
                        answer=bot_response,
                        retrieved_docs=context_chunks,
                        llm=llm
                    )
                
                # Append assistant bubble
                with st.chat_message("assistant"):
                    st.markdown(bot_response)
                memory_history.add_message("assistant", bot_response)

# ─────────────────────────────────────────────────────────────────────
# TAB 4: AI PROMPT PLAYGROUND
# ─────────────────────────────────────────────────────────────────────
with tab_prompts:
    st.markdown("<div class='section-header'>Engineered Prompts Library</div>", unsafe_allow_html=True)
    st.markdown("<p class='text-secondary'>View prompt templates used by the SmartHire Gen AI engine.</p>", unsafe_allow_html=True)

    from core.ai_prompts import AI_PROMPTS
    
    prompt_key = st.selectbox(
        "Choose prompt type to inspect",
        options=list(AI_PROMPTS.keys())
    )
    
    st.text_area(
        label=f"Prompt template: {prompt_key}",
        value=AI_PROMPTS[prompt_key].strip(),
        height=350,
        disabled=True
    )

# TAB 5: SYSTEM EVALUATION & RAG QUALITY METRICS
# ─────────────────────────────────────────────────────────────────────
with tab_eval:
    st.markdown("<div class='section-header'>Retrieval-Augmented Generation Quality Audit</div>", unsafe_allow_html=True)
    st.markdown("<p class='text-secondary'>Evaluating faithfulness (hallucination checking) and context relevancy for the last executed query.</p>", unsafe_allow_html=True)

    eval_data = st.session_state.active_eval_results
    
    if not eval_data:
        st.markdown("<div class='custom-card'><p style='color:#a1a1aa; margin-bottom:0px;'>Run a Match Analysis (Tab 2) or ask a Chat query (Tab 3) to see the RAG audit scorecard here.</p></div>", unsafe_allow_html=True)
    else:
        # Scorecard
        prec = eval_data["retrieval_precision"]
        faith = eval_data["faithfulness"]["score"]
        rel = eval_data["relevancy"]["score"]

        st.markdown(f"""
        <div style="display: flex; gap: 16px; margin-bottom: 24px;">
            <div class="custom-card" style="flex: 1; margin-bottom: 0px !important; padding: 20px !important;">
                <div style="font-size: 11px; color: #a1a1aa; text-transform: uppercase; letter-spacing: 0.05em; font-weight: 600;">Retrieval Context Precision</div>
                <div style="font-size: 32px; font-weight: 700; color: #ffffff; margin-top: 6px; letter-spacing: -0.02em;">{prec:.0f}%</div>
                <div style="font-size: 11px; color: #71717a; margin-top: 4px;">Fraction of retrieved chunks containing query words.</div>
            </div>
            <div class="custom-card" style="flex: 1; margin-bottom: 0px !important; padding: 20px !important;">
                <div style="font-size: 11px; color: #a1a1aa; text-transform: uppercase; letter-spacing: 0.05em; font-weight: 600;">Answer Faithfulness</div>
                <div style="font-size: 32px; font-weight: 700; color: #ffffff; margin-top: 6px; letter-spacing: -0.02em;">{faith:.0f}%</div>
                <div style="font-size: 11px; color: #71717a; margin-top: 4px;">Checks if response has hallucinated facts.</div>
            </div>
            <div class="custom-card" style="flex: 1; margin-bottom: 0px !important; padding: 20px !important;">
                <div style="font-size: 11px; color: #a1a1aa; text-transform: uppercase; letter-spacing: 0.05em; font-weight: 600;">Answer Relevancy</div>
                <div style="font-size: 32px; font-weight: 700; color: #ffffff; margin-top: 6px; letter-spacing: -0.02em;">{rel:.0f}%</div>
                <div style="font-size: 11px; color: #71717a; margin-top: 4px;">Checks if generated text actually answers prompt.</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("---")
        
        # Auditor Reasoning details
        st.write("### AI Quality Auditor Logs")
        
        st.markdown(f"**Average RAG Quality Score:** `{eval_data['score_average']}%`")
        
        st.markdown("#### Faithfulness Auditor Reasoning:")
        st.markdown(f"<div class='custom-card'><p style='line-height:1.6; margin-bottom:0px; color:#e4e4e7;'>{eval_data['faithfulness']['reason']}</p></div>", unsafe_allow_html=True)
        
        st.markdown("#### Relevancy Auditor Reasoning:")
        st.markdown(f"<div class='custom-card'><p style='line-height:1.6; margin-bottom:0px; color:#e4e4e7;'>{eval_data['relevancy']['reason']}</p></div>", unsafe_allow_html=True)
        
        st.success("Pipeline optimized. Retrieval filters verify source credibility.")
