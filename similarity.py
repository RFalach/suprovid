from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

def read_text_file(filepath: str) -> str:
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        if not content.strip():
            raise ValueError("Файл порожній або містить лише пробіли.")
        return content
    except FileNotFoundError:
        raise FileNotFoundError(f"Файл '{filepath}' не знайдено.")
    except UnicodeDecodeError:
        try:
            with open(filepath, 'r', encoding='cp1251') as f:
                content = f.read()
            return content
        except Exception:
            raise ValueError(f"Не вдалося прочитати файл '{filepath}'. Перевірте кодування (UTF-8 або CP1251).")

def calculate_similarity(text1: str, text2: str) -> float:
    if not text1.strip() or not text2.strip():
        raise ValueError("Обидва тексти повинні бути непорожніми.")

    vectorizer = TfidfVectorizer(
        lowercase=True,
        token_pattern=r'(?u)\b[a-zA-Z]+\b',
        stop_words='english'
    )

    tfidf_matrix = vectorizer.fit_transform([text1, text2])

    similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]

    return float(similarity)


def similarity_to_percentage(similarity: float) -> str:
    return f"{similarity * 100:.1f}%"
