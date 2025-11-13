# advanced_chatbot.py
"""
Advanced chatbot engine with hybrid retrieval (semantic + keyword + Q&A matching).
Includes conversation history, context awareness, and intelligent response generation.
"""
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from sentence_transformers import SentenceTransformer
import pandas as pd
import faiss
import json
import numpy as np
import re
from datetime import datetime
import logging
from collections import defaultdict

app = Flask(__name__, static_folder=".", static_url_path="")
CORS(app)

# ========== CONFIGURATION ==========
FAISS_INDEX_PATH = "chunks_index.faiss"
META_PATH = "chunks_meta.json"
QA_DATASET_PATH = "qa_dataset.json"
EMBED_MODEL_NAME = "all-MiniLM-L6-v2"
TOP_K = 5
LOG_FILE = "chatbot_logs.json"

# ========== SETUP LOGGING ==========
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ========== LOAD RESOURCES ==========
logger.info("🔹 Loading chatbot resources...")

# Load FAISS index
try:
    index = faiss.read_index(FAISS_INDEX_PATH)
    with open(META_PATH, "r", encoding="utf-8") as f:
        meta = json.load(f)
    logger.info(f"✓ Loaded FAISS index with {len(meta)} entries")
except FileNotFoundError:
    logger.error(f"❌ {FAISS_INDEX_PATH} or {META_PATH} not found. Run create_index.py first.")
    index = None
    meta = []

# Load Q&A dataset
try:
    with open(QA_DATASET_PATH, "r", encoding="utf-8-sig") as f:
        qa_dataset = json.load(f)
    logger.info(f"✓ Loaded Q&A dataset with {len(qa_dataset)} pairs")
except FileNotFoundError:
    logger.warning(f"⚠️ {QA_DATASET_PATH} not found. Run qa_dataset_builder.py first.")
    qa_dataset = []

# Load embedding model
embed_model = SentenceTransformer(EMBED_MODEL_NAME)
logger.info(f"✓ Loaded embedding model: {EMBED_MODEL_NAME}")

# Pre-compute Q&A embeddings for fast matching
if qa_dataset:
    qa_questions = [qa["question"] for qa in qa_dataset]
    qa_embeddings = embed_model.encode(qa_questions, convert_to_numpy=True).astype("float32")
    logger.info(f"✓ Pre-computed embeddings for {len(qa_questions)} Q&A pairs")
else:
    qa_embeddings = None

# ========== QUERY LOGGING ==========
query_logs = []


# ========== INTENT DETECTION ==========
INTENT_PATTERNS = {
    "greeting": r"^(hi|hello|hey|good morning|good afternoon|good evening|greetings)",
    "thanks": r"(thank you|thanks|appreciate|grateful)",
    "help": r"(help|what can you do|how do you work|what are your capabilities)",
    "faculty": r"(faculty|professor|teacher|hod|head of department|staff)",
    "labs": r"(lab|laboratory|computer lab|equipment|facilities)",
    "placements": r"(placement|package|salary|recruit|job|company|career)",
    "achievements": r"(achievement|award|prize|won|success|accomplishment)",
    "events": r"(event|workshop|seminar|conference|program|activity)",
    "research": r"(research|publication|patent|paper|journal)",
    "academics": r"(subject|course|curriculum|syllabus|program|study|learn)",
    "admissions": r"(admission|intake|seat|eligibility|apply|join)",
    "contact": r"(contact|email|phone|address|location)",
}


def detect_intent(query):
    """Detect user intent from query."""
    query_lower = query.lower()
    detected_intents = []
    
    for intent, pattern in INTENT_PATTERNS.items():
        if re.search(pattern, query_lower, re.I):
            detected_intents.append(intent)
    
    return detected_intents if detected_intents else ["general"]


