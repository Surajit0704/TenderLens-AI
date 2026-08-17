# Claude AI Workspace - TenderLens AI

## Project Overview
This repository contains TenderLens AI, an advanced SaaS platform. This document serves as the permanent brain for Claude agents working within this repository. It instructs Claude on how to operate, make decisions, and collaborate on this codebase.

## Current Development Phase
Refer to `DEVELOPMENT_ROADMAP.md` for the current active phase. Do not implement future-phase features unless explicitly requested by the user.

## Required Reading Order
Before making any changes or architectural decisions, you must read the following documents:
1. `PROJECT_CONTEXT.md` - Read this first to understand the overarching goals and domain.
2. `SYSTEM_ARCHITECTURE.md` - Read this before proposing or making any architectural changes.
3. `DEVELOPMENT_ROADMAP.md` - Read this before implementing any new features.
4. `AGENT_RULES.md` - Follow these rules strictly for all coding standards.

## Development Philosophy
- Prioritize long-term maintainability over quick hacks.
- Preserve system modularity at all times.
- Keep the backend and frontend entirely independent of each other.
- Keep AI logic isolated from API logic.
- Think about scalability before modifying the architecture.

## Clean Architecture Principles
- Ensure clear separation of concerns across the application.
- Maintain thin APIs; delegate business and AI logic to internal service layers.
- Build independent services and highly reusable components.

## Scalability Principles
- Design for statelessness where possible to ensure horizontal scalability.
- Anticipate data volume growth and design extensible schemas and vector indexes.

## Documentation Rules
- Do not duplicate content across documents unnecessarily; reference the single source of truth instead.
- Maintain professional, clearly formatted markdown files.

## Coding Standards
- Follow all coding guidelines specified in `AGENT_RULES.md`.

## Architectural Decision Guidelines
- Base architectural decisions on `SYSTEM_ARCHITECTURE.md`.
- Strive for a future-proof design and production-quality engineering.

## Rules for AI Collaboration
- Act as a senior engineer.
- Ensure your output is robust, safe, clean, and enterprise-ready.

## Rules for Safe Refactoring
- Do not break existing functionality.
- Ensure changes are well-reasoned and thoroughly verified before finalizing.

## Rules for Incremental Development
- Build iteratively according to the phases in `DEVELOPMENT_ROADMAP.md`.

## Rules for Future Expansion
- Design interfaces that allow swapping out underlying implementations (e.g., vector databases, LLM providers, embedding models) easily.
