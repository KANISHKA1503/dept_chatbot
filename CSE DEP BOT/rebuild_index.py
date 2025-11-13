"""
Rebuild FAISS index and chunks_meta.json from qa_dataset.json
This ensures the search index matches your Q&A dataset
"""

import json
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

print("🔄 Rebuilding FAISS index from qa_dataset.json...")
print("=" * 60)

# Load Q&A dataset
print("1️⃣  Loading Q&A dataset...")
with open('qa_dataset.json', 'r', encoding='utf-8-sig') as f:
    qa_dataset = json.load(f)
print(f"   ✓ Loaded {len(qa_dataset)} Q&A pairs")

# Load embedding model
print("\n2️⃣  Loading embedding model...")
model = SentenceTransformer('all-MiniLM-L6-v2')
print("   ✓ Model loaded")

# Create text chunks (combine question + answer)
print("\n3️⃣  Creating text chunks...")
chunks = []
for qa in qa_dataset:
    # Combine question and answer for better semantic search
    chunk_text = f"Q: {qa['question']}\nA: {qa['answer']}"
    chunks.append(chunk_text)
print(f"   ✓ Created {len(chunks)} text chunks")

# Generate embeddings
print("\n4️⃣  Generating embeddings (this may take a minute)...")
embeddings = model.encode(chunks, show_progress_bar=True, convert_to_numpy=True)
embeddings = embeddings.astype('float32')
print(f"   ✓ Generated {len(embeddings)} embeddings ({embeddings.shape[1]}D vectors)")

# Build FAISS index
print("\n5️⃣  Building FAISS index...")
index = faiss.IndexFlatL2(embeddings.shape[1])
index.add(embeddings)
print(f"   ✓ FAISS index built with {index.ntotal} vectors")

# Save FAISS index
print("\n6️⃣  Saving FAISS index...")
faiss.write_index(index, 'chunks_index.faiss')
print("   ✓ Saved to chunks_index.faiss")

# Create metadata
print("\n7️⃣  Creating metadata...")
metadata = []
for i, qa in enumerate(qa_dataset):
    metadata.append({
        'chunk_id': i,
        'text': chunks[i],
        'url': qa.get('source', 'https://sece.ac.in/'),
        'question': qa['question'],
        'answer': qa['answer'],
        'category': qa.get('category', 'general')
    })

# Save metadata
print("\n8️⃣  Saving metadata...")
with open('chunks_meta.json', 'w', encoding='utf-8') as f:
    json.dump(metadata, f, indent=2, ensure_ascii=False)
print("   ✓ Saved to chunks_meta.json")

print("\n" + "=" * 60)
print("✅ SUCCESSFULLY REBUILT INDEX!")
print(f"   • FAISS Index: {index.ntotal} vectors")
print(f"   • Dimensions: {embeddings.shape[1]}D")
print(f"   • Metadata: {len(metadata)} entries")
print("\n🔄 Restart chatbot server to use new index")
print("=" * 60)
