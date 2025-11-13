# CSE Department Chatbot - Complete Documentation

## 📋 Table of Contents
1. [Overview](#overview)
2. [Features](#features)
3. [Architecture](#architecture)
4. [Installation](#installation)
5. [Usage](#usage)
6. [Testing & Evaluation](#testing--evaluation)
7. [API Reference](#api-reference)
8. [Future Enhancements](#future-enhancements)
9. [Troubleshooting](#troubleshooting)

---

## 🎯 Overview

The CSE Department Chatbot is an intelligent, text-based conversational assistant designed specifically for the Computer Science & Engineering department. It provides accurate, up-to-date information about faculty, labs, placements, achievements, events, research, and academic programs.

### Key Capabilities
- **Accurate Responses**: Uses hybrid retrieval (semantic search + Q&A matching + keyword extraction)
- **Real-time Data**: Scrapes official department webpages for latest information
- **Conversational**: Maintains context and provides natural responses
- **Monitored**: Comprehensive logging and analytics
- **Tested**: Automated testing framework with multiple evaluation metrics

---

## ✨ Features

### 1. **Hybrid Retrieval System**
   - Semantic search using FAISS vector database
   - Pre-built Q&A dataset for common questions
   - Keyword and pattern-based extraction
   - Intent detection for specialized handling

### 2. **Data Sources**
   - Official department webpages (7 URLs)
   - Structured data extraction (faculty, labs, stats, events)
   - Comprehensive Q&A dataset (50+ pairs)
   - Continuously updatable through web scraping

### 3. **User Interface**
   - Modern, responsive web interface
   - Real-time typing indicators
   - Quick question buttons
   - Source citations for transparency
   - Confidence scores for each response

### 4. **Logging & Monitoring**
   - Query and response logging
   - User feedback collection
   - Usage statistics and analytics
   - Performance metrics tracking

### 5. **Testing & Validation**
   - 20+ test cases covering all categories
   - Automated evaluation metrics:
     - **Accuracy**: Keyword matching
     - **Relevance**: Semantic similarity
     - **Completeness**: Response adequacy
     - **Consistency**: Repeated query stability
     - **Response Time**: Speed measurement
   - Stress testing capabilities

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    User Interface (HTML/JS)                 │
│                     chatbot_ui.html                         │
└────────────────────┬────────────────────────────────────────┘
                     │ HTTP Request
                     ▼
┌─────────────────────────────────────────────────────────────┐
│              Flask API (advanced_chatbot.py)                │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ Intent Detection → Q&A Matching → FAISS Retrieval    │  │
│  └──────────────────────────────────────────────────────┘  │
└─┬───────────────────┬───────────────────┬───────────────────┘
  │                   │                   │
  ▼                   ▼                   ▼
┌─────────┐    ┌─────────────┐    ┌──────────────┐
│ FAISS   │    │ Q&A Dataset │    │ Conversation │
│ Index   │    │ (JSON)      │    │ History      │
└─────────┘    └─────────────┘    └──────────────┘
```

### Components

1. **enhanced_scraper.py**: Web scraping + structured data extraction
2. **qa_dataset_builder.py**: Q&A pair generation from scraped data
3. **chunk_and_save.py**: Text chunking for vector database
4. **create_index.py**: FAISS index creation
5. **advanced_chatbot.py**: Main chatbot engine with Flask API
6. **chatbot_ui.html**: User interface
7. **test_framework.py**: Testing and evaluation suite

---

## 🚀 Installation

### Prerequisites
- Python 3.8 or higher
- Internet connection (for initial scraping)
- 2GB RAM minimum
- Windows, macOS, or Linux

### Step 1: Install Dependencies

```powershell
# Create and activate virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# Install required packages
pip install flask flask-cors sentence-transformers faiss-cpu pandas numpy beautifulsoup4 lxml requests scikit-learn
```

### Step 2: Scrape and Prepare Data

```powershell
# Run enhanced scraper (extracts structured data)
python enhanced_scraper.py

# Build Q&A dataset
python qa_dataset_builder.py

# Create text chunks
python chunk_and_save.py

# Build FAISS index
python create_index.py
```

This generates:
- `sece_cse_pages_raw.json` - Raw scraped content
- `structured_data.json` - Extracted structured information
- `qa_dataset.json/csv/txt` - Q&A pairs
- `sece_cse_chunks.csv` - Text chunks
- `chunks_index.faiss` - FAISS vector index
- `chunks_meta.json` - Metadata for chunks

---

## 💻 Usage

### Starting the Chatbot

```powershell
# Activate virtual environment
.\venv\Scripts\Activate.ps1

# Start the chatbot server
python advanced_chatbot.py
```

The chatbot will start on `http://127.0.0.1:5100`

### Accessing the Interface

1. Open your web browser
2. Navigate to: `http://127.0.0.1:5100`
3. Start asking questions!

### Example Queries

**Faculty Questions:**
- "Who is the HOD?"
- "How many faculty members are there?"
- "List all faculty with PhD"

**Labs Questions:**
- "How many labs does CSE have?"
- "Tell me about the AI lab"
- "What facilities are available?"

**Placements:**
- "What is the highest package?"
- "Who are the top recruiters?"
- "How many companies visit for placements?"

**Achievements:**
- "Tell me about recent student achievements"
- "What hackathons have students won?"

**Research:**
- "How many publications does CSE have?"
- "What are the research areas?"

**General:**
- "What subjects are taught in CSE?"
- "What is the vision of the department?"
- "Tell me about the CSE curriculum"

---

## 🧪 Testing & Evaluation

### Running Tests

```powershell
# Ensure chatbot is running first
python advanced_chatbot.py

# In another terminal, run tests
python test_framework.py
```

### Evaluation Metrics

1. **Accuracy (0-1)**: Percentage of expected keywords found in response
2. **Relevance (0-1)**: Semantic similarity between question and answer
3. **Completeness (0-1)**: Whether response provides sufficient information
4. **Consistency (0-1)**: Stability of answers across repeated queries
5. **Response Time (seconds)**: Speed of answer generation
6. **User Satisfaction**: Feedback ratings from users

### Test Results Interpretation

- **Pass Rate**: Should be ≥ 80% for production readiness
- **Average Accuracy**: Target ≥ 0.70
- **Average Relevance**: Target ≥ 0.60
- **Response Time**: Should be < 2 seconds per query
- **Consistency Score**: Should be ≥ 0.85

---

## 📡 API Reference

### POST /query

Send a question to the chatbot.

**Request:**
```json
{
  "question": "Who is the HOD?",
  "session_id": "optional_session_id"
}
```

**Response:**
```json
{
  "answer": "Dr. R. Subha",
  "sources": ["https://sece.ac.in/department-computer-science-engineering-2/"],
  "confidence": 0.95,
  "method": "qa_match",
  "category": "faculty"
}
```

### GET /stats

Get chatbot usage statistics.

**Response:**
```json
{
  "total_queries": 150,
  "average_confidence": 0.82,
  "methods": {
    "qa_match": 80,
    "retrieval": 60,
    "intent": 10
  },
  "intents": {
    "faculty": 45,
    "labs": 30,
    "placements": 25
  },
  "active_sessions": 5
}
```

### POST /feedback

Submit user feedback.

**Request:**
```json
{
  "session_id": "session_123",
  "query": "Who is the HOD?",
  "rating": 5,
  "comment": "Very helpful!"
}
```

---

## 🔮 Future Enhancements

### Short-term (1-3 months)
1. **Advanced NLU**: Integrate with GPT/Claude for better answer generation
2. **Voice Support**: Add speech-to-text and text-to-speech
3. **Multi-language**: Support for regional languages
4. **Mobile App**: Native iOS/Android apps
5. **Rich Media**: Images, videos, PDFs in responses

### Mid-term (3-6 months)
1. **Integration with Rasa/Dialogflow**: Professional dialogue management
2. **Database Backend**: Store structured data in PostgreSQL/MongoDB
3. **Admin Dashboard**: Content management and analytics
4. **SSO Integration**: Student/faculty authentication
5. **Personalization**: User-specific recommendations

### Long-term (6-12 months)
1. **Multi-department**: Expand to all departments
2. **Academic Assistant**: Course registration, timetables, grades
3. **Proactive Notifications**: Event reminders, deadline alerts
4. **Advanced Analytics**: Predictive insights, trend analysis
5. **AI Tutoring**: Subject-specific help for students

---

## 🔧 Troubleshooting

### Common Issues

**1. "Module not found" errors**
```powershell
# Reinstall dependencies
pip install -r requirements.txt
```

**2. "FAISS index not found"**
```powershell
# Rebuild index
python create_index.py
```

**3. "Connection refused" when accessing UI**
```powershell
# Check if chatbot is running
# Verify port 5100 is not in use
netstat -an | findstr "5100"
```

**4. "No structured data found"**
```powershell
# Run scraper and dataset builder
python enhanced_scraper.py
python qa_dataset_builder.py
```

**5. Slow response times**
- Reduce TOP_K in advanced_chatbot.py
- Use smaller embedding model
- Add caching for frequent queries

**6. Low accuracy in responses**
- Update web scraping to get latest data
- Add more Q&A pairs to dataset
- Adjust similarity thresholds

### Updating Data

To refresh the chatbot with latest information:

```powershell
# Re-scrape websites
python enhanced_scraper.py

# Rebuild Q&A dataset
python qa_dataset_builder.py

# Recreate chunks and index
python chunk_and_save.py
python create_index.py

# Restart chatbot
python advanced_chatbot.py
```

### Performance Optimization

1. **Use GPU for embeddings** (if available):
   ```python
   # In advanced_chatbot.py
   embed_model = SentenceTransformer(EMBED_MODEL_NAME, device='cuda')
   ```

2. **Enable caching**:
   - Cache frequent queries
   - Store embeddings in memory

3. **Optimize FAISS**:
   - Use IndexIVFFlat for large datasets
   - Quantization for memory efficiency

---

## 📊 Monitoring & Maintenance

### Daily Checks
- Review chatbot_logs.json for errors
- Check response confidence scores
- Monitor failed queries

### Weekly Tasks
- Analyze usage statistics
- Review user feedback
- Update Q&A dataset with new questions

### Monthly Maintenance
- Re-scrape department webpages
- Retrain/update embeddings
- Review and optimize slow queries
- Update test cases

---

## 📝 File Structure

```
CSE DEP BOT/
├── enhanced_scraper.py          # Web scraping + data extraction
├── qa_dataset_builder.py        # Q&A dataset generation
├── chunk_and_save.py            # Text chunking
├── create_index.py              # FAISS index creation
├── advanced_chatbot.py          # Main chatbot engine
├── chatbot_ui.html              # Web interface
├── test_framework.py            # Testing suite
├── README.md                    # This file
├── requirements.txt             # Python dependencies
├── sece_cse_pages_raw.json     # Scraped data
├── structured_data.json         # Extracted structured info
├── qa_dataset.json/csv/txt      # Q&A pairs
├── sece_cse_chunks.csv         # Text chunks
├── chunks_index.faiss           # FAISS index
├── chunks_meta.json             # Chunk metadata
├── chatbot_logs.json            # Query logs
└── chatbot_feedback.json        # User feedback
```

---

## 👥 Support & Contact

For issues, questions, or suggestions:
- Email: cse_support@sece.ac.in
- Department Office: +914259200374

---

## 📄 License

This chatbot is developed for Sri Eshwar College of Engineering, CSE Department.

---

**Last Updated**: November 13, 2025
**Version**: 1.0.0
**Developed by**: CSE Department Team
