"""Shared lexical scoring and rank fusion."""
import math
import re

RRF_K = 60
BM25_K1 = 1.2
BM25_B = 0.75

_ASCII = re.compile(r'[a-z0-9_+#.-]+')
_CJK = re.compile(r'[\u3400-\u9fff]')


def tokenize(text):
    lowered = text.lower()
    tokens = [match.group(0) for match in _ASCII.finditer(lowered)]
    characters = _CJK.findall(text)
    tokens.extend(characters[index] + characters[index + 1] for index in range(len(characters) - 1))
    tokens.extend(characters)
    return [token for token in tokens if token.strip()]


def bm25_scores(query, documents):
    """documents: [(chunk_id, text)] -> [(chunk_id, score)] sorted by score then id."""
    query_tokens = tokenize(query)
    if not query_tokens or not documents:
        return []
    tokenized = [(chunk_id, tokenize(text)) for chunk_id, text in documents]
    total = len(tokenized)
    average = sum(len(tokens) for _, tokens in tokenized) / total or 1
    frequencies = {}
    for _, tokens in tokenized:
        for token in set(tokens):
            frequencies[token] = frequencies.get(token, 0) + 1
    scores = []
    for chunk_id, tokens in tokenized:
        score = 0.0
        for token in set(query_tokens):
            count = tokens.count(token)
            if not count:
                continue
            document_frequency = frequencies.get(token, 0)
            idf = math.log(1 + (total - document_frequency + 0.5) / (document_frequency + 0.5))
            score += idf * count * (BM25_K1 + 1) / (
                count + BM25_K1 * (1 - BM25_B + BM25_B * len(tokens) / average))
        if score:
            scores.append((chunk_id, score))
    return sorted(scores, key=lambda pair: (-pair[1], pair[0]))


def reciprocal_rank_fusion(rankings, k=RRF_K):
    """rankings: {method: [(chunk_id, score)] ranked best-first}; different scales are never added."""
    fused = {}
    for method, rows in rankings.items():
        seen = set()
        rank = 0
        for chunk_id, _score in rows:
            if chunk_id in seen:
                continue
            seen.add(chunk_id)
            rank += 1
            entry = fused.setdefault(chunk_id, {'score': 0.0, 'ranks': {}, 'distances': {}})
            entry['score'] += 1.0 / (k + rank)
            entry['ranks'][method] = rank
            entry['distances'][method] = _score
    return sorted(fused.items(), key=lambda pair: (-pair[1]['score'], pair[0]))