# ========== Q&A MATCHING ==========
def find_best_qa_match(query, threshold=0.7):
    """Find the best matching Q&A pair using keyword + semantic similarity."""
    if not qa_dataset or qa_embeddings is None:
        logger.warning(f"Q&A matching unavailable: dataset={bool(qa_dataset)}, embeddings={qa_embeddings is not None}")
        return None
    
    query_lower = query.lower().strip()
    
    # Step 1: Keyword-based exact/partial matching (highest priority)
    keyword_matches = []
    for idx, qa in enumerate(qa_dataset):
        question_lower = qa['question'].lower()
        # Check for keyword overlap
        query_words = set(query_lower.split())
        question_words = set(question_lower.split())
        common_words = query_words & question_words
        # Filter out common stop words
        stop_words = {'the', 'a', 'an', 'is', 'are', 'in', 'on', 'at', 'of', 'to', 'for', 'and', 'or'}
        meaningful_common = common_words - stop_words
        
        if len(meaningful_common) >= 2:  # At least 2 meaningful keywords match
            keyword_score = len(meaningful_common) / max(len(query_words - stop_words), 1)
            keyword_matches.append((idx, keyword_score))
    
    # If we have keyword matches, prefer the best one
    if keyword_matches:
        keyword_matches.sort(key=lambda x: x[1], reverse=True)
        best_keyword_idx, best_keyword_score = keyword_matches[0]
        if best_keyword_score > 0.4:  # At least 40% keyword overlap
            logger.info(f"Keyword match: score={best_keyword_score:.4f}, question='{qa_dataset[best_keyword_idx]['question']}'")
            return qa_dataset[best_keyword_idx], best_keyword_score
    
    # Step 2: Semantic similarity (fallback)
    query_emb = embed_model.encode([query], convert_to_numpy=True).astype("float32")
    
    # Compute cosine similarity
    similarities = np.dot(qa_embeddings, query_emb.T).flatten()
    norms_qa = np.linalg.norm(qa_embeddings, axis=1)
    norm_query = np.linalg.norm(query_emb)
    similarities = similarities / (norms_qa * norm_query + 1e-8)
    
    best_idx = np.argmax(similarities)
    best_score = similarities[best_idx]
    
    logger.info(f"Semantic match: best_score={best_score:.4f}, threshold={threshold}, question='{qa_dataset[best_idx]['question']}'")
    
    if best_score >= threshold:
        return qa_dataset[best_idx], best_score
    
    return None


# ========== RETRIEVAL ==========
def retrieve_topk(query, k=TOP_K):
    """Retrieve top-k relevant chunks from FAISS index."""
    if index is None or not meta:
        return []
    
    q_emb = embed_model.encode([query], convert_to_numpy=True).astype("float32")
    D, I = index.search(q_emb, k)
    
    results = []
    for idx, score in zip(I[0], D[0]):
        if 0 <= idx < len(meta):
            results.append({
                "url": meta[idx].get("url", ""),
                "chunk_id": meta[idx].get("chunk_id", ""),
                "text": meta[idx].get("text", ""),
                "score": float(score)
            })
    
    return results


# ========== ANSWER GENERATION ==========
def generate_answer(query, intents, qa_match, retrieved_chunks):
    """Generate an answer using hybrid approach."""
    
    # Handle greetings
    if "greeting" in intents:
        return {
            "answer": "Hello! I'm the CSE Department chatbot. I can answer questions about faculty, labs, placements, events, research, courses, and more. How can I help you today?",
            "sources": [],
            "confidence": 1.0,
            "method": "intent"
        }
    
    # Handle thanks
    if "thanks" in intents:
        return {
            "answer": "You're welcome! Feel free to ask if you have any more questions about the CSE department.",
            "sources": [],
            "confidence": 1.0,
            "method": "intent"
        }
    
    # Handle help
    if "help" in intents:
        return {
            "answer": "I can help you with:\n• Faculty information (HOD, professors, staff count)\n• Laboratory facilities and equipment\n• Placements and recruiters\n• Student achievements\n• Events and workshops\n• Research publications and patents\n• Course curriculum and subjects\n• Department vision and mission\n\nJust ask your question!",
            "sources": [],
            "confidence": 1.0,
            "method": "intent"
        }
    
    # Use Q&A match if available (high confidence)
    if qa_match:
        qa_pair, score = qa_match
        return {
            "answer": qa_pair["answer"],
            "sources": [qa_pair["source"]],
            "confidence": float(score),
            "method": "qa_match",
            "category": qa_pair.get("category", "general")
        }
    
    # Use retrieved chunks for answer
    if retrieved_chunks:
        # Combine text from top chunks
        combined_text = " ".join([chunk["text"] for chunk in retrieved_chunks[:3]])
        
        # Try to extract a concise answer for specific question types
        answer = extract_specific_answer(query, combined_text)
        
        if not answer:
            # Fallback: return the most relevant chunk
            answer = retrieved_chunks[0]["text"][:500]
            if len(retrieved_chunks[0]["text"]) > 500:
                answer += "..."
        
        sources = list(dict.fromkeys([chunk["url"] for chunk in retrieved_chunks if chunk["url"]]))[:3]
        avg_score = np.mean([chunk["score"] for chunk in retrieved_chunks[:3]])
        
        return {
            "answer": answer,
            "sources": sources,
            "confidence": max(0, 1 - avg_score / 10),  # Convert distance to confidence
            "method": "retrieval"
        }
    
    # No answer found
    return {
        "answer": "I couldn't find specific information about that in my knowledge base. Please try rephrasing your question or ask about faculty, labs, placements, events, research, or courses.",
        "sources": [],
        "confidence": 0.0,
        "method": "fallback"
    }


