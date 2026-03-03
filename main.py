import streamlit as st
import os
import io
import zipfile
import json
from dotenv import load_dotenv
from src.graph import build_graph
from src.tools.github_push import push_project_to_github

# Load environment variables from .env
load_dotenv()
github_token = os.environ.get("GITHUB_TOKEN")

# Setup Streamlit layout
st.set_page_config(page_title="Multi-Agent Software Developer", layout="wide")

st.title("Multi-Agent Software Developer")

# Initialize Graph
if "graph" not in st.session_state:
    graph, conn = build_graph()
    st.session_state["graph"] = graph
    # Standard stream thread configuration
    st.session_state["thread_config"] = {"configurable": {"thread_id": "1"}} 

st.markdown("Enter your product idea below and let the agents build it!")

user_prompt = st.text_area("What do you want to build?")

if st.button("Start Workflow") and user_prompt:
    if not os.environ.get("GROQ_API_KEY"):
        st.error("Please set your GROQ_API_KEY inside your .env file.")
    else:
        st.session_state["started"] = True
        with st.spinner("Planner agent is working..."):
            initial_state = {
                "user_prompt": user_prompt,
                "revision_count": {},
                "current_stage": "start",
                "status": "in_progress"
            }
            # Run graph
            for event in st.session_state["graph"].stream(initial_state, st.session_state["thread_config"]):
                pass
            st.rerun()

# Determine State and Checkpoint
graph = st.session_state.get("graph")
thread_config = st.session_state.get("thread_config")

if graph and thread_config:
    snapshot = graph.get_state(thread_config)
    
    if snapshot.next:
        # We are at an interrupt!
        next_node = snapshot.next[0]
        current_state = snapshot.values
        
        st.subheader("Human-In-The-Loop Checkpoint")
        
        if next_node == "human_review_plan":
            st.markdown("### Planner Output")
            plan = current_state.get("plan")
            if plan:
                for k, v in plan.model_dump().items():
                    st.markdown(f"**{str(k).title().replace('_', ' ')}**:\n\n{v}\n")                
            feedback = st.text_area("Provide feedback for revision (or leave empty to approve):", key="plan_feedback")
            
            col1, col2 = st.columns(2)
            if col1.button("Approve & Continue"):
                # Update state memory
                graph.update_state(thread_config, {"status": "approved", "human_feedback": None})
                with st.spinner("Architect agent is working..."):
                    for event in graph.stream(None, thread_config):
                        pass
                st.rerun()
                
            if col2.button("Reject & Revise"):
                graph.update_state(thread_config, {"status": "rejected", "human_feedback": feedback})
                with st.spinner("Replaying Planner agent..."):
                    for event in graph.stream(None, thread_config):
                        pass
                st.rerun()
                
        elif next_node == "human_review_architecture":
            st.markdown("### Architect Output")
            arch = current_state.get("architecture")
            if arch:
                for k, v in arch.model_dump().items():
                    st.markdown(f"**{str(k).title().replace('_', ' ')}**:\n\n{v}\n")                
            feedback = st.text_area("Provide feedback for revision (or leave empty to approve):", key="arch_feedback")
            
            col1, col2 = st.columns(2)
            if col1.button("Approve & Continue to Coding"):
                graph.update_state(thread_config, {"status": "approved", "human_feedback": None})
                with st.spinner("Coder agent is working..."):
                    for event in graph.stream(None, thread_config):
                        pass
                st.rerun()
                
            if col2.button("Reject & Revise Architecture"):
                graph.update_state(thread_config, {"status": "rejected", "human_feedback": feedback})
                with st.spinner("Replaying Architect agent..."):
                    for event in graph.stream(None, thread_config):
                        pass
                st.rerun()
    else:
        # Check if complete
        if snapshot.values and snapshot.values.get("current_stage") == "github_push":
            st.success("Workflow Complete!")
            
            # Prepare ZIP File in memory
            code_out = snapshot.values.get("code_output")
            if code_out:
                buffer = io.BytesIO()
                with zipfile.ZipFile(buffer, "w") as zf:
                    # Write README
                    zf.writestr("README.md", code_out.readme)
                    # Write generated files
                    for file in code_out.files:
                        zf.writestr(file.path, file.content)
                buffer.seek(0)
                
                # UI Layout for Completion Options
                st.markdown("### Export Project")
                col1, col2 = st.columns([1, 2])
                with col1:
                    st.download_button(
                        label="📦 Download as ZIP",
                        data=buffer,
                        file_name="project.zip",
                        mime="application/zip"
                    )
                with col2:
                    if st.button("🚀 Push to GitHub"):
                        st.session_state["show_github_form"] = True
                
                if st.session_state.get("show_github_form"):
                    with st.expander("GitHub Push Settings", expanded=True):
                        repo_name = st.text_input("Repository Name", value="my-agent-project")
                        visibility = st.selectbox("Visibility", ["Private", "Public"])
                        if st.button("Confirm Push"):
                            if not github_token:
                                st.error("Please set your GITHUB_TOKEN inside your .env file to push code.")
                            else:
                                with st.spinner("Creating repository and pushing code..."):
                                    try:
                                        repo_url = push_project_to_github(
                                            github_token=github_token,
                                            repo_name=repo_name,
                                            is_private=(visibility == "Private"),
                                            code_output=code_out
                                        )
                                        st.success(f"Successfully pushed project to [GitHub Repository]({repo_url})!")
                                    except Exception as e:
                                        st.error(f"Failed to push to GitHub: {e}")
                
                st.markdown("### Generated Code Output")
                st.markdown("#### README.md")
                st.code(code_out.readme, language="markdown")
                for file in code_out.files:
                    st.markdown(f"#### {file.path}")
                    st.code(file.content, language=file.language)
