# AGENTS.md

## Project Overview

This project is a self-hosted AI assistant for businesses.

The core goal is to help employees search company knowledge and get accurate answers from internal documents without sending private company data to external AI providers.

There are two product tiers:

* Cheap version: document upload, document processing, semantic search, and document-based Q&A.
* Expensive version: everything in the cheap version, plus read-only access to approved company databases for analytical/business questions.

The system should prioritize privacy, security, maintainability, and predictable behavior.

---

# Core Principles

## Privacy First

All processing should happen locally whenever possible.

* Local LLMs through Ollama
* Local embeddings
* Local vector database
* Local document storage
* Customer-controlled infrastructure

No company documents, prompts, embeddings, database results, or user conversations should leave the customer's infrastructure unless explicitly configured.

---

## Document-First Product

The first version is mainly a document intelligence system.

Employees should be able to:

* Upload company documents.
* Search across documents they are allowed to access.
* Ask questions in natural language.
* Receive grounded answers based on retrieved document chunks.
* See enough source context to trust the answer.

The assistant should not invent answers when the uploaded documents do not contain enough information.

---

## Optional Database Intelligence

The expensive version supports read-only database connections.

Examples:

* "How much was last month's refund total?"
* "Which customers are eligible for a refund based on usage?"
* "Show refund trends by product."
* "Which accounts had unusually high support volume?"

Database access must be controlled and read-only.

Rules:

* Never write to the customer database.
* Never run destructive SQL.
* Never expose data outside the user's permissions.
* Prefer approved query templates or a controlled query builder.
* If natural-language-to-SQL is used, validate the query before execution.
* Log all database queries and results metadata.

---

## AI Responsibilities

The AI should:

* Understand the user's question.
* Retrieve relevant document chunks.
* Optionally use approved read-only data sources.
* Produce a clear answer grounded in retrieved context.
* Say when the available data is insufficient.

The AI should not:

* Execute arbitrary actions.
* Bypass permissions.
* Guess business rules.
* Modify external systems.
* Run unrestricted SQL.

---

# Architecture

The system has five main layers.

## API Layer

Responsible for:

* Authentication
* Authorization
* REST API
* WebSocket communication
* File uploads

API routes should stay thin. Heavy processing belongs in background jobs or service modules.

---

## Processing Layer

Responsible for asynchronous work.

Examples:

* Extract document text.
* Split documents into chunks.
* Generate embeddings.
* Store vectors.
* Update document processing status.

Document processing must not run inside request handlers.

---

## Retrieval Layer

Responsible for finding relevant information.

Examples:

* Semantic document search.
* Keyword or hybrid search.
* Permission-filtered retrieval.
* Source chunk collection for answer generation.

Every retrieval operation must enforce user permissions.

---

## AI Layer

Responsible for:

* Prompt construction
* Calling Ollama
* Generating answers
* Formatting source-grounded responses
* Refusing unsupported answers when context is insufficient

Start with direct Ollama integration. Do not add LangChain or LangGraph unless orchestration becomes complex enough to justify it.

---

## Data Layer

Responsible for:

* PostgreSQL application data
* Vector database
* Local file storage
* Optional read-only customer database connections

The LLM should never bypass this layer.

---

# Document Processing

Document ingestion runs asynchronously.

Pipeline:

1. Upload file.
2. Store original document locally.
3. Create document row with `pending` status.
4. Queue processing job.
5. Extract text.
6. Split text into chunks.
7. Generate embeddings.
8. Store vectors and chunk metadata.
9. Mark document as `ready`.

Failed processing should mark the document as `failed` with enough error information for debugging.

---

# Database Rules

PostgreSQL stores:

* Users
* Roles
* Permissions
* Documents
* Document chunks metadata
* Conversations
* Audit logs
* Optional customer database connection metadata

Vector database stores:

* Embeddings
* Chunk text or chunk references
* Document IDs
* Permission/filter metadata

Customer databases, in the expensive version, are accessed read-only and should not be treated as application-owned data.

---

# Permissions

Every operation must verify permissions.

Examples:

* Can upload documents
* Can read own documents
* Can read department documents
* Can read all documents
* Can ask document questions
* Can access finance data
* Can query approved company database
* Can read audit logs
* Can manage users and roles

Permission checks belong in backend code, not prompts.

---

# Audit Logging

Important actions must be logged.

Examples:

* User login
* Document uploaded
* Document processed
* Document search performed
* AI answer generated
* Read-only database query executed
* Permission denied
* Admin role or permission changed

Audit logs should never be optional for enterprise deployments.

---

# Security Rules

The system should always prefer safety over convenience.

Rules:

* Never execute shell commands from AI output.
* Never expose documents outside user permissions.
* Never run unrestricted SQL.
* Never allow write access to customer databases.
* Never trust prompts as security boundaries.
* Never use external AI providers unless explicitly configured by the customer.

---

# Current Implementation Direction

Use:

* FastAPI for the API.
* SQLAlchemy and Alembic for application database models and migrations.
* Celery with RabbitMQ for background processing.
* Ollama directly for local LLM and embedding calls.
* A local vector database for document search.

Avoid adding agent frameworks until the product needs multi-step orchestration beyond document Q&A and controlled read-only data retrieval.
