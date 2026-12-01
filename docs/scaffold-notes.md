---
title: Local RAG application skeleton
type: scaffold
created: 2026-12-01
status: done
route: one-shot
---

# Local RAG application skeleton

Historical reference for the earlier prototype. The current demo is documented in the [README](../README.md).

## Intent

**Problem:** Establish a portable starting point for a local single-page RAG application.

**Approach:** Separate frontend assets and a Python standard-library backend, with an explicit placeholder search contract and no external runtime dependencies.

## Suggested Review Order

1. [Setup and API contract](../README.md)
2. [HTTP server and validation](../backend/main.py)
3. [Future RAG integration point](../backend/rag.py)
4. [Search form behavior](../frontend/app.js)
5. [Page markup](../frontend/index.html)

## Verification and limits

Dependency installation from the empty requirements file and Python compilation passed. In-process checks passed for asset routes, health, search responses, missing routes, and invalid query inputs. Sandbox restrictions prevented binding a local socket, initializing Git, and accessing GitHub. Remote repository creation and push remain pending.
