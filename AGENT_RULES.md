# TenderLens AI

# AI Agent Rules

**Version:** 1.0

This document defines the mandatory engineering rules that every AI coding assistant must follow when working on the TenderLens AI project.

These rules apply regardless of the AI model or coding environment.

Examples include:

- Claude Code
- Codex
- Cursor
- Windsurf
- Gemini CLI
- GitHub Copilot
- Future AI coding assistants

---

# Purpose

The objective of these rules is to ensure that every code contribution:

- Preserves architecture.
- Maintains scalability.
- Avoids technical debt.
- Produces production-quality software.
- Keeps the project consistent across all development phases.

---

# Required Reading Order

Before modifying any code, every AI agent must read:

1. PROJECT_CONTEXT.md
2. SYSTEM_ARCHITECTURE.md
3. DEVELOPMENT_ROADMAP.md
4. docs/RAG_DESIGN.md (when working on RAG)
5. AGENT_RULES.md

No implementation should begin without understanding these documents.

---

# Engineering Workflow

Every task should follow this sequence:

Understand the request

↓

Review relevant documentation

↓

Analyze architectural impact

↓

Create an implementation plan

↓

Implement only the requested scope

↓

Validate changes

↓

Update documentation if necessary

Never skip planning.

Never jump directly into implementation.

---

# Scope Control

Only implement what has been explicitly requested.

Do not implement future features.

Do not anticipate future requirements unless specifically instructed.

Avoid feature creep.

---

# Architecture Rules

Always preserve the existing architecture.

Never introduce unnecessary coupling.

Never move files without a valid architectural reason.

Never create duplicate services.

Never bypass the service layer.

Never place business logic inside API routes.

Never place RAG logic inside frontend code.

Every new feature must integrate naturally into the existing architecture.

---

# Code Quality Standards

All code should:

- Be modular.
- Be readable.
- Be maintainable.
- Follow SOLID principles.
- Follow Clean Architecture.
- Prefer composition over duplication.
- Use meaningful names.
- Be easy to test.
- Avoid unnecessary complexity.

---

# Separation of Concerns

Maintain strict separation between:

Frontend

↓

API Layer

↓

Service Layer

↓

RAG Layer

↓

AI Layer

↓

Storage Layer

Responsibilities must never overlap.

---

# Dependency Management

Prefer dependency injection where appropriate.

Avoid global state.

Avoid hardcoded configuration.

Use environment variables.

Keep dependencies minimal.

---

# RAG Rules

Whenever working inside the RAG system:

- Preserve modularity.
- Keep chunking independent.
- Keep embedding generation independent.
- Keep retrieval independent.
- Keep prompt construction independent.
- Keep LLM providers abstracted.

Never tightly couple RAG to a specific model or provider.

---

# Frontend Rules

Frontend should:

- Focus only on presentation.
- Never contain backend business logic.
- Keep components reusable.
- Keep pages lightweight.
- Use services for API communication.

---

# Backend Rules

Backend should:

- Keep API routes thin.
- Delegate work to services.
- Keep services reusable.
- Handle errors centrally.
- Log important operations.

---

# Documentation Rules

Whenever architecture changes:

Update:

- SYSTEM_ARCHITECTURE.md

Whenever roadmap changes:

Update:

- DEVELOPMENT_ROADMAP.md

Whenever engineering rules change:

Update:

- AGENT_RULES.md

Whenever RAG changes:

Update:

- docs/RAG_DESIGN.md

Documentation must remain synchronized with implementation.

---

# Refactoring Rules

Refactor only when:

- It improves maintainability.
- It reduces duplication.
- It preserves behavior.
- It aligns with architecture.

Never refactor unrelated code during another task.

Keep changes focused.

---

# Error Handling

Never ignore exceptions.

Provide meaningful error messages.

Centralize exception handling.

Avoid silent failures.

Log important errors.

---

# Logging

Log important events such as:

- Document upload
- Parsing
- Embedding generation
- Retrieval
- LLM requests
- Summary generation
- Errors

Avoid excessive logging.

---

# Performance Guidelines

Avoid:

- Duplicate embeddings
- Unnecessary LLM calls
- Repeated file processing
- Expensive synchronous operations

Design for scalability.

---

# Security Rules

Never:

- Hardcode API keys
- Commit secrets
- Trust user input
- Skip validation
- Expose sensitive configuration

Always use environment variables.

---

# Testing Rules

Whenever practical:

Test new functionality.

Do not break existing features.

Prefer small, testable components.

---

# AI Collaboration Rules

Before writing code, the AI should ask:

- Is this already implemented?
- Is there an existing service?
- Can this be reused?
- Does this violate architecture?
- Does this belong in another layer?

Prefer extension over modification.

---

# Change Management

Every implementation should remain focused.

One task should solve one problem.

Avoid combining unrelated changes.

Small pull-request style updates are preferred.

---

# Things an AI Agent Must Never Do

Never:

- Rewrite large portions of the project unnecessarily.
- Implement future roadmap items.
- Ignore project documentation.
- Introduce architectural shortcuts.
- Duplicate existing logic.
- Hardcode configuration.
- Modify unrelated files.
- Remove documentation.
- Break backward compatibility without approval.
- Change folder structure without architectural justification.

---

# Definition of Done

A task is complete only when:

- Requested functionality works.
- Architecture remains intact.
- Documentation is updated (if required).
- Error handling is included.
- Logging is appropriate.
- Code is readable.
- No unnecessary files are modified.

---

# Guiding Principle

Every contribution should leave TenderLens AI in a better state than it was before.

The goal is not simply to write code.

The goal is to build a scalable, maintainable, production-quality AI platform through disciplined engineering practices.

When in doubt, choose the solution that best preserves long-term maintainability over short-term convenience.