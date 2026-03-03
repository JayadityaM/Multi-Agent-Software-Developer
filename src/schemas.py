from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Literal

# -----------------
# PLANNER
# -----------------
class Feature(BaseModel):
    name: str = Field(description="Name of the feature")
    description: str = Field(description="Description of what the feature does")
    priority: Literal["must-have", "nice-to-have"]

class TechStack(BaseModel):
    language: str
    framework: str
    database: Optional[str] = None
    other: List[str] = Field(default_factory=list)

class PlanOutput(BaseModel):
    project_name: str
    summary: str = Field(description="2-3 sentence overview")
    goals: List[str] = Field(description="List of primary goals")
    features: List[Feature]
    tech_stack: TechStack
    constraints: List[str] = Field(description="List of constraints or non-goals")
    open_questions: List[str] = Field(description="Ambiguities that need resolution")
    estimated_complexity: Literal["low", "medium", "high"]

# -----------------
# ARCHITECT
# -----------------
class FileStruct(BaseModel):
    path: str
    responsibility: str
    depends_on: List[str] = Field(default_factory=list)
    exports: List[str] = Field(default_factory=list)

class ProjectStructure(BaseModel):
    root: str
    files: List[FileStruct]

class DataModelField(BaseModel):
    name: str
    type: str

class DataModelStruct(BaseModel):
    name: str
    fields: List[DataModelField]
    relationships: List[str] = Field(default_factory=list)

class ApiContract(BaseModel):
    endpoint: str
    request_body: Dict[str, str] = Field(default_factory=dict)
    response: Dict[str, str] = Field(default_factory=dict)
    errors: List[str] = Field(default_factory=list)

class Dependency(BaseModel):
    package: str
    version: str
    reason: str

class ArchitectureOutput(BaseModel):
    project_structure: ProjectStructure
    data_models: List[DataModelStruct] = Field(default_factory=list)
    api_contracts: List[ApiContract] = Field(default_factory=list)
    key_design_decisions: List[str] = Field(description="Descriptions of major choices and why")
    external_dependencies: List[Dependency] = Field(default_factory=list)

# -----------------
# CODER
# -----------------
class FileContent(BaseModel):
    path: str
    content: str = Field(description="Full file content as string")
    language: str

class CodeOutput(BaseModel):
    files: List[FileContent]
    readme: str = Field(description="Full README.md content as string")
    setup_instructions: str = Field(description="How to install and run")
    notes: List[str] = Field(description="Any caveats, TODOs, or known limitations")