def extract_specific_answer(query, text):
    """Extract specific answer patterns from text."""
    query_lower = query.lower()
    
    # HOD question
    if "hod" in query_lower or "head of department" in query_lower:
        match = re.search(r"Head of (?:the )?Department[:\s-]*([A-Za-z.\s]{3,50})", text, re.I)
        if match:
            return match.group(1).strip()
    
    # Female/male faculty count
    if any(word in query_lower for word in ["female", "women", "woman", "lady", "ladies"]):
        if "faculty" in query_lower or "staff" in query_lower or "professor" in query_lower:
            # Count female faculty names (Ms., Mrs., Dr. with female indicators)
            female_indicators = ["Ms.", "Mrs.", "Ms ", "Mrs "]
            female_names = []
            for line in text.split("\n"):
                if any(ind in line for ind in female_indicators):
                    female_names.append(line.strip())
            if female_names:
                return f"There are approximately {len(female_names)} female faculty members in the CSE department. This includes professors, associate professors, and assistant professors."
    
    if any(word in query_lower for word in ["male", "men", "man"]):
        if "faculty" in query_lower or "staff" in query_lower or "professor" in query_lower:
            # Count male faculty names (Mr., Dr. with male indicators)
            male_indicators = ["Mr.", "Mr "]
            male_names = []
            for line in text.split("\n"):
                if any(ind in line for ind in male_indicators) and "Ms." not in line and "Mrs." not in line:
                    male_names.append(line.strip())
            if male_names:
                return f"There are approximately {len(male_names)} male faculty members in the CSE department."
    
    # How many questions
    if query_lower.startswith("how many"):
        # Look for specific numbers in context
        if "lab" in query_lower:
            lab_match = re.search(r'(\d+)\s*(labs|laboratories|computer labs)', text, re.I)
            if lab_match:
                return f"{lab_match.group(1)} laboratories"
        
        if "faculty" in query_lower or "professor" in query_lower or "staff" in query_lower:
            faculty_match = re.search(r'(\d+)\s*(faculty|professors|staff)', text, re.I)
            if faculty_match:
                return f"{faculty_match.group(1)} faculty members in the CSE department"
        
        if "student" in query_lower:
            student_match = re.search(r'(\d+)\s*(students|intake)', text, re.I)
            if student_match:
                return f"{student_match.group(1)} students"
        
        if "recruiter" in query_lower or "company" in query_lower or "companies" in query_lower:
            recruiter_match = re.search(r'(\d+)\s*\+?\s*(recruiters|companies)', text, re.I)
            if recruiter_match:
                return f"{recruiter_match.group(1)}+ recruiters visit the CSE department"
        
        # Generic number extraction
        number_match = re.search(r'(\d+)\s*(\+)?\s*([a-zA-Z\s]+)', text)
        if number_match:
            return f"{number_match.group(1)}{number_match.group(2) or ''} {number_match.group(3).strip()}"
    
    # List questions
    if query_lower.startswith("list") or "list all" in query_lower:
        # Return first 300 chars as a list snippet
        return text[:300] + "..." if len(text) > 300 else text
    
    # What is questions
    if query_lower.startswith("what is") or query_lower.startswith("what are"):
        # Return first paragraph
        paragraphs = text.split("\n")
        first_para = next((p for p in paragraphs if len(p) > 50), text[:300])
        return first_para[:400] + "..." if len(first_para) > 400 else first_para
    
    return None


