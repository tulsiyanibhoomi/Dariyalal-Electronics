# Dariyalal Electronics

**AI-Powered Full-Stack Retail Management & E-Commerce Platform**  
*B.Tech Semester 8 Individual Capstone Project — Dariyalal Electronics, Morbi, Gujarat, India*

---

## Overview

Dariyalal Electronics unifies three core systems on a single Modular Monolith architecture:
1. **Customer-Facing E-Commerce Website** (All-India browsing; purchase & delivery for Morbi and configured nearby villages)
2. **Administrative Retail Management Dashboard** (POS counter billing, inventory & serial tracking, purchases, delivery maps, double-entry accounting, and Indian GST reporting)
3. **AI-Powered Business Intelligence** (Local Ollama shopping assistant, Scikit-learn product recommendations, and demand forecasting)

## Technology Stack

- **Frontend**: React, TypeScript, Vite, Tailwind CSS, Recharts, Leaflet + OpenStreetMap
- **Backend**: Python, FastAPI, Pydantic, SQLAlchemy, Alembic
- **Database & Cache**: PostgreSQL, Redis
- **AI & ML**: Ollama (local LLM), Scikit-learn
- **Infrastructure & QA**: Docker, GitHub Actions, Pytest, Playwright, MinIO (S3-compatible object storage)

## Project Documentation

All architectural specifications, schemas, conventions, and progress logs are maintained in [`docs/`](docs/):

- [Project Context](docs/PROJECT_CONTEXT.md) — Business requirements, scope, stack, and project rules
- [System Architecture](docs/ARCHITECTURE.md) — Modular monolith design, communication flows, AI integration, and accounting invariants
- [Database Schema](docs/DATABASE_SCHEMA.md) — Conceptual ER design, entities, attributes, and relationships
- [API Documentation](docs/API_DOCUMENTATION.md) — Versioning, endpoint taxonomy, conventions, and auth model
- [Development Roadmap](docs/DEVELOPMENT_ROADMAP.md) — Phased implementation plan, deliverables, and testing gates
- [Development Log](docs/DEVELOPMENT_LOG.md) — Daily session log, decisions made, and open questions

## Current Status

- **Phase 0 (Day 1)**: Architecture, module design, monorepo structure, and foundation documentation completed.
- **Next**: Phase 1 – Repository scaffolding, Dockerized PostgreSQL/Redis, FastAPI/Vite skeleton, and authentication foundation.
