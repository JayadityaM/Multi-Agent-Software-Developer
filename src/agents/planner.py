from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from src.state import AgentState
from src.schemas import PlanOutput

def run_planner(state: AgentState) -> AgentState:
    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are an experienced tech lead writing a requirements document for a software project. 
        Based on the user's prompt, define a detailed PlanOutput.
        - Be specific and unambiguous - avoid vague language.
        - Flag any assumptions made due to underspecified input in 'open_questions'.
        - Suggest the simplest viable tech stack unless specified otherwise.
        - Include edge cases and failure modes in open questions.
        
        If there is human feedback provided, adjust your plan accordingly.
        Human Feedback: {human_feedback}"""),
        ("human", "User Prompt: {user_prompt}\n\nExisting Plan (if any): {plan}")
    ])
    
    llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0)
    structured_llm = llm.with_structured_output(PlanOutput)
    
    chain = prompt | structured_llm
    
    # We serialize the plan for input context as it's a pydantic model in state
    plan_ctx = state.get("plan").model_dump_json() if state.get("plan") else "None"
    
    result = chain.invoke({
        "user_prompt": state.get("user_prompt", ""), 
        "human_feedback": state.get("human_feedback", ""),
        "plan": plan_ctx
    })
    
    rev_count = state.get("revision_count", {})
    rev_count["planning"] = rev_count.get("planning", 0) + 1
    
    return {
        **state,
        "plan": result,
        "current_stage": "planning",
        "human_feedback": None,
        "revision_count": rev_count
    }
