## Hi, I'm Namrata Roy

Software engineer with 4+ years of production experience (Angular, Node.js, Python) on fintech and logistics platforms at 1.4M+ and 1.8M+ users, plus a Master of Data Science from the University of Guelph. These days I build AI applications that run behind real APIs: local LLMs, RAG and agents, shipped with Docker and CI/CD.

Open to Software Engineer and AI/ML Engineer roles anywhere in Canada.

### Featured: Lens

Ask questions about your own documents, or get a code file reviewed, fully on your own machine with Ollama. Nothing is sent to the cloud.

- Adding a small local LLM reviewer (qwen2.5-coder 7B) to the linters raised planted-bug detection from **9 to 15 of 23**, and the OWASP Benchmark score from **0% to 20%** (200-file sample), with no false alarms on clean files.
- One `POST /review` endpoint runs ESLint, Ruff, PMD and a secret scan in parallel across Python, JavaScript, TypeScript and Java, then merges and ranks the findings, each with why it matters.
- Approved releases reach a self-updating Linux server in about **31 seconds** through GitHub Actions, with automatic rollback and Prometheus/Grafana monitoring.

```mermaid
flowchart LR
    U([Browser]) --> L["Lens<br/>Angular 22 + nginx"]
    L -- "/api" --> C["llm-chatbot<br/>Flask RAG"]
    C --> O[("Ollama<br/>llama3.2 · qwen2.5-coder:7b<br/>nomic-embed-text")]
    C --> V[("Chroma<br/>vector store")]
    C -- "code files" --> R["code-review-backend<br/>Node.js · TypeScript"]
    R --> A["ESLint · Ruff · PMD<br/>secret scan"]
    R -. "optional AI reviewer" .-> O
```

Lens is the only exposed service; Flask and Node talk to each other behind it inside Docker.

| Repo | What it is | Stack |
|---|---|---|
| [chatbot-frontend](https://github.com/Rnamrata/chatbot-frontend) | Lens, the web app | Angular 22, TypeScript, nginx, Docker |
| [llm-chatbot](https://github.com/Rnamrata/llm-chatbot) | Document Q&A over PDFs, web pages and YouTube (Whisper) | Python, Flask, LangChain, ChromaDB, Ollama |
| [code-review-backend](https://github.com/Rnamrata/code-review-backend) | Stateless review API with an OpenAPI 3.1 contract | Node.js, Express, TypeScript, Prometheus |

### Other projects

- [ai-search-agent](https://github.com/Rnamrata/ai-search-agent): turns one question into a cited answer from live web sources (LangGraph, GPT-4, BrightData).
- [online-payment-fraud-analysis](https://github.com/Rnamrata/online-payment-fraud-analysis): Bayesian-tuned Gradient Boosting averaged 0.997 across accuracy, precision, recall, F1 and ROC AUC on 24.6K test transactions.
- [low-light-image-processing-transformer](https://github.com/Rnamrata/low-light-image-processing-transformer): extended HVI-CIDNet with an added module; PSNR 24.54 dB, SSIM 0.863, FID 31.07 on the LOL dataset.

### Research

First author, [User-centric Activity Recognition and Prediction Model using Machine Learning Algorithms](https://doi.org/10.14569/IJACSA.2021.0121265), IJACSA Vol. 12 No. 12, 2021 (Scopus Q3).

### Find me

[Portfolio](https://portfolio-rnamrata.vercel.app) · [LinkedIn](https://www.linkedin.com/in/roy-namrata/) · [Google Scholar](https://scholar.google.ca/citations?hl=en&user=YDjZEmcAAAAJ) · [Kaggle](https://www.kaggle.com/rnam25) · roy.namrata.cse@gmail.com
