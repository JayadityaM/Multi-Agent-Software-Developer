from typing import TypedDict, Optional, Any, Dict
from src.schemas import PlanOutput, ArchitectureOutput, CodeOutput

class AgentState(TypedDict):
    user_prompt: str
    plan: Optional[PlanOutput]
    architecture: Optional[ArchitectureOutput]
    code_output: Optional[CodeOutput]
    human_feedback: Optional[str]       # Feedback text from HITL checkpoints
    revision_count: Dict[str, int]      # Track revisions per stage, e.g. {"planning": 0}
    current_stage: str                  # "planning" | "architecture" | "coding" | "github"
    status: str                         # "in_progress" | "approved" | "rejected"
    github_result: Optional[Dict[str, Any]]  # Populated after GitHub Push Tool runs
