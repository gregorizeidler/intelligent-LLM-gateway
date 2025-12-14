# 🚀 Intelligent LLM Gateway

<div align="center">

![Version](https://img.shields.io/badge/version-1.0.0-blue.svg)
![Python](https://img.shields.io/badge/python-3.9+-green.svg)
![License](https://img.shields.io/badge/license-MIT-orange.svg)
![Status](https://img.shields.io/badge/status-production-brightgreen.svg)

**An enterprise-grade intelligent routing gateway that automatically selects the optimal LLM model based on prompt complexity analysis**

*Balance cost efficiency with performance • Route intelligently • Scale effortlessly*

[Features](#-key-features) • [Architecture](#-system-architecture) • [Quick Start](#-quick-start) • [Examples](#-practical-examples) • [API Docs](#-api-documentation)

</div>

---

## 📊 System Overview

<div align="center">

<img src="architecture-diagram.png" alt="System Architecture">

*Enterprise Architecture Diagram*

</div>

<div align="center">

<img src="system-overview.png" alt="System Overview">

*Complete System Overview*

</div>

<div align="center">

<img src="request-flow-diagram.png" alt="Request Flow Diagram">

*Complete Request Flow*

</div>

---

## 📋 Table of Contents

- [Overview](#-overview)
- [Key Features](#-key-features)
- [System Architecture](#-system-architecture)
- [Request Flow](#-complete-request-flow)
- [Complexity Analysis](#-complexity-analysis)
- [Intelligent Routing](#-intelligent-routing-system)
- [Semantic Caching](#-semantic-caching)
- [Shadow Testing](#-shadow-testing)
- [Circuit Breaker](#-circuit-breaker-and-fallback)
- [Quick Start](#-quick-start)
- [Practical Examples](#-practical-examples)
- [API Documentation](#-api-documentation)
- [Monitoring](#-monitoring-and-analytics)

---

## 🎯 Overview

The **Intelligent LLM Gateway** is an advanced routing system that analyzes the complexity of each prompt and automatically selects the most appropriate LLM model, balancing **cost**, **performance**, and **quality**.

### The Problem It Solves

Companies spend thousands of dollars using GPT-4 for **everything**, when 80% of queries could be solved by models that are 10x cheaper. This gateway solves that automatically.

### The Solution

```mermaid
graph TB
    A[Client sends Prompt] --> B{Complexity Analysis}
    B -->|Score < 0.3| C[Simple Models<br/>💰 $0.00008/1K tokens]
    B -->|Score 0.3-0.7| D[Medium Models<br/>💰 $0.0015/1K tokens]
    B -->|Score > 0.7| E[Complex Models<br/>💰 $0.01/1K tokens]
    
    C --> F[Fast Response<br/>⚡ < 500ms]
    D --> G[Balanced Response<br/>⚡ < 2s]
    E --> H[Quality Response<br/>⚡ < 3s]
    
    F --> I[Savings: 90%+]
    G --> I
    H --> I
    
    style A fill:#4A90E2,stroke:#2E5C8A,color:#fff
    style B fill:#F5A623,stroke:#D68910,color:#fff
    style C fill:#7ED321,stroke:#5BA317,color:#fff
    style D fill:#F8E71C,stroke:#D4C017,color:#000
    style E fill:#BD10E0,stroke:#9012FE,color:#fff
    style I fill:#50E3C2,stroke:#2ECC71,color:#000
```

---

## ✨ Key Features

### 1. 🧠 Intelligent Complexity Analysis
- **Two-Layer System**: Ultra-fast heuristics + ML classification
- **Latency**: < 100ms (typically 30-50ms)
- **Accuracy**: Distinguishes between simple chat, factual questions, code, and complex reasoning

### 2. 🌐 Comprehensive Model Support
Supports **ALL** major LLM providers:

| Provider | Supported Models | Complexity |
|----------|------------------|------------|
| **OpenAI** | GPT-4o, GPT-4o-mini, GPT-4-turbo, GPT-3.5-turbo | ✅ All |
| **Anthropic** | Claude 3.5 Sonnet, Claude 3 Opus, Claude 3 Sonnet, Claude 3 Haiku | ✅ All |
| **Google** | Gemini Ultra, Gemini Pro, Gemini Flash | ✅ All |
| **Cohere** | Command R+, Command, Command Light | ✅ All |
| **Groq** | Llama 3.1 (70B, 8B), Mixtral 8x7B | ✅ All |
| **Mistral** | Mistral Large, Mistral Medium | ✅ All |
| **Together** | Llama 3 70B, Mixtral | ✅ All |
| **Perplexity** | Sonar Large, Sonar Small | ✅ All |
| **Fireworks** | Llama v3 70B, Mixtral | ✅ All |
| **Azure OpenAI** | GPT-4o, GPT-4-turbo (via Azure) | ✅ All |
| **AWS Bedrock** | Claude 3.5 Sonnet, Llama (via Bedrock) | ✅ All |
| **DeepSeek** | DeepSeek Chat, DeepSeek Coder | ✅ All |
| **Ollama** | Llama, Mistral, Mixtral (local) | ✅ All |

### 3. 💾 Semantic Caching with Adaptive TTL
- **Redis + Qdrant**: Fast storage + vector search
- **Zero Cost**: Identical or semantically similar queries return cached results
- **Adaptive TTL**: Different cache durations by query type (factual=24h, creative=1h)
- **Latency**: < 10ms for cache hits

### 4. 🛡️ Security & Safety
- **Prompt Injection Detection**: Blocks malicious injection attempts
- **Input Sanitization**: Automatic cleaning of suspicious patterns
- **Rate Limiting**: Per-API-key request limits
- **Authentication**: API key management system

### 5. 🧪 Shadow Testing with Real Comparison
- **A/B Evaluation**: Automatically compares model performance
- **Quality Comparison**: Semantic similarity and quality scoring
- **Non-Blocking**: Runs asynchronously without affecting users
- **Database Storage**: All comparisons persisted for analysis
- **Data-Driven Optimization**: Generates metrics to prove effectiveness

### 5. 🔄 Circuit Breaker & Fallback
- **Automatic Failover**: If primary model fails, tries fallbacks automatically
- **Resilience**: System continues operating even with providers offline
- **Retry Logic**: Exponential backoff for transient failures

### 6. 📊 Cost Tracking & Forecasting
- **Real-Time Monitoring**: Tracks spending across all providers
- **Savings Calculation**: Compares actual costs vs. "all GPT-4" scenario
- **Cost Forecasting**: ML-based predictions for future spending
- **Anomaly Detection**: Identifies unusual cost patterns
- **Dashboard**: Real-time web UI + `/v1/stats` endpoint

### 7. 🛡️ Security & Safety
- **Prompt Injection Detection**: Blocks malicious injection attempts
- **Input Sanitization**: Automatic cleaning of suspicious patterns
- **Rate Limiting**: Per-API-key request limits
- **Authentication**: API key management system

### 8. 🏆 Multi-Model Ensemble
- **Voting System**: Multiple models vote on best response
- **Quality Comparison**: Automatic selection of highest quality answer
- **Consensus Scoring**: Combines responses for critical queries

### 9. 🔄 Workflow Orchestration
- **Multi-Step Workflows**: Chain multiple LLM calls intelligently
- **Conditional Logic**: Route based on intermediate results
- **Parallel Processing**: Execute steps concurrently when possible

### 10. 📦 Batch Processing
- **Bulk Operations**: Process multiple requests efficiently
- **Parallel Execution**: Configurable concurrency limits
- **Cost Optimization**: Optimized for batch workloads

### 11. ✨ Response Post-Processing
- **Format Conversion**: Markdown, HTML, JSON formatting
- **Entity Extraction**: Automatic extraction of names, dates, URLs
- **Summarization**: Create summaries of long responses
- **Code Formatting**: Automatic code block formatting

### 12. 🔔 Webhook Notifications
- **Real-Time Alerts**: Budget thresholds, performance issues
- **Event-Driven**: Configurable webhooks for any event
- **Integration Ready**: Works with Slack, Discord, custom endpoints

### 13. 📊 Real-Time Dashboard
- **Web UI**: Beautiful, responsive dashboard
- **Live Metrics**: Real-time updates every 5 seconds
- **Visualizations**: Charts for costs, requests, performance
- **Request History**: Recent requests table with full details

### 14. 🎓 Adaptive Routing
- **Learning System**: Improves routing based on historical performance
- **Performance Tracking**: Monitors model success rates
- **Auto-Optimization**: Automatically adjusts model selection

### 15. ⏱️ Smart Caching
- **Adaptive TTL**: Different cache durations by query type
- **Factual Queries**: 24-hour cache
- **Creative Queries**: 1-hour cache
- **Time-Sensitive**: No cache for real-time data

### 16. 🏢 Multi-Tenancy & Tenant Policies
- **Tenant Management**: Complete multi-tenant system
- **Policy-Based Access**: Rate limits, model access, cost policies per tenant
- **Tier System**: Free, Basic, Pro, Enterprise tiers
- **Feature Gating**: Control ensemble, workflows, and advanced features per tenant

### 17. 📡 Event Bus & Async Processing
- **Event-Driven Architecture**: Kafka, RabbitMQ, Redis, or Memory backend
- **Real-Time Events**: Request completion, failures, cost alerts, security events
- **Event History**: Queryable event log for debugging and analytics
- **Webhook Integration**: Automatic webhook triggers from events

### 18. 💾 Enterprise Data Storage
- **PostgreSQL Support**: Production-ready relational database
- **SQLite Fallback**: Development and testing
- **S3 Archiving**: Automatic log and data archiving to S3
- **Data Retention**: Configurable retention policies

---

## 🏗️ System Architecture

### Overall Architecture

```mermaid
graph TB
    subgraph "Client"
        A[Client/App]
    end
    
    subgraph "Intelligent LLM Gateway"
        B[FastAPI Gateway<br/>Port 8000]
        
        subgraph "Cache Layer"
            C[Semantic Cache<br/>Redis + Qdrant]
        end
        
        subgraph "Analysis Layer"
            D[Complexity Analyzer<br/>Heuristics + ML]
        end
        
        subgraph "Routing Layer"
            E[Intelligent Router<br/>Score-based Routing]
        end
        
        subgraph "Monitoring Layer"
            F[Cost Tracker]
            G[Shadow Tester]
            H[Circuit Breaker]
        end
    end
    
    subgraph "LLM Providers"
        I[OpenAI<br/>GPT-4o, GPT-4o-mini]
        J[Anthropic<br/>Claude 3.5 Sonnet]
        K[Google<br/>Gemini Pro]
        L[Groq<br/>Llama 3.1]
        M[Ollama<br/>Local Models]
        N[Cohere<br/>Command R+]
        O[Mistral<br/>Mistral Large]
        P[Together<br/>Llama 3 70B]
        Q[Perplexity<br/>Sonar]
        R[Fireworks<br/>Llama v3]
        S[Azure OpenAI<br/>GPT-4o]
        T[AWS Bedrock<br/>Claude]
        U[DeepSeek<br/>Chat & Coder]
    end
    
    A -->|HTTP POST| B
    B -->|Check Cache| C
    C -->|Cache Miss| D
    D -->|Complexity Score| E
    E -->|Route Decision| H
    H -->|Select Provider| I
    H -->|Select Provider| J
    H -->|Select Provider| K
    H -->|Select Provider| L
    H -->|Select Provider| M
    H -->|Select Provider| N
    H -->|Select Provider| O
    H -->|Select Provider| P
    H -->|Select Provider| Q
    H -->|Select Provider| R
    H -->|Select Provider| S
    H -->|Select Provider| T
    H -->|Select Provider| U
    
    I -->|Response| B
    J -->|Response| B
    K -->|Response| B
    L -->|Response| B
    M -->|Response| B
    N -->|Response| B
    O -->|Response| B
    P -->|Response| B
    Q -->|Response| B
    R -->|Response| B
    S -->|Response| B
    T -->|Response| B
    U -->|Response| B
    
    B -->|Track| F
    B -->|Test| G
    B -->|Response| A
    
    style A fill:#4A90E2,stroke:#2E5C8A,color:#fff
    style B fill:#F5A623,stroke:#D68910,color:#fff
    style C fill:#7ED321,stroke:#5BA317,color:#fff
    style D fill:#BD10E0,stroke:#9012FE,color:#fff
    style E fill:#50E3C2,stroke:#2ECC71,color:#000
    style F fill:#FF6B6B,stroke:#EE5A6F,color:#fff
    style G fill:#4ECDC4,stroke:#45B7B8,color:#fff
    style H fill:#FFE66D,stroke:#FFD93D,color:#000
```

### Core Components

```mermaid
graph LR
    subgraph "Core Components"
        A[main.py<br/>FastAPI App]
        B[router.py<br/>Routing Logic]
        C[complexity_analyzer.py<br/>ML Analysis]
        D[providers.py<br/>LLM Clients]
    end
    
    subgraph "Advanced Features"
        E[cache.py<br/>Semantic Cache]
        F[shadow_testing.py<br/>A/B Testing]
        G[cost_tracker.py<br/>Analytics]
        E2[ensemble.py<br/>Multi-Model Voting]
        E3[workflow.py<br/>Orchestration]
        E4[post_processor.py<br/>Response Processing]
        E5[batch_processor.py<br/>Batch Processing]
        E6[injection_detector.py<br/>Security]
        E7[webhooks.py<br/>Notifications]
        E8[cost_forecaster.py<br/>ML Forecasting]
    end
    
    subgraph "Infrastructure"
        H[Redis<br/>Metadata Cache]
        I[Qdrant<br/>Vector DB]
    end
    
    A --> B
    B --> C
    B --> D
    A --> E
    A --> F
    A --> G
    A --> E2
    A --> E3
    A --> E4
    A --> E5
    A --> E6
    A --> E7
    A --> E8
    A --> E9
    A --> E10
    A --> E11
    E --> H
    E --> I
    E9 --> DB[(PostgreSQL<br/>or SQLite)]
    E11 --> S3[S3 Storage<br/>Archives]
    
    style A fill:#FF6B6B,stroke:#EE5A6F,color:#fff
    style B fill:#4ECDC4,stroke:#45B7B8,color:#fff
    style C fill:#95E1D3,stroke:#7BC4A4,color:#000
    style D fill:#F38181,stroke:#E85A4F,color:#fff
    style E fill:#AA96DA,stroke:#8B7EC8,color:#fff
    style F fill:#FCBAD3,stroke:#F8A5C2,color:#000
    style G fill:#FFFFD2,stroke:#F7DC6F,color:#000
```

---

## 🔄 Complete Request Flow

### Detailed Flowchart

```mermaid
sequenceDiagram
    participant C as Client
    participant G as Gateway
    participant ID as Injection Detector
    participant SC as Semantic Cache
    participant CA as Complexity Analyzer
    participant AR as Adaptive Router
    participant R as Router
    participant CB as Circuit Breaker
    participant P as Provider
    participant QS as Quality Scorer
    participant PP as Post Processor
    participant CT as Cost Tracker
    participant ST as Shadow Tester
    participant WH as Webhooks
    
    C->>G: POST /v1/chat/completions<br/>{query: "..."}
    
    Note over G: Step 0: Security Check
    G->>ID: Detect injection attempts
    alt Injection Detected
        ID-->>G: Block request
        G-->>C: Error 400
    else Safe
        ID-->>G: Sanitized prompt
        
        Note over G: Step 1: Cache Check
        G->>SC: Check cache (adaptive TTL)
        alt Cache Hit
            SC-->>G: Return cached response
            G-->>C: Response (cached)
        else Cache Miss
            Note over G: Step 2: Complexity Analysis
            G->>CA: Analyze prompt complexity
            CA->>CA: Heuristic Layer (< 1ms)
            CA->>CA: ML Classification (~50ms)
            CA-->>G: Complexity Score + Level
            
            Note over G: Step 3: Adaptive Routing
            G->>AR: Check historical performance
            AR-->>G: Recommended model (if available)
            G->>R: Route based on complexity/adaptive
            R->>R: Select model + provider
            R->>R: Get fallback options
            R-->>G: RouterDecision
            
            Note over G: Step 4: Provider Selection
            G->>CB: Check circuit breaker
            alt Circuit Open
                CB-->>G: Provider available
                G->>P: Generate response (with retry)
                alt Success
                    P-->>G: LLM Response
                    
                    Note over G: Step 5: Quality Check
                    G->>QS: Score response quality
                    QS-->>G: Quality score
                    alt Low Quality
                        G->>P: Retry with better model
                        P-->>G: Better Response
                    end
                    
                    Note over G: Step 6: Post-Processing
                    G->>PP: Apply transformations
                    PP-->>G: Processed response
                    
                    G->>SC: Cache response (adaptive TTL)
                    G->>CT: Track costs
                    G->>ST: Shadow test (async)
                    G->>WH: Trigger webhooks (if needed)
                    G-->>C: Final Response + Metadata
                else Failure
                    P-->>G: Error
                    G->>R: Try fallback model
                    R->>P: Generate (fallback)
                    P-->>G: LLM Response
                    G-->>C: Response (fallback)
                end
            else Circuit Closed
                CB-->>G: Provider unavailable
                G->>R: Use fallback provider
                R->>P: Generate (fallback)
                P-->>G: LLM Response
                G-->>C: Response (fallback)
            end
        end
    end
```

### Simplified Visual Flow

```mermaid
flowchart TD
    Start([Client sends Prompt]) --> Security{Injection Check}
    
    Security -->|Detected| Block[Block Request<br/>🛡️ Security]
    Security -->|Safe| Sanitize[Sanitize Input]
    
    Sanitize --> Cache{Cache Hit?<br/>Adaptive TTL}
    
    Cache -->|Yes| CacheHit[Return Cache<br/>⚡ < 10ms<br/>💰 $0.00]
    Cache -->|No| Analyze[Complexity Analysis<br/>🧠 Heuristics + ML<br/>⏱️ ~50ms]
    
    Analyze --> Adaptive{Adaptive Router?}
    Adaptive -->|Has Data| AdaptiveRoute[Use Learned Model]
    Adaptive -->|No Data| StandardRoute[Use Standard Router]
    
    AdaptiveRoute --> Score{Score Calculated}
    StandardRoute --> Score
    
    Score -->|Score < 0.3| Simple[Simple Model<br/>💰 $0.00008/1K<br/>⚡ < 500ms]
    Score -->|Score 0.3-0.7| Medium[Medium Model<br/>💰 $0.0015/1K<br/>⚡ < 2s]
    Score -->|Score > 0.7| Complex[Complex Model<br/>💰 $0.01/1K<br/>⚡ < 3s]
    
    Simple --> CheckCB{Circuit Breaker?}
    Medium --> CheckCB
    Complex --> CheckCB
    
    CheckCB -->|Open| Generate[Generate Response<br/>with Retry Logic]
    CheckCB -->|Closed| Fallback[Try Fallback]
    
    Fallback --> Generate
    Generate --> Quality{Quality Check}
    
    Quality -->|Low| RetryBetter[Retry Better Model]
    Quality -->|Good| PostProcess{Post-Process?}
    
    RetryBetter --> PostProcess
    
    PostProcess -->|Yes| Process[Format/Extract/Transform]
    PostProcess -->|No| CacheStore
    
    Process --> CacheStore[Store in Cache<br/>Adaptive TTL<br/>💾 Save to DB<br/>📊 Track Costs<br/>☁️ Archive to S3<br/>🧪 Shadow Test<br/>📡 Publish Events<br/>🔔 Webhooks]
    
    Generate --> Success{Success?}
    Success -->|No| RetryFallback[Try Next Fallback]
    RetryFallback --> Generate
    
    CacheStore --> Response[Return Response<br/>+ Metadata]
    CacheHit --> Response
    
    Response --> End([End])
    
    style Tenant fill:#AA96DA,stroke:#8B7EC8,color:#fff
    style RateLimit fill:#FF6B6B,stroke:#EE5A6F,color:#fff
    style CacheStore fill:#50E3C2,stroke:#2ECC71,color:#000
    
    style Start fill:#4A90E2,stroke:#2E5C8A,color:#fff
    style Security fill:#FF6B6B,stroke:#EE5A6F,color:#fff
    style Cache fill:#F5A623,stroke:#D68910,color:#fff
    style Analyze fill:#BD10E0,stroke:#9012FE,color:#fff
    style Adaptive fill:#50E3C2,stroke:#2ECC71,color:#000
    style Simple fill:#7ED321,stroke:#5BA317,color:#fff
    style Medium fill:#F8E71C,stroke:#D4C017,color:#000
    style Complex fill:#FF6B6B,stroke:#EE5A6F,color:#fff
    style Quality fill:#AA96DA,stroke:#8B7EC8,color:#fff
    style PostProcess fill:#FCBAD3,stroke:#F8A5C2,color:#000
    style Response fill:#50E3C2,stroke:#2ECC71,color:#000
    style End fill:#4A90E2,stroke:#2E5C8A,color:#fff
```

---

## 🧠 Complexity Analysis

### Two-Layer Analysis Pipeline

```mermaid
graph TB
    subgraph "Layer 1: Ultra-Fast Heuristics"
        A[Prompt Input] --> B[Regex Patterns]
        B --> C{Coding Keywords?}
        B --> D{Math Symbols?}
        B --> E{Legal Terms?}
        B --> F{Reasoning Words?}
        
        C -->|Match| G[Boost Score]
        D -->|Match| G
        E -->|Match| G
        F -->|Match| G
    end
    
    subgraph "Layer 2: ML Classification"
        G --> H[Zero-Shot Classifier<br/>BART-large-MNLI]
        H --> I[Label Probabilities]
        I --> J[Top Label Selection]
    end
    
    subgraph "Final Calculation"
        J --> K[Base Score<br/>from Classification]
        G --> L[Heuristic Boost]
        K --> M[Weighted Combination]
        L --> M
        M --> N[Final Score<br/>0.0 - 1.0]
        N --> O{Score Range}
    end
    
    O -->|Score < 0.3| P[Level: SIMPLE<br/>🎯 Simple Models]
    O -->|Score 0.3-0.7| Q[Level: MEDIUM<br/>🎯 Mid-Tier Models]
    O -->|Score > 0.7| R[Level: COMPLEX<br/>🎯 Powerful Models]
    
    style A fill:#4A90E2,stroke:#2E5C8A,color:#fff
    style H fill:#BD10E0,stroke:#9012FE,color:#fff
    style N fill:#F5A623,stroke:#D68910,color:#fff
    style P fill:#7ED321,stroke:#5BA317,color:#fff
    style Q fill:#F8E71C,stroke:#D4C017,color:#000
    style R fill:#FF6B6B,stroke:#EE5A6F,color:#fff
```

### Classification Examples

```mermaid
graph LR
    subgraph "Prompt Examples"
        A["What is the capital of France?"<br/>Score: 0.15<br/>Level: SIMPLE]
        B["Write a Python quicksort function"<br/>Score: 0.85<br/>Level: COMPLEX]
        C["Explain quantum computing simply"<br/>Score: 0.45<br/>Level: MEDIUM]
        D["Solve: dy/dx + y = e^x"<br/>Score: 0.90<br/>Level: COMPLEX]
        E["Write a poem about the ocean"<br/>Score: 0.55<br/>Level: MEDIUM]
    end
    
    A --> F[GPT-4o-mini<br/>💰 $0.0006]
    C --> G[GPT-3.5-turbo<br/>💰 $0.0015]
    E --> G
    B --> H[GPT-4o<br/>💰 $0.01]
    D --> H
    
    style A fill:#7ED321,stroke:#5BA317,color:#fff
    style B fill:#FF6B6B,stroke:#EE5A6F,color:#fff
    style C fill:#F8E71C,stroke:#D4C017,color:#000
    style D fill:#FF6B6B,stroke:#EE5A6F,color:#fff
    style E fill:#F8E71C,stroke:#D4C017,color:#000
    style F fill:#50E3C2,stroke:#2ECC71,color:#000
    style G fill:#F5A623,stroke:#D68910,color:#fff
    style H fill:#BD10E0,stroke:#9012FE,color:#fff
```

---

## 🎯 Intelligent Routing System

### Routing Matrix

```mermaid
graph TB
    subgraph "SIMPLE Queries<br/>Score < 0.3"
        A1[1. Ollama Llama 3:8b<br/>💰 FREE<br/>⚡ Local]
        A2[2. Groq Llama 3.1 8B<br/>💰 $0.00008<br/>⚡ Ultra-fast]
        A3[3. GPT-4o-mini<br/>💰 $0.0006<br/>⚡ Fast]
        A4[4. Claude Haiku<br/>💰 $0.00125<br/>⚡ Fast]
    end
    
    subgraph "MEDIUM Queries<br/>Score 0.3 - 0.7"
        B1[1. GPT-3.5-turbo<br/>💰 $0.0015<br/>⚡ Balanced]
        B2[2. Claude Haiku<br/>💰 $0.00125<br/>⚡ Fast]
        B3[3. Gemini Pro<br/>💰 $0.0015<br/>⚡ Balanced]
        B4[4. Groq Mixtral<br/>💰 $0.00024<br/>⚡ Fast]
    end
    
    subgraph "COMPLEX Queries<br/>Score > 0.7"
        C1[1. GPT-4o<br/>💰 $0.01<br/>⚡ High Quality]
        C2[2. Claude 3.5 Sonnet<br/>💰 $0.015<br/>⚡ Excellent]
        C3[3. GPT-4-turbo<br/>💰 $0.03<br/>⚡ Maximum]
        C4[4. Claude 3 Opus<br/>💰 $0.075<br/>⚡ Premium]
    end
    
    Input[Prompt Input] --> Router{Router Decision}
    Router -->|Simple| A1
    Router -->|Medium| B1
    Router -->|Complex| C1
    
    A1 -->|Fail| A2
    A2 -->|Fail| A3
    A3 -->|Fail| A4
    
    B1 -->|Fail| B2
    B2 -->|Fail| B3
    B3 -->|Fail| B4
    
    C1 -->|Fail| C2
    C2 -->|Fail| C3
    C3 -->|Fail| C4
    
    style Input fill:#4A90E2,stroke:#2E5C8A,color:#fff
    style Router fill:#F5A623,stroke:#D68910,color:#fff
    style A1 fill:#7ED321,stroke:#5BA317,color:#fff
    style B1 fill:#F8E71C,stroke:#D4C017,color:#000
    style C1 fill:#FF6B6B,stroke:#EE5A6F,color:#fff
```

### Decision Logic

```mermaid
flowchart TD
    Start[Complexity Analysis Complete] --> Check{Model Override?}
    
    Check -->|Yes| Override[Use Override Model]
    Check -->|No| Level{Complexity Level?}
    
    Level -->|SIMPLE| SimpleList[Get Simple Models List]
    Level -->|MEDIUM| MediumList[Get Medium Models List]
    Level -->|COMPLEX| ComplexList[Get Complex Models List]
    
    SimpleList --> CheckProvider1{Provider Available?}
    MediumList --> CheckProvider2{Provider Available?}
    ComplexList --> CheckProvider3{Provider Available?}
    
    CheckProvider1 -->|Yes| SelectSimple[Select Model]
    CheckProvider1 -->|No| NextSimple[Try Next in List]
    NextSimple --> CheckProvider1
    
    CheckProvider2 -->|Yes| SelectMedium[Select Model]
    CheckProvider2 -->|No| NextMedium[Try Next in List]
    NextMedium --> CheckProvider2
    
    CheckProvider3 -->|Yes| SelectComplex[Select Model]
    CheckProvider3 -->|No| NextComplex[Try Next in List]
    NextComplex --> CheckProvider3
    
    SelectSimple --> Estimate[Estimate Cost & Latency]
    SelectMedium --> Estimate
    SelectComplex --> Estimate
    Override --> Estimate
    
    Estimate --> Fallback[Generate Fallback List]
    Fallback --> Decision[RouterDecision Ready]
    
    style Start fill:#4A90E2,stroke:#2E5C8A,color:#fff
    style Level fill:#F5A623,stroke:#D68910,color:#fff
    style Decision fill:#50E3C2,stroke:#2ECC71,color:#000
```

---

## 💾 Semantic Caching

### Cache Architecture

```mermaid
graph TB
    subgraph "Cache Layer"
        A[Query Input] --> B{Exact Match?}
        B -->|Yes| C[Redis Lookup<br/>MD5 Hash Key]
        C -->|Hit| D[Return Cached Response<br/>⚡ < 5ms]
        
        B -->|No| E[Generate Embedding<br/>SentenceTransformer]
        E --> F[Qdrant Vector Search<br/>Cosine Similarity]
        F --> G{Similarity > 0.85?}
        
        G -->|Yes| H[Get Cache Key from Payload]
        H --> I[Redis Lookup]
        I -->|Hit| J[Return Cached Response<br/>⚡ < 10ms]
        
        G -->|No| K[Cache Miss]
        K --> L[Generate New Response]
        L --> M[Store in Redis<br/>TTL: 3600s]
        L --> N[Store Embedding in Qdrant]
    end
    
    style A fill:#4A90E2,stroke:#2E5C8A,color:#fff
    style D fill:#7ED321,stroke:#5BA317,color:#fff
    style J fill:#7ED321,stroke:#5BA317,color:#fff
    style K fill:#FF6B6B,stroke:#EE5A6F,color:#fff
```

### Cache Hit vs Miss Flow

```mermaid
sequenceDiagram
    participant G as Gateway
    participant R as Redis
    participant E as Embedder
    participant Q as Qdrant
    
    Note over G: Cache Check Flow
    
    G->>R: Check MD5(key)
    alt Exact Match
        R-->>G: Cached Response
        Note over G: ⚡ Latency: < 5ms<br/>💰 Cost: $0.00
    else No Exact Match
        G->>E: Generate Embedding
        E-->>G: Vector (384 dim)
        G->>Q: Search Similar Vectors
        Q-->>G: Results (score > 0.85)
        alt Semantic Match Found
            G->>R: Get by cache_key
            R-->>G: Cached Response
            Note over G: ⚡ Latency: < 10ms<br/>💰 Cost: $0.00
        else No Match
            Note over G: Cache Miss<br/>Generate New Response
        end
    end
```

---

## 🧪 Shadow Testing with Real Comparison

### A/B Testing System

```mermaid
graph TB
    A[Request Received] --> B{Complexity = COMPLEX?}
    B -->|No| C[Skip Shadow Test]
    B -->|Yes| D{Random < 5%?}
    
    D -->|No| C
    D -->|Yes| E[Shadow Test Triggered]
    
    E --> F[Primary Request<br/>Synchronous]
    E --> G[Shadow Request<br/>Asynchronous]
    
    F --> H[Return to Client<br/>⚡ Normal Latency]
    G --> I[Send to Alternative Model<br/>🔄 Background]
    
    I --> J[Receive Shadow Response]
    J --> K[Quality Scorer<br/>Compare Responses]
    
    K --> L[Calculate Similarity<br/>Semantic Comparison]
    K --> M[Calculate Quality Scores<br/>Completeness, Relevance]
    
    L --> N[Store Results<br/>💾 Database]
    M --> N
    
    N --> O[Generate Analytics<br/>📊 Similarity: 0.92<br/>Cost Savings: $0.005]
    
    O --> P[Update Model Performance<br/>📈 Learning Data]
    
    style A fill:#4A90E2,stroke:#2E5C8A,color:#fff
    style E fill:#BD10E0,stroke:#9012FE,color:#fff
    style F fill:#7ED321,stroke:#5BA317,color:#fff
    style G fill:#F5A623,stroke:#D68910,color:#fff
    style K fill:#AA96DA,stroke:#8B7EC8,color:#fff
    style N fill:#50E3C2,stroke:#2ECC71,color:#000
```

### Shadow Test Example

```mermaid
sequenceDiagram
    participant C as Client
    participant G as Gateway
    participant P1 as Primary Model<br/>GPT-4o-mini
    participant P2 as Shadow Model<br/>GPT-4o
    participant ST as Shadow Tester
    
    C->>G: POST /v1/chat/completions
    G->>G: Complexity: COMPLEX
    G->>G: Random: 3% < 5% ✓
    
    par Primary Request (Sync)
        G->>P1: Generate Response
        P1-->>G: Response (1200ms)
        G-->>C: Return Response
    and Shadow Request (Async)
        G->>ST: Trigger Shadow Test
        ST->>P2: Generate Response (Background)
        P2-->>ST: Response (2500ms)
        ST->>ST: Compare & Analyze
        ST->>ST: Store Metrics
    end
    
    Note over C: Client receives response<br/>without delay
    Note over ST: Analysis happens<br/>in background
```

---

## 🔄 Circuit Breaker and Fallback

### Circuit Breaker Pattern

```mermaid
stateDiagram-v2
    [*] --> Closed: Initial State
    
    Closed --> Open: Failures >= Threshold<br/>(5 failures)
    Open --> HalfOpen: Timeout Expired<br/>(60 seconds)
    HalfOpen --> Closed: Success
    HalfOpen --> Open: Failure
    
    note right of Closed
        Normal Operation
        Requests flow through
    end note
    
    note right of Open
        Circuit Open
        Requests fail fast
        No provider calls
    end note
    
    note right of HalfOpen
        Testing State
        Single request allowed
        Determines next state
    end note
```

### Fallback System

```mermaid
flowchart TD
    Start[Request Received] --> Select[Select Primary Model]
    Select --> CheckCB{Circuit Breaker<br/>Status?}
    
    CheckCB -->|Open| FailFast[Fail Fast<br/>No API Call]
    CheckCB -->|Closed| Call[Call Provider API]
    
    Call --> Success{Success?}
    
    Success -->|Yes| RecordSuccess[Record Success<br/>Reset Counter]
    Success -->|No| RecordFail[Record Failure<br/>Increment Counter]
    
    RecordFail --> CheckThreshold{Failures >= 5?}
    CheckThreshold -->|Yes| OpenCircuit[Open Circuit<br/>Block Requests]
    CheckThreshold -->|No| TryFallback[Try Fallback Model]
    
    TryFallback --> CheckCB2{Circuit Breaker<br/>Status?}
    CheckCB2 -->|Open| TryNext[Try Next Fallback]
    CheckCB2 -->|Closed| Call2[Call Fallback Provider]
    
    Call2 --> Success2{Success?}
    Success2 -->|Yes| Return[Return Response]
    Success2 -->|No| TryNext
    
    TryNext --> LastFallback{More Fallbacks?}
    LastFallback -->|Yes| CheckCB2
    LastFallback -->|No| Error[Return Error<br/>All Providers Failed]
    
    RecordSuccess --> Return
    OpenCircuit --> TryFallback
    
    style Start fill:#4A90E2,stroke:#2E5C8A,color:#fff
    style CheckCB fill:#F5A623,stroke:#D68910,color:#fff
    style Success fill:#7ED321,stroke:#5BA317,color:#fff
    style RecordFail fill:#FF6B6B,stroke:#EE5A6F,color:#fff
    style Return fill:#50E3C2,stroke:#2ECC71,color:#000
    style Error fill:#FF6B6B,stroke:#EE5A6F,color:#fff
```

---

## 🚀 Quick Start

### Quick Installation

```bash
# 1. Clone repository
git clone <repository>
cd intelligent-llm-gateway

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment variables
cp .env.example .env
# Edit .env with your API keys

# 5. Start infrastructure (Redis + Qdrant)
docker-compose up -d

# 6. Run gateway
python main.py
```

### Quick Verification

```bash
# Health check
curl http://localhost:8000/health

# Test a request
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"query": "Hello, how are you?", "max_tokens": 100}'

# Access dashboard
open http://localhost:8000/dashboard

# View metrics
curl http://localhost:8000/metrics

# Create a tenant
curl -X POST http://localhost:8000/v1/tenants \
  -H "Content-Type: application/json" \
  -d '{"tenant_id": "acme-corp", "tier": "pro"}'

# View events
curl http://localhost:8000/v1/events?limit=10
```

### Kubernetes Deployment

```bash
# Install with Helm
helm install llm-gateway ./helm

# Or with custom values
helm install llm-gateway ./helm -f my-values.yaml

# Access dashboard (after ingress setup)
open http://llm-gateway.example.com/dashboard
```

---

## 📝 Practical Examples

### Example 1: Simple Query (Cache Hit)

**Request:**
```bash
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is the capital of France?",
    "max_tokens": 50
  }'
```

**Response:**
```json
{
  "response": "The capital of France is Paris.",
  "router_decision": {
    "selected_model": "llama3:8b",
    "provider": "ollama",
    "complexity_analysis": {
      "level": "simple",
      "score": 0.15,
      "reason": "factual question",
      "confidence": 0.95,
      "latency_ms": 32.5
    },
    "estimated_cost": 0.0
  },
  "llm_response": {
    "content": "The capital of France is Paris.",
    "model": "llama3:8b",
    "provider": "ollama",
    "tokens_used": 12,
    "latency_ms": 8.2,
    "cost": 0.0,
    "cached": true
  },
  "metadata": {
    "cached": true
  }
}
```

**Analysis:**
- ✅ Cache hit: response in 8ms
- ✅ Local model (free)
- ✅ Low complexity correctly detected

### Example 2: Complex Query (Code)

**Request:**
```bash
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Write a Python function to implement quicksort with error handling and type hints",
    "max_tokens": 500
  }'
```

**Response:**
```json
{
  "response": "def quicksort(arr: List[int]) -> List[int]:\n    ...",
  "router_decision": {
    "selected_model": "gpt-4o",
    "provider": "openai",
    "complexity_analysis": {
      "level": "complex",
      "score": 0.87,
      "reason": "coding task",
      "confidence": 0.92,
      "latency_ms": 48.3
    },
    "estimated_cost": 0.0025,
    "fallback_models": [
      "anthropic:claude-3-5-sonnet-20241022",
      "openai:gpt-4-turbo"
    ]
  },
  "llm_response": {
    "content": "def quicksort(arr: List[int]) -> List[int]:\n    ...",
    "model": "gpt-4o",
    "provider": "openai",
    "tokens_used": 250,
    "latency_ms": 1850,
    "cost": 0.00125
  },
  "metadata": {
    "cached": false,
    "fallback_used": false
  }
}
```

**Analysis:**
- ✅ High complexity detected (score: 0.87)
- ✅ Routed to GPT-4o (appropriate model)
- ✅ Fallbacks configured

### Example 3: Multi-Model Ensemble

**Request:**
```bash
curl -X POST http://localhost:8000/v1/chat/completions/ensemble \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Critical legal analysis of this contract clause",
    "models": ["openai:gpt-4o", "anthropic:claude-3-5-sonnet-20241022", "openai:gpt-4-turbo"],
    "voting_strategy": "quality",
    "max_tokens": 1000
  }'
```

**Response:**
```json
{
  "response": "Legal analysis...",
  "winning_model": "claude-3-5-sonnet-20241022",
  "winning_provider": "anthropic",
  "scores": {
    "openai:gpt-4o": 0.85,
    "anthropic:claude-3-5-sonnet-20241022": 0.92,
    "openai:gpt-4-turbo": 0.88
  },
  "consensus_score": 0.88,
  "total_cost": 0.045,
  "total_latency_ms": 2500
}
```

**Analysis:**
- ✅ Multiple models compared
- ✅ Best response selected automatically
- ✅ Quality scores for all models
- ✅ Higher cost but maximum reliability

---

### Example 4: Workflow Orchestration

**Request:**
```bash
curl -X POST http://localhost:8000/v1/workflows/execute \
  -H "Content-Type: application/json" \
  -d '{
    "initial_input": "Research topic: Quantum Computing",
    "steps": [
      {
        "step": 1,
        "action": "research",
        "query": "Research: {initial_input}",
        "model": "gpt-4o"
      },
      {
        "step": 2,
        "action": "analyze",
        "query": "Analyze: {step1}",
        "model": "claude-3-5-sonnet-20241022",
        "condition": "if step1_quality > 0.8"
      },
      {
        "step": 3,
        "action": "format",
        "query": "Format as report: {step2}",
        "model": "gpt-3.5-turbo"
      }
    ]
  }'
```

**Response:**
```json
{
  "final_output": "Formatted research report...",
  "steps": [
    {
      "step": 1,
      "model": "gpt-4o",
      "output": "Research findings...",
      "quality_score": 0.89,
      "cost": 0.015,
      "latency_ms": 1800
    },
    {
      "step": 2,
      "model": "claude-3-5-sonnet-20241022",
      "output": "Analysis...",
      "quality_score": 0.91,
      "cost": 0.020,
      "latency_ms": 2200
    },
    {
      "step": 3,
      "model": "gpt-3.5-turbo",
      "output": "Formatted report...",
      "quality_score": 0.87,
      "cost": 0.003,
      "latency_ms": 800
    }
  ],
  "total_cost": 0.038,
  "total_latency_ms": 4800
}
```

---

### Example 5: Batch Processing

**Request:**
```bash
curl -X POST http://localhost:8000/v1/batch/completions \
  -H "Content-Type: application/json" \
  -d '{
    "requests": [
      {"query": "What is Python?"},
      {"query": "Explain machine learning"},
      {"query": "Write a hello world program"}
    ],
    "parallel": true,
    "max_concurrent": 10
  }'
```

**Response:**
```json
{
  "results": [
    {
      "index": 0,
      "success": true,
      "query": "What is Python?",
      "response": "Python is...",
      "model": "gpt-4o-mini",
      "cost": 0.0001,
      "latency_ms": 450
    },
    {
      "index": 1,
      "success": true,
      "query": "Explain machine learning",
      "response": "Machine learning...",
      "model": "gpt-3.5-turbo",
      "cost": 0.0005,
      "latency_ms": 1200
    },
    {
      "index": 2,
      "success": true,
      "query": "Write a hello world program",
      "response": "print('Hello, World!')",
      "model": "gpt-4o-mini",
      "cost": 0.0001,
      "latency_ms": 380
    }
  ],
  "total_processed": 3,
  "total_succeeded": 3,
  "total_failed": 0,
  "total_cost": 0.0007,
  "total_latency_ms": 1200
}
```

---

### Example 6: Post-Processing

**Request:**
```bash
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Write a blog post about AI",
    "max_tokens": 500,
    "post_process": ["format_markdown", "extract_entities", "add_toc"]
  }'
```

**Response:**
```json
{
  "response": "## Table of Contents\n\n- Introduction\n- Main Content\n\n# Blog Post About AI\n\n...",
  "metadata": {
    "post_processed": true,
    "entities": [
      {"type": "url", "value": "https://example.com"},
      {"type": "date", "value": "2024-01-15"}
    ]
  }
}
```

---

### Example 7: Multi-Tenant Request

**Request:**
```bash
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "X-Tenant-ID: acme-corp" \
  -d '{
    "query": "Explain quantum computing",
    "max_tokens": 300,
    "tenant_id": "acme-corp"
  }'
```

**Response:**
```json
{
  "response": "Quantum computing uses quantum mechanics...",
  "router_decision": {
    "selected_model": "gpt-4o-mini",
    "provider": "openai",
    "complexity_analysis": {
      "level": "medium",
      "score": 0.45
    }
  },
  "metadata": {
    "tenant_id": "acme-corp",
    "tier": "pro",
    "policy_applied": true
  }
}
```

---

### Example 8: Event Subscription

**Subscribe to events:**
```python
from event_bus import event_bus, EventType

def handle_request_completed(event):
    print(f"Request completed: {event.data}")

event_bus.subscribe(EventType.REQUEST_COMPLETED, handle_request_completed)
```

**Query events:**
```bash
curl http://localhost:8000/v1/events?event_type=request.completed&limit=50
```

---

### Example 9: Query with Fallback

**Scenario:** OpenAI is offline (circuit breaker open)

**Request:**
```bash
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Explain quantum computing",
    "max_tokens": 300
  }'
```

**Response:**
```json
{
  "response": "Quantum computing uses quantum mechanics...",
  "router_decision": {
    "selected_model": "gpt-4o-mini",
    "provider": "openai",
    "complexity_analysis": {
      "level": "medium",
      "score": 0.45
    }
  },
  "llm_response": {
    "model": "claude-3-haiku-20240307",
    "provider": "anthropic",
    "latency_ms": 1200,
    "cost": 0.0005
  },
  "metadata": {
    "cached": false,
    "fallback_used": true
  }
}
```

**Analysis:**
- ✅ Automatic fallback to Anthropic
- ✅ Client doesn't notice error
- ✅ Resilient system

---

## 📚 API Documentation

### Main Endpoints

#### `POST /v1/chat/completions`

Main endpoint for chat requests.

**Request Body:**
```json
{
  "query": "string (required)",
  "max_tokens": "integer (optional, default: 1000)",
  "temperature": "float (optional, default: 0.7)",
  "stream": "boolean (optional, default: false)",
  "model_override": "string (optional, format: 'provider:model')",
  "user_id": "string (optional)",
  "template_id": "string (optional)",
  "template_variables": "object (optional)",
  "post_process": ["array of strings (optional)"]
}
```

**Post-Processing Operations:**
- `format_markdown` - Format as markdown
- `extract_entities` - Extract names, dates, URLs
- `add_toc` - Add table of contents
- `summarize` - Create summary
- `format_code` - Format code blocks

**Response:**
```json
{
  "response": "string",
  "router_decision": {
    "selected_model": "string",
    "provider": "string",
    "complexity_analysis": {
      "level": "simple|medium|complex",
      "score": 0.0-1.0,
      "reason": "string",
      "confidence": 0.0-1.0,
      "latency_ms": "float"
    },
    "estimated_cost": "float",
    "fallback_models": ["string"]
  },
  "llm_response": {
    "content": "string",
    "model": "string",
    "provider": "string",
    "tokens_used": "integer",
    "latency_ms": "float",
    "cost": "float",
    "cached": "boolean"
  },
  "metadata": {
    "cached": "boolean",
    "fallback_used": "boolean"
  }
}
```

#### `GET /v1/stats`

Returns cost and usage statistics.

**Response:**
```json
{
  "total_requests": 1000,
  "total_tokens": 500000,
  "total_cost": 2.50,
  "cost_if_all_gpt4": 30.00,
  "savings_percentage": 91.67,
  "cost_by_provider": {
    "openai": 1.50,
    "anthropic": 0.80,
    "groq": 0.20
  },
  "cost_by_model": {
    "gpt-4o-mini": 0.50,
    "claude-3-haiku": 0.30,
    "gpt-4o": 1.00
  }
}
```

#### `POST /v1/chat/completions/ensemble`

Multi-model ensemble endpoint.

**Request Body:**
```json
{
  "query": "string (required)",
  "models": ["array of strings (format: 'provider:model')"],
  "voting_strategy": "quality|majority|average",
  "max_tokens": "integer (optional)",
  "temperature": "float (optional)"
}
```

#### `POST /v1/workflows/execute`

Execute multi-step workflow.

**Request Body:**
```json
{
  "initial_input": "string (required)",
  "steps": [
    {
      "step": 1,
      "action": "string",
      "query": "string (supports {stepN} variables)",
      "model": "string (optional)",
      "provider": "string (optional)",
      "condition": "string (optional)",
      "max_tokens": "integer (optional)",
      "temperature": "float (optional)"
    }
  ],
  "variables": "object (optional)"
}
```

#### `POST /v1/batch/completions`

Process multiple requests in batch.

**Request Body:**
```json
{
  "requests": [
    {"query": "string", "max_tokens": "integer", ...}
  ],
  "parallel": "boolean (default: true)",
  "max_concurrent": "integer (default: 10)"
}
```

#### `GET /v1/providers`

Lists all available providers and their status.

#### `GET /health`

System health check.

#### `GET /dashboard`

Real-time web dashboard (HTML interface).

#### `GET /graphql`

GraphQL API endpoint.

#### `POST /v1/webhooks`

Register webhook for notifications.

**Request Body:**
```json
{
  "url": "string (required)",
  "events": ["array of event names"],
  "filters": "object (optional)"
}
```

**Events:**
- `budget_alert` - Budget threshold reached
- `error_rate_high` - High error rate detected
- `performance_degradation` - Model performance issues
- `cost_anomaly` - Unusual cost pattern

#### `GET /v1/forecast`

Get cost forecast.

**Query Parameters:**
- `user_id` (optional)
- `days_ahead` (default: 30)

#### `GET /v1/anomalies`

Get cost anomalies.

**Query Parameters:**
- `days` (default: 7)

#### `GET /v1/requests/recent`

Get recent requests for dashboard.

**Query Parameters:**
- `limit` (default: 50)

#### `POST /v1/cache/clear`

Clears semantic cache.

#### `POST /v1/cost/reset`

Resets cost statistics.

---

## 📊 Monitoring and Analytics

### Real-Time Dashboard

Access the web dashboard at `/dashboard` for live monitoring:

- **Live Metrics**: Updates every 5 seconds
- **Cost Visualization**: Interactive charts
- **Request History**: Recent requests table
- **Provider Status**: Real-time availability
- **Performance Metrics**: Latency, quality scores

### Metrics Dashboard

```mermaid
graph TB
    subgraph "Real-Time Metrics"
        A[Total Requests<br/>📊 1,000]
        B[Total Tokens<br/>📊 500K]
        C[Total Cost<br/>💰 $2.50]
        D[Savings<br/>💵 91.67%]
    end
    
    subgraph "Breakdown by Provider"
        E[OpenAI<br/>💰 $1.50<br/>📊 60%]
        F[Anthropic<br/>💰 $0.80<br/>📊 32%]
        G[Groq<br/>💰 $0.20<br/>📊 8%]
    end
    
    subgraph "Breakdown by Model"
        H[GPT-4o-mini<br/>💰 $0.50<br/>📊 40%]
        I[Claude Haiku<br/>💰 $0.30<br/>📊 24%]
        J[GPT-4o<br/>💰 $1.00<br/>📊 16%]
        K[Others<br/>💰 $0.70<br/>📊 20%]
    end
    
    A --> E
    A --> F
    A --> G
    E --> H
    F --> I
    J --> K
    
    style A fill:#4A90E2,stroke:#2E5C8A,color:#fff
    style C fill:#7ED321,stroke:#5BA317,color:#fff
    style D fill:#50E3C2,stroke:#2ECC71,color:#000
```

### Prometheus Metrics

Access metrics at `/metrics` endpoint:

- Request counts and latency
- LLM provider metrics
- Cache hit/miss rates
- Circuit breaker states
- Complexity scores
- Shadow test results

### Example Savings Report

```
╔════════════════════════════════════════════════════════╗
║         Intelligent LLM Gateway - Cost Report         ║
╠════════════════════════════════════════════════════════╣
║                                                        ║
║  📊 Total Requests:        1,000                      ║
║  📊 Total Tokens:          500,000                    ║
║  💰 Total Cost:            $2.50                       ║
║  💰 Cost (if all GPT-4):   $30.00                     ║
║  💵 Savings:               91.67%                     ║
║  💵 Amount Saved:          $27.50                     ║
║                                                        ║
║  ───────────────────────────────────────────────────  ║
║                                                        ║
║  Breakdown by Provider:                                ║
║  • OpenAI:      $1.50  (60%)                          ║
║  • Anthropic:   $0.80  (32%)                          ║
║  • Groq:        $0.20  (8%)                           ║
║                                                        ║
║  Breakdown by Model:                                   ║
║  • GPT-4o-mini:        $0.50  (40%)                   ║
║  • Claude Haiku:        $0.30  (24%)                   ║
║  • GPT-4o:             $1.00  (16%)                    ║
║  • Others:              $0.70  (20%)                   ║
║                                                        ║
╚════════════════════════════════════════════════════════╝
```

---

## 🎓 How It Works Internally

### Complete Pipeline

```mermaid
graph LR
    A[1. Request] --> B[2. Cache Check]
    B -->|Hit| Z[Return Cached]
    B -->|Miss| C[3. Complexity Analysis]
    C --> D[4. Router Decision]
    D --> E[5. Circuit Breaker Check]
    E --> F[6. Provider Call]
    F -->|Success| G[7. Cache Store]
    F -->|Fail| H[8. Fallback]
    H --> E
    G --> I[9. Cost Tracking]
    I --> J[10. Shadow Test]
    J --> K[11. Response]
    
    style A fill:#4A90E2,stroke:#2E5C8A,color:#fff
    style C fill:#BD10E0,stroke:#9012FE,color:#fff
    style D fill:#F5A623,stroke:#D68910,color:#fff
    style F fill:#7ED321,stroke:#5BA317,color:#fff
    style K fill:#50E3C2,stroke:#2ECC71,color:#000
```

---

## 🔧 Advanced Configuration

### Environment Variables

```env
# API Keys (at least one required)
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
GOOGLE_API_KEY=...
COHERE_API_KEY=...
GROQ_API_KEY=...
MISTRAL_API_KEY=...
TOGETHER_API_KEY=...
PERPLEXITY_API_KEY=...
FIREWORKS_API_KEY=...
DEEPSEEK_API_KEY=...

# Azure OpenAI
AZURE_OPENAI_API_KEY=...
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com
AZURE_OPENAI_API_VERSION=2024-02-15-preview

# AWS Bedrock
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=...
AWS_SECRET_ACCESS_KEY=...

# Infrastructure
REDIS_HOST=localhost
REDIS_PORT=6379
QDRANT_HOST=localhost
QDRANT_PORT=6333

# Database (PostgreSQL or SQLite)
DATABASE_TYPE=postgresql
POSTGRES_URL=postgresql://user:pass@localhost/dbname
DATABASE_PATH=gateway.db  # for SQLite

# Event Bus
EVENT_BUS_BACKEND=memory  # memory, kafka, rabbitmq, redis
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
RABBITMQ_CONNECTION_STRING=amqp://localhost

# S3 Storage
S3_BUCKET_NAME=llm-gateway-logs
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=...
AWS_SECRET_ACCESS_KEY=...

# Router Behavior
SHADOW_TESTING_ENABLED=true
SHADOW_TESTING_PERCENTAGE=5.0
CACHE_ENABLED=true
CACHE_TTL_SECONDS=3600
ADAPTIVE_ROUTING_ENABLED=true

# Circuit Breaker
CIRCUIT_BREAKER_FAILURE_THRESHOLD=5
CIRCUIT_BREAKER_TIMEOUT_SECONDS=60

# Cost Tracking
TRACK_COSTS=true

# Security
INJECTION_DETECTION_ENABLED=true
RATE_LIMITING_ENABLED=true
```

### Feature Flags

All features are enabled by default. Disable via environment variables:
- `CACHE_ENABLED=false` - Disable caching
- `SHADOW_TESTING_ENABLED=false` - Disable shadow testing
- `ADAPTIVE_ROUTING_ENABLED=false` - Disable adaptive routing

---

## 🚀 Production Deployment

### Recommended Production Architecture

```mermaid
graph TB
    subgraph "Load Balancer"
        LB[NGINX/HAProxy<br/>SSL Termination]
    end
    
    subgraph "Gateway Instances"
        G1[Gateway Instance 1]
        G2[Gateway Instance 2]
        G3[Gateway Instance N]
    end
    
    subgraph "Cache Layer"
        RC[Redis Cluster<br/>High Availability]
        QC[Qdrant Cluster<br/>Vector Search]
    end
    
    subgraph "Monitoring"
        PM[Prometheus<br/>Metrics]
        GR[Grafana<br/>Dashboards]
    end
    
    LB --> G1
    LB --> G2
    LB --> G3
    
    G1 --> RC
    G2 --> RC
    G3 --> RC
    
    G1 --> QC
    G2 --> QC
    G3 --> QC
    
    G1 --> PM
    G2 --> PM
    G3 --> PM
    
    PM --> GR
    
    style LB fill:#4A90E2,stroke:#2E5C8A,color:#fff
    style RC fill:#7ED321,stroke:#5BA317,color:#fff
    style QC fill:#BD10E0,stroke:#9012FE,color:#fff
    style PM fill:#F5A623,stroke:#D68910,color:#fff
```

---

## 📈 Performance Benchmarks

| Metric | Value | Notes |
|--------|-------|-------|
| **Complexity Analysis** | < 100ms | Typically 30-50ms |
| **Cache Hit Latency** | < 10ms | Redis lookup |
| **Semantic Cache Hit** | < 50ms | Includes embedding + search |
| **Router Overhead** | < 5ms | Routing decision |
| **Injection Detection** | < 1ms | Pattern matching |
| **Quality Scoring** | < 50ms | ML-based scoring |
| **Post-Processing** | < 10ms | Format transformations |
| **Total Gateway Overhead** | < 200ms | vs. direct calls (with all features) |
| **Throughput** | 1000+ req/s | With cache enabled |
| **Ensemble Latency** | Max of models | Parallel execution |
| **Batch Processing** | 10x faster | vs. sequential |

---

## 🤝 Contributing

Contributions are welcome! Areas for improvement:

- ✨ New LLM provider integrations
- 🧠 More sophisticated routing algorithms
- ⚡ Performance optimizations
- 💾 Advanced caching strategies
- 📊 Better complexity analysis models

---

## 📝 License

MIT License

---

## 🙏 Acknowledgments

Built with:
- **FastAPI** - High-performance async framework
- **HuggingFace Transformers** - ML models
- **Redis** - In-memory cache
- **Qdrant** - Vector search
- **All the amazing LLM providers**

---

<div align="center">

**Built for production. Optimized for cost. Designed for scale.**

⭐ If this project was helpful, consider giving it a star!

</div>
