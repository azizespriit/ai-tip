# Feature: RAG Chatbot

> **Module:** `chatbot`  
> **API Prefix:** `/api/v1/chat`  
> **LLM Required:** Yes � Qwen3-4B-Instruct (generation), BGE-M3 (embedding), BGE Reranker (reranking)  
> **Priority:** P0

---

## Table of Contents

1. [Overview](#1-overview)
2. [Functional Requirements](#2-functional-requirements)
3. [Technical Design](#3-technical-design)
4. [Implementation Details](#4-implementation-details)
5. [Dependencies](#5-dependencies)
6. [Testing Strategy](#6-testing-strategy)
7. [Acceptance Criteria](#7-acceptance-criteria)

---

## 1. Overview

Multi-turn RAG (Retrieval-Augmented Generation) assistant that answers architecture-related questions using the user's uploaded architecture document. Built on a LangGraph state machine with SSE streaming, source attribution, and conversation memory. Uses BGE-M3 for query embedding, Qdrant for vector retrieval, BGE Reranker for cross-encoder reranking, and Qwen3-4B-Instruct for answer generation.

---

## 2. Functional Requirements

| ID         | Requirement                                               | Priority |
| ---------- | --------------------------------------------------------- | -------- |
| FR-CHAT-01 | User must have uploaded architecture before using chatbot | P0       |
| FR-CHAT-02 | Multi-turn conversation with context memory (3 turns)     | P0       |
| FR-CHAT-03 | Query reformulation for follow-up questions               | P0       |
| FR-CHAT-04 | Retrieve relevant architecture chunks via semantic search | P0       |
| FR-CHAT-05 | Rerank retrieved chunks for precision                     | P0       |
| FR-CHAT-06 | Stream response token-by-token via SSE                    | P0       |
| FR-CHAT-07 | Source attribution (which chunks were used)               | P0       |
| FR-CHAT-08 | Graceful "not found" if no relevant chunks                | P0       |
| FR-CHAT-09 | Multiple chat sessions per user                           | P1       |
| FR-CHAT-10 | Session history stored persistently                       | P1       |

---

## 3. Technical Design

### 3.1 RAG Pipeline (LangGraph State Machine)

```
User Question
  �
  ?
Node 1: Load Session Context
  +-- Load conversation history (last 3 turns = 6 messages)
  +-- Load architecture profile summary
  +-- Verify architecture exists (abort if none)
  �
  ?
Node 2: Query Reformulation (conditional)
  +-- If conversation has history: reformulate question with context
  +-- If first message: use raw question
  �
  ?
Node 3: Query Embedding
  +-- BGE-M3 encode question ? 1024-dim query vector
  �
  ?
Node 4: Qdrant Search
  +-- Collection: arch_{user_id}
  +-- Top-K: 20 results
  +-- Score threshold: = 0.3 (filter out irrelevant)
  �
  ?
Node 5: Reranking
  +-- BGE Reranker v2-m3 (cross-encoder)
  +-- Input: top-20 chunks � query
  +-- Keep top-5 (threshold = 0.2)
  +-- If no chunks pass threshold ? fallback node
  �
  ?
Node 6: Prompt Construction
  +-- System prompt (~200 tokens)
  +-- Architecture profile summary (~300 tokens)
  +-- Retrieved context chunks (~1500 tokens)
  +-- Conversation history (3 turns, ~1200 tokens)
  +-- User question (~200 tokens)
  +-- Reserved for generation (~512 tokens)
  �  Total budget: ~4000 tokens
  �
  ?
Node 7: LLM Generation (SSE Streaming)
  +-- Qwen3-4B-Instruct via Ollama
  +-- Temperature: 0.3
  +-- Max tokens: 512
  +-- Stream tokens via Server-Sent Events
  �
  ?
Node 8: Save to Memory
  +-- Store user message in chat_messages
  +-- Store assistant response in chat_messages
  +-- Store source references (chunk_idx, section, page, score)
  +-- Update session message_count
  �
  ?
Node 9: Fallback (if no relevant chunks)
  +-- Return: "I couldn't find relevant information in your architecture document
       to answer this question. Try rephrasing or ensure the topic is covered
       in your uploaded document."
```

### 3.2 API Endpoints

| Method | Path                                  | Auth     | Request          | Response                                                   |
| ------ | ------------------------------------- | -------- | ---------------- | ---------------------------------------------------------- |
| POST   | `/api/v1/chat/sessions`               | Analyst+ | `{ title? }`     | `201 { session_id, title, created_at }`                    |
| GET    | `/api/v1/chat/sessions`               | Analyst+ | �                | `200 [ { session_id, title, message_count, updated_at } ]` |
| POST   | `/api/v1/chat/sessions/{id}/messages` | Analyst+ | `{ content }`    | SSE stream: `data: { token }` ... `data: { sources }`      |
| GET    | `/api/v1/chat/sessions/{id}/messages` | Analyst+ | `?page&per_page` | `200 [ { role, content, sources, created_at } ]`           |
| DELETE | `/api/v1/chat/sessions/{id}`          | Analyst+ | �                | `200 { message }`                                          |

### 3.3 Database Schema

**Table: `chat_sessions`**

| Column                   | Type         | Constraints                                       |
| ------------------------ | ------------ | ------------------------------------------------- |
| id                       | UUID         | PK                                                |
| user_id                  | UUID         | FK ? users, CASCADE                               |
| architecture_document_id | UUID         | FK ? architecture_documents                       |
| title                    | VARCHAR(255) | Auto-generated from first message if not provided |
| message_count            | INTEGER      | DEFAULT 0                                         |
| created_at               | TIMESTAMPTZ  | DEFAULT NOW()                                     |
| updated_at               | TIMESTAMPTZ  | DEFAULT NOW()                                     |

**Table: `chat_messages`**

| Column             | Type        | Constraints                        |
| ------------------ | ----------- | ---------------------------------- |
| id                 | UUID        | PK                                 |
| session_id         | UUID        | FK ? chat_sessions, CASCADE        |
| role               | VARCHAR(20) | CHECK IN (user, assistant, system) |
| content            | TEXT        | NOT NULL                           |
| sources_json       | JSONB       | Array of source references         |
| tokens_used        | INTEGER     | Total tokens (prompt + response)   |
| processing_time_ms | INTEGER     | End-to-end latency                 |
| created_at         | TIMESTAMPTZ | DEFAULT NOW()                      |

### 3.4 ML Models Used

| Model                   | Task                    | Parameters                    |
| ----------------------- | ----------------------- | ----------------------------- |
| Qwen3-4B-Instruct     | Answer generation       | temp 0.3, max_tokens 512      |
| BAAI/bge-m3             | Query embedding         | 1024-dim, FP16                |
| BAAI/bge-reranker-v2-m3 | Cross-encoder reranking | top-20 ? top-5, threshold 0.2 |

---

## 4. Implementation Details

### 4.1 Token Budget (Optimized for 4B)

| Component                      | Token Budget | Notes                    |
| ------------------------------ | ------------ | ------------------------ |
| System prompt                  | ~200         | Concise, directive rules |
| Architecture summary           | ~300         | From profile_json        |
| Retrieved chunks (top-5)       | ~1500        | ~300 tokens per chunk    |
| Conversation history (3 turns) | ~1200        | ~200 tokens per message  |
| User question                  | ~200         | Current question         |
| Generation output              | ~512         | max_tokens setting       |
| **Total**                      | **~3900**    | Within 4K budget         |

### 4.2 System Prompt

```
You are a cybersecurity architecture assistant for a SOC team. Answer questions
ONLY using the provided architecture context. Be specific about zones, assets,
and services mentioned in the context.

Rules:
- If the answer is not in the provided context, say so clearly
- Reference specific assets, zones, and services by name
- Mention security implications when relevant
- Keep answers concise (3-5 sentences for simple questions)
- Never invent infrastructure components not in the context
```

### 4.3 SSE Streaming Format

```
event: token
data: {"token": "The"}

event: token
data: {"token": " DMZ"}

event: token
data: {"token": " zone"}

...

event: sources
data: {"sources": [
  {"chunk_idx": 3, "section": "Network Architecture", "page": 2, "score": 0.87},
  {"chunk_idx": 7, "section": "DMZ Configuration", "page": 4, "score": 0.82}
]}

event: done
data: {"tokens_used": 342, "processing_time_ms": 4200}
```

### 4.4 Query Reformulation

When conversation history exists, reformulate the follow-up question to be self-contained:

```
Given the conversation history:
User: What servers are in the DMZ?
Assistant: The DMZ contains a web server (Apache 2.4) and a reverse proxy (Nginx).

Current question: What ports are exposed on the first one?

Reformulated: What ports are exposed on the Apache 2.4 web server in the DMZ?
```

This is done by a lightweight Qwen3-4B call (temp 0.1, max_tokens 100) before the retrieval step.

### 4.5 Reranker Behavior

- **Input:** Top-20 chunks from Qdrant + user query
- **Model:** BGE Reranker v2-m3 (cross-encoder)
- **Output:** Re-scored chunks, keep top-5 with score = 0.2
- **Fallback:** If reranker unavailable, use top-5 from Qdrant directly (cosine similarity)

### 4.6 Error Handling

| Scenario                 | Handling                                                       |
| ------------------------ | -------------------------------------------------------------- |
| No architecture uploaded | Return message: "Please upload an architecture document first" |
| No chunks pass threshold | Fallback response: "No relevant information found"             |
| Ollama unavailable       | Return error: "LLM service unavailable. Try again later."      |
| Qdrant unavailable       | Return error: "Search service unavailable. Try again later."   |
| Session not found        | 404 Not Found                                                  |
| Empty question           | 400 Bad Request                                                |

---

## 5. Dependencies

| Dependency                 | Purpose                                     |
| -------------------------- | ------------------------------------------- |
| PostgreSQL                 | Chat sessions, messages, source attribution |
| Qdrant                     | Architecture chunk retrieval                |
| Ollama (Qwen3-4B)        | Answer generation + query reformulation     |
| BGE-M3 (HuggingFace)       | Query embedding                             |
| BGE Reranker (HuggingFace) | Cross-encoder chunk reranking               |
| Redis                      | Optional: session context cache             |
| LangGraph                  | State machine orchestration                 |
| Architecture module        | Must have uploaded architecture             |

---

## 6. Testing Strategy

| Test                           | Type        | Description                                   |
| ------------------------------ | ----------- | --------------------------------------------- |
| Create session                 | Unit        | Returns 201 with session_id                   |
| Send message (no architecture) | Unit        | Returns helpful error message                 |
| Send message (valid)           | Integration | Returns SSE stream with tokens + sources      |
| Query reformulation            | Unit        | Follow-up question expanded correctly         |
| Reranker filtering             | Unit        | Low-score chunks filtered out                 |
| Fallback (no chunks)           | Unit        | Graceful "not found" message returned         |
| History window (3 turns)       | Integration | Only last 3 turns sent to LLM                 |
| Source attribution             | Integration | Response includes correct chunk references    |
| Session persistence            | Integration | Messages retrievable via GET                  |
| Concurrent sessions            | Integration | Multiple sessions per user work independently |

---

## 7. Acceptance Criteria

- [ ] Chatbot requires architecture upload before use
- [ ] Questions answered using RAG over architecture chunks
- [ ] Response streamed token-by-token via SSE
- [ ] Source attribution included (chunk section, page, score)
- [ ] Follow-up questions reformulated for context
- [ ] 3-turn history maintained in conversation context
- [ ] Graceful response when no relevant chunks found
- [ ] Multiple chat sessions supported per user
- [ ] Conversation history persisted and retrievable
- [ ] Reranker improves precision of retrieved context

