from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from src.state import AgentState
from src.schemas import CodeOutput
from langchain_core.output_parsers import PydanticOutputParser

def run_coder(state: AgentState) -> AgentState:
    parser = PydanticOutputParser(pydantic_object=CodeOutput)
    # Simple Coder that generates everything in one pass for Phase 1 MVP
    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a senior software developer implementing a pre-approved architecture.
        Generate complete, runnable code for every file specified, plus a README.
        - Generate complete, runnable files — no placeholders, no `# TODO: implement this`.
        - Follow the language's idiomatic style.
        - Add inline comments for non-obvious logic.
        - The README must include: project overview, prerequisites, installation steps, usage examples, and structure.
        
        CRITICAL JSON FORMATTING RULES:
        1. The `files` field MUST be a JSON Array (List) of objects, never a Dictionary/Map! 
        Example: "files": [{{"path": "main.py", "content": "print('ok')", "language": "python"}}]
        2. DO NOT wrap your JSON in Markdown ```json blocks.
        3. DO NOT include any conversational text before or after the JSON. Output EXACTLY the raw JSON object and nothing else.
        
        {format_instructions}
        """),
        ("human", "Plan:\n{plan}\n\nArchitecture:\n{architecture}")
    ])
    
    llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0)
    # Given large outputs, we might need longer context or timeout adjustments later
    
    chain = prompt | llm | parser
    
    plan_ctx = state.get("plan").model_dump_json() if state.get("plan") else "None"
    arch_ctx = state.get("architecture").model_dump_json() if state.get("architecture") else "None"
    
    result = chain.invoke({
        "plan": plan_ctx,
        "architecture": arch_ctx,
        "format_instructions": parser.get_format_instructions()
    })
    
    rev_count = state.get("revision_count", {})
    rev_count["coding"] = rev_count.get("coding", 0) + 1
    
    return {
        **state,
        "code_output": result,
        "current_stage": "coding",
        "human_feedback": None, # Clean up any lingering feedback
        "revision_count": rev_count
    }