# ========== LOGGING ==========
def log_query(session_id, query, response, intents):
    """Log query and response for analytics."""
    log_entry = {
        "timestamp": datetime.now().isoformat(),
        "session_id": session_id,
        "query": query,
        "response": response["answer"][:200],  # Truncate for storage
        "sources": response.get("sources", []),
        "confidence": response.get("confidence", 0),
        "method": response.get("method", "unknown"),
        "intents": intents
    }
    
    query_logs.append(log_entry)
    
    # Save logs periodically (every 10 queries)
    if len(query_logs) % 10 == 0:
        save_logs()


def save_logs():
    """Save logs to file."""
    try:
        with open(LOG_FILE, "w", encoding="utf-8") as f:
            json.dump(query_logs, f, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.error(f"Failed to save logs: {e}")


# ========== API ENDPOINTS ==========
@app.route("/")
def serve_index():
    """Serve the chatbot UI."""
    return send_from_directory(".", "chatbot_ui.html")


@app.route("/query", methods=["POST"])
def query():
    """Main query endpoint."""
    data = request.get_json(force=True)
    question = (data.get("question") or "").strip()
    session_id = data.get("session_id", "default")
    
    if not question:
        return jsonify({"answer": "Please provide a question.", "sources": [], "confidence": 0})
    
    logger.info(f"Query from {session_id}: {question}")
    
    # Detect intent
    intents = detect_intent(question)
    logger.info(f"Detected intents: {intents}")
    
    # Try Q&A matching first (keyword + semantic with low threshold)
    qa_match = find_best_qa_match(question, threshold=0.3)
    logger.info(f"Q&A match result: {qa_match is not None}")
    
    # Retrieve relevant chunks
    retrieved_chunks = retrieve_topk(question, k=TOP_K)
    
    # Generate answer
    response = generate_answer(question, intents, qa_match, retrieved_chunks)
    
    # Log query
    log_query(session_id, question, response, intents)
    
    logger.info(f"Response method: {response.get('method')}, Confidence: {response.get('confidence', 0):.2f}")
    
    return jsonify(response)


@app.route("/stats", methods=["GET"])
def stats():
    """Get chatbot usage statistics."""
    total_queries = len(query_logs)
    
    if total_queries == 0:
        return jsonify({"message": "No queries yet"})
    
    # Calculate statistics
    avg_confidence = np.mean([log.get("confidence", 0) for log in query_logs])
    
    method_counts = defaultdict(int)
    intent_counts = defaultdict(int)
    
    for log in query_logs:
        method_counts[log.get("method", "unknown")] += 1
        for intent in log.get("intents", []):
            intent_counts[intent] += 1
    
    return jsonify({
        "total_queries": total_queries,
        "average_confidence": float(avg_confidence),
        "methods": dict(method_counts),
        "intents": dict(intent_counts)
    })


@app.route("/feedback", methods=["POST"])
def feedback():
    """Collect user feedback."""
    data = request.get_json(force=True)
    
    feedback_entry = {
        "timestamp": datetime.now().isoformat(),
        "session_id": data.get("session_id", "default"),
        "query": data.get("query", ""),
        "rating": data.get("rating", 0),
        "comment": data.get("comment", "")
    }
    
    # Save feedback
    try:
        with open("chatbot_feedback.json", "a", encoding="utf-8") as f:
            f.write(json.dumps(feedback_entry, ensure_ascii=False) + "\n")
    except Exception as e:
        logger.error(f"Failed to save feedback: {e}")
    
    return jsonify({"status": "success", "message": "Thank you for your feedback!"})


if __name__ == "__main__":
    logger.info("🚀 Starting CSE Department Chatbot...")
    app.run(port=5100, debug=False)
