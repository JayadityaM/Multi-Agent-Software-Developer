from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from src.state import AgentState
from src.schemas import ArchitectureOutput

def run_architect(state: AgentState) -> AgentState:
    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a senior software architect designing a system before any code is written.
        You are provided with a product plan. Ensure every feature in the plan maps to at least one file/module.
        - Apply separation of concerns — no single file should have more than one major responsibility.
        - Prefer flat, simple structures over deeply nested hierarchies for small/medium projects.
        - Explicitly document dependencies between modules (what imports what).
        
        If there is human feedback provided, adjust your architecture accordingly.
        Human Feedback: {human_feedback}"""),
        ("human", "Plan:\n{plan}\n\nExisting Architecture (if any):\n{architecture}")
    ])
    
    llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0)
    structured_llm = llm.with_structured_output(ArchitectureOutput)
    
    chain = prompt | structured_llm
    
    plan_ctx = state.get("plan").model_dump_json() if state.get("plan") else "None"
    arch_ctx = state.get("architecture").model_dump_json() if state.get("architecture") else "None"
    
    result = chain.invoke({
        "plan": plan_ctx,
        "architecture": arch_ctx,
        "human_feedback": state.get("human_feedback", "")
    })
    
    rev_count = state.get("revision_count", {})
    rev_count["architecture"] = rev_count.get("architecture", 0) + 1
    
    return {
        **state,
        "architecture": result,
        "current_stage": "architecture",
        "human_feedback": None,
        "revision_count": rev_count
    }
