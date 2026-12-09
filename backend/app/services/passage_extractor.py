"""
Enterprise Knowledge Navigator - Search Passage Extractor
Selects the most relevant 1-3 sentences from retrieved document chunks,
identifies section headings, and highlights matching query concepts.
"""

import re
from typing import List, Dict, Any, Optional

STOP_WORDS = {
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and", "any", "are",
    "as", "at", "be", "because", "been", "before", "being", "below", "between", "both", "but",
    "by", "can", "did", "do", "does", "doing", "don", "down", "during", "each", "few", "for",
    "from", "further", "had", "has", "have", "having", "he", "her", "here", "hers", "herself",
    "him", "himself", "his", "how", "i", "if", "in", "into", "is", "it", "its", "itself", "just",
    "me", "more", "most", "my", "myself", "no", "nor", "not", "now", "of", "off", "on", "once",
    "only", "or", "other", "our", "ours", "ourselves", "out", "over", "own", "s", "same", "she",
    "should", "so", "some", "such", "t", "than", "that", "the", "their", "theirs", "them",
    "themselves", "then", "there", "these", "they", "this", "those", "through", "to", "too",
    "under", "until", "up", "very", "was", "we", "were", "what", "when", "where", "which",
    "while", "who", "whom", "why", "will", "with", "you", "your", "yours", "yourself",
    "yourselves", "per", "many", "much", "tell", "give", "show", "find", "get", "provided"
}

TOPIC_SECTION_MAP = [
    (r'\b(?:travel\s+reimbursement|per\s+diem|lodging|expense\s+claim|flight)\b', "Travel & Expense Reimbursement Policy"),
    (r'\b(?:sick\s+leave|medical\s+certificate)\b', "Sick Leave Policy"),
    (r'\b(?:annual\s+leave|vacation)\b', "Annual Leave Policy"),
    (r'\b(?:maternity\s+leave|paternity\s+leave|bereavement)\b', "Special Leave Policy"),
    (r'\b(?:working\s+hours|office\s+hours|core\s+hours|attendance)\b', "Working Hours & Attendance"),
    (r'\b(?:work-from-home|wfh|telecommut|remote\s+work)\b', "Remote Work Policy"),
    (r'\b(?:laptop|hardware\s+refresh|thinkpad|latitude)\b', "Laptop & Hardware Policy"),
    (r'\b(?:it\s+support|helpdesk|sla|ticket)\b', "IT Support & Helpdesk SLAs"),
    (r'\b(?:password|mfa|2fa|lockout)\b', "Password & Authentication Security"),
    (r'\b(?:meeting\s+room|boardroom|conference\s+room)\b', "Meeting Room Booking Policy"),
    (r'\b(?:visitor|guest\s+pass|security\s+escort)\b', "Visitor Access & Facilities Security"),
    (r'\b(?:encryption|aes-256|tls)\b', "Data Encryption Standards")
]


def normalize_root(w: str) -> str:
    """Extracts base root stem of words for morphological matching."""
    w = w.lower().strip()
    if len(w) <= 3:
        return w
    for suffix in ("ing", "tion", "tions", "ment", "ments", "able", "ible", "ness", "ies", "es", "ed", "ly", "s"):
        if w.endswith(suffix) and len(w) - len(suffix) >= 3:
            w = w[:-len(suffix)]
            break
    if w.endswith("y"):
        w = w[:-1]
    w = w.rstrip("e")
    return w


def extract_section_from_text(chunk_text: str, focus_pos: int = 0, snippet_text: str = "") -> Optional[str]:
    """Finds the section heading immediately preceding the matched sentence or infers from topic."""
    search_scope = chunk_text[:focus_pos + 40] if focus_pos > 0 else ""

    if search_scope:
        # 1. Numbered sub-sections: e.g. "1.2 Sick Leave Policy"
        pat_sub = r'(?:^|\n)\s*(?:(?:Section\s+)?(\d+\.\d+[\s:–\-]+[A-Za-z0-9\s/(),&]+?))(?=\n|$)'
        m_sub = list(re.finditer(pat_sub, search_scope))
        if m_sub:
            sec_text = m_sub[-1].group(1).strip()
            sec_m = re.match(r'^(\d+\.\d+)[\s:–\-]+(.*)$', sec_text)
            if sec_m:
                return f"{sec_m.group(1)} – {sec_m.group(2).strip()}"
            return sec_text

        # 2. Main sections: e.g. "Section 1: Annual Leave, Sick Leave, and Time Off"
        pat_main = r'(?:^|\n)\s*((?:Section\s+\d+[:\s–\-]+|\d+\.\s+)[A-Za-z0-9\s/(),&]+?)(?=\n|$)'
        m_main = list(re.finditer(pat_main, search_scope))
        if m_main:
            return m_main[-1].group(1).strip()

        # 3. Known titled sections or Leave Type headers
        pat_leave = r'(Leave Type:\s*[A-Za-z\s]+)'
        m_leave = list(re.finditer(pat_leave, search_scope))
        if m_leave:
            return m_leave[-1].group(1).strip()

    # 4. If nothing precedes focus pos in this chunk, match snippet topic
    check_text = snippet_text or chunk_text
    for pattern, sec_name in TOPIC_SECTION_MAP:
        if re.search(pattern, check_text, re.I):
            return sec_name

    return None


