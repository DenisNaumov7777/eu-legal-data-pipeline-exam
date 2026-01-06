# EU Legal Data Pipeline ⚖️

**Author:** Denis Naumov  
**Focus:** Data Engineering · Legal Data · Multilingual ETL

---

## Overview

This repository contains a fully implemented **data engineering pipeline** for working with large-scale European Union legal texts.

The system extracts, normalizes, and stores multilingual EU regulations (including **GDPR, AI Act, DMA, and DSA**) from EUR-Lex into a structured SQLite database.  
The resulting dataset is optimized for **search, analytics, and downstream AI applications**, including Retrieval-Augmented Generation (RAG) and Legal AI assistants.

The project reflects a cumulative application of my experience in **Python, SQL, ETL pipelines, Linux, and applied machine learning**, developed over multiple years of structured study and hands-on practice.

---

## Core Engineering Capabilities

- **End-to-End ETL Architecture**
  - **Extract:** Robust parsing of complex and inconsistent EUR-Lex HTML structures
  - **Transform:** Semantic normalization and article-level chunking suitable for LLM context windows
  - **Load:** Idempotent ingestion into SQLite with integrity checks and duplicate prevention

- **Multilingual Legal Data Processing**
  - Native handling of English, German, French, Spanish, and Italian
  - Language-aware metadata stored at record level

- **Relational Data Modeling**
  - Clear schema design with article references, regulation identifiers, source URLs, and language tags
  - Optimized for filtering, keyword search, and traceability

- **Developer-Oriented Tooling**
  - CLI-based keyword search across the entire legal corpus
  - Clean separation between source code, utility scripts, and data storage layers

---

## Project Structure

```text
.
├── data/                   # Local data vault (git-ignored)
│   ├── raw/                # Original EUR-Lex documents
│   └── processed/          # Cleaned and semantically chunked outputs
├── scripts/
│   └── search_test.py      # Command-line search utility
├── src/
│   ├── extract.py          # Data acquisition layer
│   ├── eu_legal_transformer.py  # Transformation and chunking logic
│   └── load_to_sqlite.py   # Database ingestion and integrity handling
├── .gitignore
└── README.md
````

---

## Usage

### Transform Legal Documents

```bash
python src/eu_legal_transformer.py
```

### Load Data into the Database

```bash
python src/load_to_sqlite.py
```

### Query the Legal Corpus

Example: search for the term *privacy* in English documents.

```bash
python scripts/search_test.py --query "privacy" --lang EN
```

---

## Dataset Characteristics

* **4,000+ structured legal text chunks**
* Each record includes:

  * Regulation name
  * Article number
  * Language
  * Source URL
* Full traceability to original EUR-Lex publications
* Designed for reproducibility and analytical reuse

---

## Technical Context

This project consolidates practical experience across:

* Python-based data processing and transformation
* SQL and relational database design
* ETL pipeline construction and validation
* Linux and shell-based workflows
* Applied machine learning and NLP readiness
* Version-controlled, production-style project organization

The implementation prioritizes **clarity, correctness, and extensibility**, reflecting real-world data engineering constraints rather than academic examples.

---

*This repository represents a production-minded approach to legal data engineering, built on a solid foundation of applied Python, SQL, and systems knowledge.*

```

---

