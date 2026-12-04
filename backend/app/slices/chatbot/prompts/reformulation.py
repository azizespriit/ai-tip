"""Prompt template for follow-up query reformulation.

Optimized for small LLMs (<=4B). Minimal tokens, single-output task.
"""

REFORMULATION_PROMPT = """Rewrite the question as a standalone search query using the conversation context.
Output only the rewritten question. Keep technical terms exact. Do not answer.

History:
{history}

Question: {question}

Rewritten:""".strip()
