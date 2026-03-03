import os
import tempfile
from github import Github
from git import Repo
from src.state import AgentState
from src.schemas import CodeOutput

def push_to_github(state: AgentState) -> AgentState:
    # This remains the LangGraph dummy transition node.
    return {
        **state,
        "current_stage": "github_push",
        "github_result": getattr(state, "github_result", {"status": "pending"})
    }

def push_project_to_github(github_token: str, repo_name: str, is_private: bool, code_output: CodeOutput) -> str:
    """
    Creates a new repository on GitHub and pushes the generated code.
    Returns the URL of the created repository.
    """
    # 1. Authenticate to GitHub and create repo
    g = Github(github_token)
    user = g.get_user()
    repo = user.create_repo(name=repo_name, private=is_private, auto_init=False)
    repo_url = repo.html_url
    clone_url = repo.clone_url
    
    # Insert token into clone auth URL for pushing
    auth_url = clone_url.replace("https://", f"https://{github_token}@")
    
    # 2. Write files to a temporary directory 
    with tempfile.TemporaryDirectory() as temp_dir:
        # Write README
        with open(os.path.join(temp_dir, "README.md"), "w") as f:
            f.write(code_output.readme)
            
        # Write code files
        for file in code_output.files:
            file_path = os.path.join(temp_dir, file.path)
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            with open(file_path, "w") as f:
                f.write(file.content)
                
        # 3. Git Init, Commit, and Push
        local_repo = Repo.init(temp_dir)
        local_repo.git.add(A=True)
        local_repo.index.commit("Initial commit from Multi-Agent system")
        
        origin = local_repo.create_remote("origin", auth_url)
        # Push tracking current branch to master
        local_repo.git.push("--set-upstream", origin, f"{local_repo.active_branch.name}:main")
        
    return repo_url
