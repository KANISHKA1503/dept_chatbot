"""Fix CSV and convert to JSON"""
import csv
import json

# Read CSV with proper quoting
qa_pairs = []
with open('qa_dataset.csv', 'r', encoding='utf-8-sig') as f:
    reader = csv.DictReader(f)
    for row in reader:
        if 'Question' in row and 'Answer' in row:
            qa_pairs.append({
                'question': row['Question'].strip(),
                'answer': row['Answer'].strip(),
                'source': row.get('Source', '').strip()
            })

print(f"✓ Loaded {len(qa_pairs)} Q&A pairs from CSV")

# Save as JSON
with open('qa_dataset.json', 'w', encoding='utf-8') as f:
    json.dump(qa_pairs, f, indent=2, ensure_ascii=False)

print(f"✓ Saved {len(qa_pairs)} Q&A pairs to JSON")
print("\nNow run: rebuild_index.py")
