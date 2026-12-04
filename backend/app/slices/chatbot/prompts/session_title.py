"""Prompt template for LLM-based chat session title generation.

Optimized for small LLMs. Single-output extraction task.
"""

SESSION_TITLE_PROMPT = """Write a short title (max 8 words) for this question. No quotes, no explanation.

Question: {question}

Title:""".strip()
