# TenderLens AI

# System Architecture

**Version:** 1.0

**Current Phase:** Phase 1 – Intelligent Tender Analysis using Retrieval-Augmented Generation (RAG)

---

# Purpose

This document describes the complete technical architecture of TenderLens AI.

It explains how the system is organized, how different components communicate, and how the architecture is designed to scale across all planned development phases.

This document should be consulted before making architectural or structural changes to the project.

---

# Architecture Philosophy

TenderLens AI follows a layered architecture based on Clean Architecture principles.

The primary goals are:

- Separation of Concerns
- Modularity
- Scalability
- Maintainability
- Extensibility
- Testability
- Production-quality engineering

Each layer has a single responsibility and communicates only with adjacent layers.

---

# High-Level Architecture

```
                    User
                      │
                      ▼
              React Frontend
                      │
               REST API (HTTP)
                      │
                      ▼
              FastAPI Backend
                      │
          ┌───────────┼───────────┐
          ▼           ▼           ▼
      API Layer   Service Layer   Configuration
                      │
                      ▼
                RAG Pipeline
                      │
      ┌───────────────┼────────────────┐
      ▼               ▼                ▼
 PDF Loader     Embedding Engine   Retriever
      │               │                │
      └───────────────┼────────────────┘
                      ▼
                 Prompt Builder
                      │
                      ▼
                LLM Provider
          (OpenRouter / Groq / Gemini)
                      │
                      ▼
             Citation Generator
                      │
                      ▼
              API Response
                      │
                      ▼
              React Interface
```

---

# Layered Architecture

The system is divided into six independent layers.

## 1. Presentation Layer

Responsible for:

- User Interface
- User Interaction
- Rendering
- Navigation
- API Communication

Technology:

- React
- Tailwind CSS
- Vite

---

## 2. API Layer

Responsible for:

- Receiving requests
- Input validation
- Calling services
- Returning responses

Contains:

```
api/
```

Business logic must never exist inside API routes.

---

## 3. Service Layer

Responsible for:

- Business logic
- Workflow orchestration
- Communication with the RAG layer

Contains:

```
services/
```

Services should remain reusable and independent.

---

## 4. RAG Layer

Responsible for the complete Retrieval-Augmented Generation workflow.

Contains:

- PDF Loader
- Text Splitter
- Embeddings
- Vector Store
- Retriever
- Prompt Builder
- LLM Integration
- Metadata
- Pipeline

The RAG layer must remain isolated from API logic.

---

## 5. AI Layer

Responsible for:

- LLM abstraction
- Provider independence
- Future AI agents
- Prompt management

The system should never be tightly coupled to a single provider.

---

## 6. Storage Layer

Responsible for:

- Uploaded documents
- Vector database
- Metadata
- Future cloud storage

---

# Backend Structure

```
backend/
│
├── app/
│   ├── api/
│   ├── core/
│   ├── services/
│   ├── rag/
│   ├── ai/
│   ├── storage/
│   ├── database/
│   ├── auth/
│   ├── agents/
│   ├── models/
│   ├── schemas/
│   ├── prompts/
│   ├── utils/
│   └── main.py
│
├── uploads/
├── vector_store/
├── data/
├── tests/
└── run.py
```

---

# Frontend Structure

```
frontend/
│
├── public/
│
└── src/
    ├── assets/
    ├── components/
    ├── context/
    ├── hooks/
    ├── layouts/
    ├── pages/
    ├── services/
    ├── styles/
    ├── App.jsx
    └── main.jsx
```

---

# RAG Pipeline

The complete document processing workflow is:

```
PDF Upload
      │
      ▼
PDF Parsing
      │
      ▼
Text Extraction
      │
      ▼
Recursive Chunking
      │
      ▼
Metadata Attachment
      │
      ▼
Embedding Generation
      │
      ▼
Vector Storage (FAISS)
      │
      ▼
User Question
      │
      ▼
Semantic Retrieval
      │
      ▼
Prompt Construction
      │
      ▼
LLM
      │
      ▼
Grounded Response
      │
      ▼
Citation Generation
      │
      ▼
Frontend
```

---

# Data Flow

### Upload Flow

```
Frontend

↓

Upload API

↓

Upload Service

↓

PDF Loader

↓

Chunker

↓

Embeddings

↓

FAISS

↓

Metadata Storage
```

---

### Chat Flow

```
Question

↓

Chat API

↓

Chat Service

↓

Retriever

↓

Prompt Builder

↓

LLM

↓

Citation Builder

↓

Frontend
```

---

# Metadata Strategy

Every chunk should contain metadata including:

- Document Name
- Document ID
- Page Number
- Chunk ID
- Section Heading
- Source File

This metadata enables accurate citations and future filtering.

---

# Prompt Strategy

Prompt construction should always include:

- System Prompt
- Retrieved Context
- User Question
- Citation Instructions

The LLM must answer only from retrieved context whenever possible.

---

# Scalability Strategy

The architecture is intentionally designed to support future expansion.

Planned future additions include:

- OCR
- Hybrid Search
- ChromaDB
- Pinecone
- AI Agents
- Authentication
- Database
- Cloud Storage
- Multi-user Workspaces
- Enterprise Analytics

These additions should extend the existing architecture rather than replacing it.

---

# Error Handling

All exceptions should be handled centrally.

API routes should return standardized responses.

Logging should capture:

- Upload failures
- Parsing failures
- Embedding failures
- Retrieval failures
- LLM failures

---

# Security Principles

- Validate uploaded files.
- Never expose API keys.
- Use environment variables.
- Limit upload size.
- Sanitize filenames.
- Prevent directory traversal.
- Prepare for authentication in future phases.

---

# Performance Principles

- Use asynchronous APIs where appropriate.
- Avoid duplicate embeddings.
- Cache reusable resources.
- Minimize unnecessary LLM calls.
- Design for efficient retrieval.

---

# Architecture Decision Records (ADR)

### Why FastAPI?

- High performance
- Native async support
- Excellent dependency injection
- Automatic API documentation

### Why React?

- Component-based architecture
- Large ecosystem
- Excellent developer experience

### Why Tailwind CSS?

- Rapid UI development
- Consistent design system
- Utility-first styling

### Why FAISS?

- Lightweight
- Fast similarity search
- Ideal for local development
- Easy migration path to larger vector databases

### Why Sentence Transformers?

- Strong semantic embeddings
- Open source
- Efficient for document retrieval

### Why Layered Architecture?

- Easier maintenance
- Better testing
- Loose coupling
- Long-term scalability

---

# Future Expansion

The current architecture is designed to support all planned phases without major restructuring.

Future features should be implemented by extending existing modules rather than modifying core architecture.

---

# Guiding Principle

Every architectural decision should prioritize long-term maintainability, modularity, and production-quality engineering over short-term convenience.