def is_pure_heading(line: str) -> bool:
    """Detects whether a single line is a section heading rather than body text."""
    line = line.strip()
    if not line or len(line) > 85:
        return False
    if line.endswith(('.', '?', '!', ';')):
        return False
    if re.match(r'^(?:Section\s+\d+[:\s–\-]+|\d+\.\d+[\s:–\-]+|\d+\.\s+)[A-Za-z0-9\s/(),&–\-]+$', line, re.I):
        return True
    if re.match(r'^[A-Z][A-Za-z0-9\s/(),&–\-]{3,60}:?$', line):
        return True
    return False


def extract_search_passage(
    chunk_content: str,
    query: str,
    matched_terms: Optional[List[str]] = None
) -> Dict[str, Any]:
    """
    Selects 1-3 highly relevant sentences from the chunk aligning with the query.
    Extracts the section title and returns key terms to highlight.
    """
    if not chunk_content or not chunk_content.strip():
        return {"snippet": "", "section": None, "highlight_terms": []}

    q_lower = query.lower().strip()
    q_words = [w for w in re.findall(r'\b[A-Za-z0-9_-]+\b', q_lower) if len(w) >= 2]
    content_words = [w for w in q_words if w not in STOP_WORDS]
    content_roots = {normalize_root(w) for w in content_words}

    # Extract multi-word phrases for phrase matching
    query_phrases = []
    if len(content_words) >= 2:
        for i in range(len(content_words) - 1):
            query_phrases.append(f"{content_words[i]} {content_words[i+1]}")
    for p in ("sick leave", "annual leave", "working hours", "work from home", "remote work",
              "laptop replacement", "travel reimbursement", "meeting room", "visitor access",
              "password security", "service level", "incident report", "hardware refresh"):
        if p in q_lower and p not in query_phrases:
            query_phrases.append(p)

    lines = chunk_content.split('\n')
    candidates = []
    current_sec = None
    char_cursor = 0

    for line_idx, raw_line in enumerate(lines):
        line = raw_line.strip()
        line_start = char_cursor
        char_cursor += len(raw_line) + 1

        if not line:
            continue

        if is_pure_heading(line):
            current_sec = line
            continue

        temp_line = re.sub(r'(\d+)\.(\d+)', r'\1<DOT>\2', line)
        temp_line = re.sub(r'\b(e\.g|i\.e|vs|etc|Pvt|Ltd|approx|Ext)\.', r'\1<PERIOD>', temp_line, flags=re.I)
        raw_sents = re.split(r'(?<=[.!?])\s+', temp_line)

        for s_idx, raw_s in enumerate(raw_sents):
            s = raw_s.replace('<DOT>', '.').replace('<PERIOD>', '.').strip()
            s = re.sub(r'^[\u2022\u25aa\u25cf\*\-\d+\.]+\s*', '', s).strip()
            if len(s) < 18:
                continue

            emb_sec_m = re.match(r'^(\d+\.\d+[\s:–\-]+[A-Za-z0-9\s/(),&]+?)\s+([A-Z].*)$', s)
            sent_sec = current_sec
            if emb_sec_m:
                sent_sec = emb_sec_m.group(1).strip()
                s = emb_sec_m.group(2).strip()

            candidates.append({
                "sentence": s,
                "section": sent_sec,
                "line_idx": line_idx,
                "sent_idx": s_idx,
                "char_len": len(s),
                "pos": line_start
            })

    if not candidates:
        snippet = chunk_content[:250].strip()
        return {
            "snippet": snippet + ("..." if len(chunk_content) > 250 else ""),
            "section": extract_section_from_text(chunk_content),
            "highlight_terms": content_words[:5]
        }

    scored_candidates = []
    is_sick_q = "sick" in q_lower
    is_annual_q = "annual" in q_lower and not is_sick_q
    is_replace_q = any(normalize_root(w) == "replac" for w in content_words)

    for cand_idx, cand in enumerate(candidates):
        sent = cand["sentence"]
        sent_lower = sent.lower()
        sec_str = (cand["section"] or "").lower()
        s_words = [w for w in re.findall(r'\b[A-Za-z0-9_-]+\b', sent_lower) if len(w) >= 2]
        s_roots = {normalize_root(w) for w in s_words}

        score = 0.0

        for cw in content_words:
            if re.search(r'\b' + re.escape(cw) + r'\b', sent_lower):
                score += 3.5
            elif normalize_root(cw) in s_roots:
                score += 2.5

        for ph in query_phrases:
            if ph in sent_lower:
                score += 8.0
            elif ph in sec_str:
                score += 5.0

        for cw in content_words:
            if re.search(r'\b' + re.escape(cw) + r'\b', sec_str) or normalize_root(cw) in [normalize_root(x) for x in re.findall(r'\b[A-Za-z0-9_-]+\b', sec_str)]:
                score += 2.0

        if is_sick_q:
            if "sick" in sent_lower or "sick" in sec_str:
                score += 10.0
            if "annual leave" in sent_lower and "sick" not in sent_lower:
                score -= 15.0

        if is_annual_q:
            if "annual" in sent_lower or "annual" in sec_str:
                score += 10.0
            if "sick leave" in sent_lower and "annual" not in sent_lower:
                score -= 15.0

        if is_replace_q:
            if "replac" in s_roots or "replac" in [normalize_root(x) for x in re.findall(r'\b[A-Za-z0-9_-]+\b', sec_str)]:
                score += 12.0
            elif "upon joining" in sent_lower:
                score -= 5.0

        if any(kw in q_lower for kw in ("how many", "how much", "how often", "when", "what time", "hours", "cycle")):
            if re.search(r'\b\d+(?:\.\d+)?\b|\b(?:hours?|days?|months?|weeks?|years?|am|pm)\b', sent_lower):
                score += 2.5

        scored_candidates.append((score, cand_idx, cand))

    scored_candidates.sort(key=lambda x: x[0], reverse=True)
    best_score, best_idx, best_cand = scored_candidates[0]

    if best_score <= 0.0:
        best_cand = candidates[0]
        best_idx = 0

    selected_sentences = [best_cand["sentence"]]
    total_len = len(best_cand["sentence"])

    if total_len < 160 and best_idx + 1 < len(candidates):
        next_cand = candidates[best_idx + 1]
        if next_cand["section"] == best_cand["section"] and total_len + next_cand["char_len"] < 320:
            selected_sentences.append(next_cand["sentence"])

    snippet = " ".join(selected_sentences)
    final_section = best_cand["section"] or extract_section_from_text(chunk_content, best_cand.get("pos", 0), snippet)

    highlight_terms = set()
    for cw in content_words:
        if re.search(r'\b' + re.escape(cw) + r'\b', snippet, re.I):
            highlight_terms.add(cw)
        else:
            cw_root = normalize_root(cw)
            for sw in re.findall(r'\b[A-Za-z0-9_-]+\b', snippet):
                if normalize_root(sw) == cw_root:
                    highlight_terms.add(sw.lower())

    for ph in query_phrases:
        if ph in snippet.lower():
            highlight_terms.add(ph)
    if matched_terms:
        for mt in matched_terms:
            if mt.lower() in snippet.lower():
                highlight_terms.add(mt.lower())

    metrics = re.findall(r'\b\d+\s*(?:paid\s+)?(?:working\s+|sick\s+|annual\s+|calendar\s+)?(?:days?|months?|weeks?|hours?|years?|gb|mbps|am|pm)\b', snippet, re.I)
    for m in metrics:
        highlight_terms.add(m.strip().lower())

    times = re.findall(r'\b\d{1,2}:\d{2}\s*(?:AM|PM)\b', snippet, re.I)
    for t in times:
        highlight_terms.add(t.strip().lower())

    return {
        "snippet": snippet,
        "section": final_section,
        "highlight_terms": sorted(list(highlight_terms), key=lambda x: len(x), reverse=True)
    }
