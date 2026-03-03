# Multi-Agent Software Developer System

A powerful, interactive software development agent system built with LangGraph, Groq (Llama 3), and Streamlit. This application translates natural language prompts into complete, multi-file software projects through an automated, multi-agent pipeline with Human-in-the-Loop (HITL) checkpoints.

## Overview

Modern AI coding tools operate at the line or function level. This tool operates at the **project level** — taking a high-level idea and producing a coherent, structured codebase. By decomposing the software development process into discrete, reviewable stages (Planning → Architecture → Coding), it mirrors how skilled engineering teams work and inserts human judgment where it matters most.

## 🧠 System Architecture & Workflow

The system is orchestrated using a **LangGraph** `StateGraph`, transitioning a shared `AgentState` through three specialized AI agents, pausing at critical intervals to request user approval.

```mermaid
flowchart TD
    Start((User Prompt)) --> Planner[Planner Agent]
    
    Planner --> HITL1{Human Review: Plan}
    
    HITL1 -- Reject & Revise --> Planner
    HITL1 -- Approve & Continue --> Arch[Architect Agent]
    
    Arch --> HITL2{Human Review: Architecture}
    
    HITL2 -- Reject & Revise --> Arch
    HITL2 -- Approve & Continue --> Coder[Coder Agent]
    
    Coder --> Export[Export Project]
    
    Export -- Download ZIP --> Complete((End))
    Export -- Push to GitHub --> Complete
```

### 1. Planner Agent
- **Input:** Raw User Prompt
- **Role:** Acts as a Tech Lead.
- **Output:** Transforms the raw idea into a detailed, structured software specification JSON (Goals, Features, Constraints, Tech Stack).

### 2. Architect Agent
- **Input:** Approved Plan
- **Role:** Acts as a Senior Software Architect.
- **Output:** Designs a concrete project structure, defining files, module responsibilities, API contracts, and data models over JSON.

### 3. Coder Agent
- **Input:** Approved Plan & Architecture
- **Role:** Acts as a Senior Software Engineer.
- **Output:** Implements the architecture by generating complete, functional code for every designated file. Strictly formatted and typed using Pydantic.

### 4. Human-In-The-Loop (HITL)
LangGraph automatically interrupts the StateGraph sequence before progressing between agents. The Streamlit UI catches the `interrupt_before` node state and allows the user to:
1. Approve the output to continue.
2. Reject the output and supply unstructured feedback, instructing the agent to rerun the prompt + revisions.

### 5. Export Flow
When the Coder agent successfully finishes generating the code, the application provides two native export options:
- **📦 Download as ZIP:** Downloads a completely structured `.zip` containing the project's codebase directly from memory.
- **🚀 Push to GitHub:** Instantly creates a remote repository using the GitHub API, initializes a local Git tracker, commits the generated files, and pushes to a master branch.

---

## 🛠️ Tech Stack
- **Agent Framework:** LangChain & LangGraph
- **LLM Engine:** Groq API (`llama-3.3-70b-versatile`)
- **Frontend UI:** Streamlit
- **State Persistence:** SQLite (`langgraph.checkpoint.sqlite`)
- **Validation:** Pydantic
- **Version Control Tools:** GitPython & PyGitHub

---

## 🔌 Setup & Installation

### 1. Prerequisites
Ensure you have Python 3.9+ installed. You also need API keys for Groq and optionally GitHub (for the push functionality).

### 2. Install Dependencies
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Environment Variables
Create a `.env` file in the root directory and add your API credentials:
```env
# Multi-Agent Software Developer Configuration
GROQ_API_KEY=your_groq_api_key_here
GITHUB_TOKEN=your_github_pat_here
```
*Note: Your GitHub PAT (Personal Access Token) requires the `repo` scope to dynamically create repositories.*

### 4. Run the Application
Launch the interactive Streamlit UI natively:
```bash
streamlit run main.py
```
