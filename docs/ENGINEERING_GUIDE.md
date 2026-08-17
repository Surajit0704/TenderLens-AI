# TenderLens AI

# Engineering Guide

**Version:** 1.0

This document defines the engineering standards, coding conventions, and development practices for TenderLens AI.

It serves as the day-to-day coding handbook for both human developers and AI coding assistants.

---

# Purpose

The objectives of this guide are to:

- Maintain a consistent codebase.
- Improve readability and maintainability.
- Reduce technical debt.
- Encourage production-quality engineering.
- Standardize development across all project phases.

This guide complements:

- PROJECT_CONTEXT.md
- SYSTEM_ARCHITECTURE.md
- DEVELOPMENT_ROADMAP.md
- AGENT_RULES.md

---

# Engineering Philosophy

Every piece of code should be:

- Simple
- Readable
- Modular
- Reusable
- Well documented
- Easy to test
- Easy to extend

Always prioritize long-term maintainability over short-term convenience.

---

# General Coding Standards

- Follow PEP 8 for Python.
- Use meaningful variable and function names.
- Prefer explicit code over clever code.
- Keep functions focused on a single responsibility.
- Avoid unnecessary nesting.
- Avoid duplicated logic.
- Prefer composition over inheritance unless inheritance is clearly beneficial.

---

# Python Standards

## Type Hints

Use type hints for all public functions and methods.

Example:

```python
def generate_summary(document: str) -> str:
    ...
```

---

## Docstrings

Every public class and function should include a concise docstring.

Example:

```python
def split_document(text: str):
    """
    Split extracted document text into semantic chunks.
    """
```

---

## Naming Conventions

Classes

```python
ChatService
VectorStore
DocumentProcessor
```

Functions

```python
load_pdf()
generate_embeddings()
retrieve_chunks()
```

Variables

```python
document_text
retrieved_chunks
embedding_model
```

Constants

```python
MAX_UPLOAD_SIZE
DEFAULT_CHUNK_SIZE
```

Files

```text
chat_service.py
upload_service.py
vector_store.py
```

---

# Backend Standards

API routes should only:

- Validate requests.
- Call services.
- Return responses.

Business logic belongs in the service layer.

---

# Frontend Standards

Components should be:

- Small
- Reusable
- Focused on one responsibility

Avoid embedding business logic inside UI components.

Use dedicated service modules for API communication.

---

# API Standards

## Success Response

```json
{
  "success": true,
  "message": "Request completed successfully.",
  "data": {}
}
```

---

## Error Response

```json
{
  "success": false,
  "message": "Validation failed.",
  "error": {}
}
```

---

Use appropriate HTTP status codes.

Examples:

- 200 OK
- 201 Created
- 400 Bad Request
- 401 Unauthorized
- 404 Not Found
- 422 Validation Error
- 500 Internal Server Error

---

# Logging Standards

Log important events only.

Examples:

- Document uploaded
- PDF parsed
- Embeddings created
- Retrieval completed
- LLM response generated
- Summary generated
- Unexpected errors

Avoid excessive or redundant logging.

---

# Error Handling

- Handle exceptions centrally whenever possible.
- Return clear, user-friendly error messages.
- Log detailed technical information for debugging.
- Never suppress exceptions silently.

---

# Configuration Standards

- Store configuration in environment variables.
- Do not hardcode secrets.
- Use a central configuration module.
- Keep environment-specific settings separate.

---

# File Organization

Maximum recommended file size:

- 300–500 lines

If a file grows significantly beyond this, consider refactoring it into smaller modules.

---

# Function Guidelines

Recommended maximum function length:

- 30–50 lines

Large functions should be broken into smaller, reusable functions.

---

# Class Guidelines

Classes should have a single, well-defined responsibility.

Avoid creating "god classes" that manage unrelated functionality.

---

# Documentation Standards

Update documentation whenever:

- Architecture changes.
- Public APIs change.
- New features are introduced.
- Development workflow changes.

Documentation should remain synchronized with implementation.

---

# Git Workflow

## Branch Naming

Examples:

```
feature/pdf-upload
feature/rag-retrieval
bugfix/vector-search
refactor/chat-service
docs/update-roadmap
```

---

## Commit Messages

Follow a consistent format.

Examples:

```
feat: add PDF upload endpoint
fix: resolve embedding generation bug
refactor: simplify chat service
docs: update RAG architecture
test: add retrieval unit tests
```

---

# Code Review Checklist

Before merging any change, verify:

- The code follows project architecture.
- No unrelated files were modified.
- Naming conventions are followed.
- Error handling is present.
- Logging is appropriate.
- Documentation has been updated if needed.
- The implementation is modular and maintainable.

---

# Testing Guidelines

Whenever practical:

- Add unit tests for new logic.
- Test edge cases.
- Validate API responses.
- Ensure existing functionality continues to work.

---

# Performance Guidelines

Prefer:

- Asynchronous operations where appropriate.
- Reusing computed results.
- Efficient data structures.
- Minimizing repeated LLM calls.
- Avoiding duplicate embeddings.

Optimize only after correctness and clarity are established.

---

# Security Guidelines

Always:

- Validate user input.
- Restrict uploaded file types.
- Limit upload size.
- Sanitize filenames.
- Protect API keys.
- Use environment variables for secrets.

Never expose sensitive information in logs or responses.

---

# AI-Assisted Development

When working with AI coding assistants:

- Keep prompts focused on a single milestone or task.
- Request architectural review before implementation.
- Review generated code before merging.
- Ensure AI-generated changes comply with AGENT_RULES.md.

---

# Definition of High-Quality Code

Code is considered production-ready when it is:

- Correct
- Readable
- Modular
- Maintainable
- Documented
- Testable
- Secure
- Consistent with the project architecture

---

# Guiding Principle

Every contribution should improve the overall quality of TenderLens AI.

Write code that your future self—and your teammates—can understand, maintain, and confidently build upon.