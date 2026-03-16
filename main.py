import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
from streamlit_agraph import agraph, Node, Edge, Config as AgraphConfig
import io, zipfile, textwrap, json
from datetime import datetime
from config import Config
from openai_manager import OpenAIManager
from workflow_engine import WorkflowEngine
from template_library import PromptTemplateLibrary
from database import DatabaseManager
import uuid

# Initialize session state
if 'workflow_engine' not in st.session_state:
    st.session_state.workflow_engine = None
if 'current_workflow_id' not in st.session_state:
    st.session_state.current_workflow_id = None
if 'workflows' not in st.session_state:
    st.session_state.workflows = {}
if 'current_user_id' not in st.session_state:
    st.session_state.current_user_id = None

def initialize_managers():
    """Initialize all managers"""
    # Set default user ID
    st.session_state.current_user_id = "default_user"
    
    if 'openai_manager' not in st.session_state:
        st.markdown("### OpenAI API Setup")
        st.info("This app requires an OpenAI API key to access AI features. You can get one at: https://platform.openai.com/api-keys")
        
        # Use Config for API key, falling back to user input if not set
        api_key = Config.OPENAI_API_KEY or st.secrets.get("OPENAI_API_KEY") or st.text_input(
            "Enter OpenAI API Key",
            type="password",
            help="Your key will not be stored permanently"
        )
        if api_key:
            try:
                st.session_state.openai_manager = OpenAIManager(api_key, default_model=Config.OPENAI_DEFAULT_MODEL)
                try:
                    st.session_state.db_manager = DatabaseManager()
                    # Initialize database with current user
                    st.session_state.db_manager.init_db(st.session_state.current_user_id)
                    st.session_state.workflow_engine = WorkflowEngine(st.session_state.db_manager, st.session_state.openai_manager)
                    st.session_state.template_library = PromptTemplateLibrary(templates_dir=Config.TEMPLATES_DIR)
                    return True
                except Exception as e:
                    st.error(f"Database initialization error: {str(e)}")
                    return False
            except Exception as e:
                st.error(f"OpenAI API initialization error: {str(e)}")
                return False
    return 'openai_manager' in st.session_state

def main():
    # Initialize configuration
    try:
        config = Config.initialize()
    except Exception as e:
        st.error(f"Configuration error: {str(e)}")
        st.warning("Please check your environment variables and restart the application.")
        return
    
    st.set_page_config(page_title="PromptForge", page_icon="🔧", layout="wide")
    
    st.title("🔧 PromptForge")
    st.markdown("*An End-to-End Platform for Designing, Testing, and Deploying Prompt Workflows*")
    
    if not initialize_managers():
        st.warning("Please enter your OpenAI API key to continue.")
        return
    if 'db_manager' in st.session_state:
        st.session_state.db_manager.debug_database_connection()
    # Sidebar navigation
    st.sidebar.title("Navigation")
    menu_options = [
      "🏠 Home",
      "🧱 Workflow Builder",
      "📚 Template Library",
      "🔬 Model Comparison Lab",
      "🧪 Model Tester",
      "👥 Collaboration",
      "📤 Export & Deploy"
    ]
    # Navigation block:
    page = st.sidebar.selectbox("Choose a page", menu_options)
    if page == "🔬 Model Comparison Lab":
       show_model_comparison_lab()
    if page == "🏠 Home":
        show_home_page()
    elif page == "🧱 Workflow Builder":
        show_workflow_builder()
    elif page == "📚 Template Library":
        show_template_library()
    elif page == "🧪 Model Tester":
        show_model_tester()
    elif page == "👥 Collaboration":
        show_collaboration()
    elif page == "📤 Export & Deploy":
        show_export_deploy()

def show_home_page():
    """Home page with overview and getting started"""
    st.header("Welcome to PromptForge")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🚀 Getting Started")
        st.markdown("""
        1. **Create a Workflow**: Design your prompt chain in the Workflow Builder
        2. **Add Nodes**: Drag and drop prompt components
        3. **Test & Tune**: Experiment with different models and parameters
        4. **Deploy**: Export as API or script for production use
        """)
    
    with col2:
        st.subheader("📊 Your Workflows")
        workflows = st.session_state.workflow_engine.workflows
        if workflows:
            for wf_id, wf_data in workflows.items():
                st.write(f"• **{wf_data['name']}** - {len(wf_data['nodes'])} nodes")
        else:
            st.info("No workflows created yet. Start building in the Workflow Builder!")
    
    # Feature highlights
    st.subheader("✨ Key Features")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        **🧱 Visual Builder**
        - Drag & drop interface
        - Node connections
        - Branching logic
        """)
    
    with col2:
        st.markdown("""
        **🔁 Multi-Model Support**
        - GPT-3.5 & GPT-4
        - Parameter tuning
        """)
    
    with col3:
        st.markdown("""
        **📤 Easy Deployment**
        - API export
        - Script generation
        - FastAPI integration
        """)

def show_workflow_builder():
    """Workflow builder interface"""
    st.header("🧱 Workflow Builder")
    # Workflow management
    col1, col2 = st.columns([3, 1])
    with col1:
        st.subheader("Current Workflow")
        # Create new workflow
        with st.expander("Create New Workflow"):
            wf_name = st.text_input("Workflow Name")
            wf_description = st.text_area("Description")
            if st.button("Create Workflow"):
                if wf_name:
                    try:
                        wf_id = st.session_state.workflow_engine.create_workflow(wf_name, wf_description, [])
                        if wf_id:
                            st.session_state.current_workflow_id = wf_id
                            st.success(f"Workflow '{wf_name}' created!")
                            st.rerun()
                        else:
                            st.error("Failed to create workflow - check logs")
                    except Exception as e:
                        st.error(f"Workflow creation failed: {str(e)}")
    with col2:
        st.subheader("Workflow List")
        workflows = st.session_state.workflow_engine.workflows
        wf_id = st.session_state.get('current_workflow_id', None)
        if workflows:
            selected_wf = st.selectbox("Select Workflow", options=list(workflows.keys()), format_func=lambda x: workflows[x]['name'])
            col1, col2 = st.columns(2)
            with col1:
                if st.button("Load Workflow"):
                    try:
                        workflows = st.session_state.workflow_engine.workflows
                        if selected_wf in workflows:
                            st.session_state.current_workflow_id = selected_wf
                            st.rerun()
                        else:
                            st.error("Workflow not found")
                    except Exception as e:
                        st.error(f"Failed to load workflow: {str(e)}")
            with col2:
                if st.button("Delete Workflow", type="secondary"):
                    engine_has = selected_wf in st.session_state.workflow_engine.workflows
    # 2. Check in database
                    db_has = st.session_state.db_manager.get_workflow(selected_wf) is not None

                    if not engine_has and not db_has:
                        st.warning("Workflow not found or already deleted.")
                        if st.session_state.current_workflow_id == selected_wf:
                           st.session_state.current_workflow_id = None
                        st.rerun()
                    else:
                       try:
                          if engine_has:
                               st.session_state.workflow_engine.delete_workflow(selected_wf)
                          if db_has:
                             st.session_state.db_manager.delete_workflow(selected_wf)
                          if st.session_state.current_workflow_id == selected_wf:
                             st.session_state.current_workflow_id = None
                          st.success("Workflow deleted!")
                          st.rerun()
                       except ValueError as e:
                          st.warning(str(e))
                          if st.session_state.current_workflow_id == selected_wf:
                             st.session_state.current_workflow_id = None
                          st.rerun()
                       except Exception as e:
                          st.error(f"Failed to delete workflow: {e}")

    # Current workflow editor
    if st.session_state.current_workflow_id:
        workflows = st.session_state.workflow_engine.workflows
        if st.session_state.current_workflow_id in workflows:
            current_workflow = workflows[st.session_state.current_workflow_id]
            st.subheader(f"Editing: {current_workflow['name']}")
        else:
            st.warning(f"Selected workflow not found. It may have been deleted. Please select another workflow.")
            st.session_state.current_workflow_id = None
            st.rerun()

        # Add new node
        with st.expander("Add New Node"):
            col1, col2 = st.columns(2)
            with col1:
                node_type = st.selectbox("Node Type", ["prompt", "condition", "merge"])
                prompt_text = st.text_area("Prompt Template", placeholder="Enter your prompt here. Use {input} for chaining.", help="You MUST include {input} variable for workflow chaining")
            with col2:
                model = st.selectbox("Model", st.session_state.openai_manager.available_models)
                temperature = st.slider("Temperature", 0.0, 2.0, 0.7)
                max_tokens = st.slider("Max Tokens", 100, 4000, 1000)
            if st.button("Add Node"):
                # Defensive: always convert wf_id to string if it's a UUID object
                curr_wf_id = st.session_state.current_workflow_id
                if isinstance(curr_wf_id, uuid.UUID):
                    curr_wf_id = str(curr_wf_id)
                if not curr_wf_id or not isinstance(curr_wf_id, str) or not curr_wf_id.strip():
                    st.error("No workflow selected/created. Please select or create a workflow above.")
                elif not prompt_text:
                    st.warning("Please enter a prompt.")
                elif node_type == "prompt" and "{input}" not in prompt_text:
                    st.warning("Prompt nodes should contain {input} variable for chaining.")
                else:
                    try:
                        node_id = st.session_state.workflow_engine.add_node(
                            curr_wf_id,  
                            node_type, prompt_text, model,
                            temperature=temperature, max_tokens=max_tokens
                        )
                        if node_id:
                            st.success(f"Node added with ID: {node_id[:8]}")
                            st.rerun()
                        else:
                            st.error("Failed to add node - check logs")
                    except Exception as e:
                        st.error(f"Node addition failed: {str(e)}")

        # Display current nodes
        st.subheader("Workflow Nodes")
        nodes = current_workflow['nodes']
        if nodes:
            for i, node in enumerate(nodes):
                with st.expander(f"Node {i+1}: {node['type']} ({node['id'][:8]}):"):
                    col1, col2 = st.columns([4,1])
                    with col1:
                        edited_prompt = st.text_area(
                            "Prompt", value=node['prompt'], key=f"edit_{node['id']}",
                            help="Use {variable} syntax for template variables"
                        )
                    with col2:
                        # -- DEFENSIVE: ensure workflow ID is a string and not None --
                        curr_wf_id = st.session_state.current_workflow_id
                        if isinstance(curr_wf_id, uuid.UUID):
                            curr_wf_id = str(curr_wf_id)
                        if st.button("Delete", key=f"delete_{node['id']}"):
                            if not curr_wf_id or not isinstance(curr_wf_id, str) or not curr_wf_id.strip():
                                st.error("No workflow selected. Please select or create a workflow above.")
                            else:
                                st.session_state.workflow_engine.delete_node(
                                    curr_wf_id,
                                    node['id']
                                )
                                st.rerun()
                    if edited_prompt != node['prompt']:
                        curr_wf_id = st.session_state.current_workflow_id
                        if isinstance(curr_wf_id, uuid.UUID):
                            curr_wf_id = str(curr_wf_id)
                        if not curr_wf_id or not isinstance(curr_wf_id, str) or not curr_wf_id.strip():
                            st.error("No workflow selected. Cannot update node.")
                        else:
                            st.session_state.workflow_engine.update_node(
                                curr_wf_id,
                                node['id'],
                                {'prompt': edited_prompt}
                            )
                            st.rerun()
                    st.write(f"Model: {node['model']}")
                    st.write(f"Temperature: {node['temperature']}")
                    st.write(f"Max Tokens: {node['max_tokens']}")
        else:
            st.info("No nodes added yet. Add your first node above!")

        # Test workflow
        st.subheader("Test Workflow")
        test_input = st.text_area("Test Input", placeholder="Enter test data here...")
        wf_id = st.session_state.get('current_workflow_id', None)
        wf_id_str = str(wf_id) if wf_id else ""
        if st.button("Execute Workflow"):
            if not wf_id_str:
                st.error("Please select or create a workflow first.")
            elif not (isinstance(test_input, str) and test_input.strip()):
                st.error("Please enter some test input data before executing workflow.")
            else:
                with st.spinner("Executing workflow..."):
                    try:
                        results = st.session_state.workflow_engine.execute_workflow(
                            wf_id_str, test_input
                        )
                        st.subheader("Results")
                        if results:
                            for node_id, result in results.items():
                                with st.expander(f"Node {node_id[:8]} Details"):
                                    st.write("### Input")
                                    st.text(result.get('input', 'No input'))
                                    st.write("### Output")
                                    st.text(result.get('output', 'No output'))
                                    st.write("### Processing Time")
                                    st.text(f"{result.get('processing_time', 0):.2f} seconds")
                        else:
                            st.error("No results returned from workflow execution")
                    except Exception as e:
                        st.error(f"Workflow execution failed: {str(e)}")
    else:
        st.info("No workflow selected. Please select or create a workflow.")

def show_template_library():
    """Template library interface"""
    st.header("📚 Template Library")
    
    tab1, tab2 = st.tabs(["Workflow Builder Templates", "Model Testing Templates"])
    
    templates = st.session_state.template_library.get_all_templates()
    
    with tab1:
        st.subheader("Workflow Builder Templates")
        workflow_templates = {k:v for k,v in templates.items() if v['category'] == 'workflow'}
        
        if not workflow_templates:
            st.info("No workflow templates available")
        else:
            for template_id, template_data in workflow_templates.items():
                with st.expander(f"{template_data['name']}"):
                    st.write(template_data['description'])
                    st.code(template_data['prompt'])
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        if st.button(f"Use in Workflow", key=f"use_wf_{template_id}"):
                            curr_wf_id = st.session_state.current_workflow_id
        # Defensive: always convert to string if UUID
                            if isinstance(curr_wf_id, uuid.UUID):
                               curr_wf_id = str(curr_wf_id)
                            if not curr_wf_id or not isinstance(curr_wf_id, str) or not curr_wf_id.strip():
                               st.warning("Please create or select a workflow first")
                            else:
                               node_id = st.session_state.workflow_engine.add_node(
                                 curr_wf_id,
                                 "prompt",
                                 template_data['prompt'],
                                 st.session_state.openai_manager.default_model
                               )
                               st.success(f"Template added as node: {node_id[:8]}")
                               st.rerun()
                    with col2:
                        if st.button(f"Delete", key=f"delete_wf_{template_id}"):
                            st.session_state.template_library.delete_template(template_id)
                            st.success("Template deleted")
                            st.rerun()

        # Add template form
        with st.expander("Add New Workflow Template"):
            with st.form("add_workflow_template"):
                name = st.text_input("Template Name")
                prompt = st.text_area("Prompt Template (use {variables})")
                description = st.text_area("Description")
                
                if st.form_submit_button("Add Template"):
                    if name and prompt:
                        template_data = {
                            "id": str(uuid.uuid4()),
                            "name": name,
                            "category": "workflow",
                            "prompt": prompt,
                            "description": description
                        }
                        st.session_state.template_library.add_custom_template(
                            template_data['id'], template_data
                        )
                        st.success("Template added!")
                        st.rerun()
    
    with tab2:
        st.subheader("Model Testing Templates")
        model_templates = {k:v for k,v in templates.items() if v['category'] != 'workflow'}
        
        if not model_templates:
            st.info("No model testing templates available")
        else:
            for template_id, template_data in model_templates.items():
                with st.expander(f"{template_data['name']} - {template_data['category']}"):
                    st.write(template_data['description'])
                    st.code(template_data['prompt'])
                    
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        if st.button(f"Add to Tester", key=f"tester_{template_id}"):
                            st.session_state.model_tester_prompt = template_data['prompt']
                            st.session_state.current_page = "🧪 Model Tester"
                            st.session_state.template_added_to = "tester"  # More specific flag
                            st.rerun()
                    with col2:
                        if st.button(f"Add to Comparison", key=f"compare_{template_id}"):
                           st.session_state.comparison_prompt = template_data['prompt']
                           st.session_state.current_page = "🔬 Model Comparison Lab"
                           st.rerun()  # This reruns the app and switches the page!

                    with col3:
                        if st.button(f"Delete", key=f"delete_mt_{template_id}"):
                            st.session_state.template_library.delete_template(template_id)
                            st.success(f"Template deleted")
                            st.rerun()

        # Add template form
        with st.expander("Add New Model Testing Template"):
            with st.form("add_model_template"):
                name = st.text_input("Template Name")
                category = st.selectbox("Category", ["general", "domain", "task"])
                prompt = st.text_area("Prompt Template")
                description = st.text_area("Description")
                
                if st.form_submit_button("Add Template"):
                    if name and prompt:
                        template_data = {
                            "id": str(uuid.uuid4()),
                            "name": name,
                            "category": category,
                            "prompt": prompt,
                            "description": description
                        }
                        st.session_state.template_library.add_custom_template(
                            template_data['id'], template_data
                        )
                        st.success("Template added!")
                        st.rerun()

def show_model_comparison_lab():
    """Direct model comparison interface"""
    st.header("🔬 Model Comparison Lab")
    st.markdown("Compare responses from different models using the same prompt")

    # Initialize and sync prompt in session state
    if 'comparison_prompt' not in st.session_state:
        st.session_state['comparison_prompt'] = ''
    prompt = st.text_area(
        "Enter the prompt you want to compare across models:",
        value=st.session_state['comparison_prompt'],
        key='comparison_prompt_text_area',
        height=100
    )
    st.session_state['comparison_prompt'] = prompt  # Sync prompt edits

    # Model selection
    selected_models = st.multiselect(
        "Select models to compare (choose 2 or more)",
        st.session_state.openai_manager.available_models,
        default=st.session_state.openai_manager.available_models[:2]
    )
    
    # Shared parameters
    col1, col2 = st.columns(2)
    with col1:
        temperature = st.slider("Temperature", 0.0, 2.0, 0.7)
    with col2:
        max_tokens = st.slider("Max Tokens", 100, 4000, 1000)

    # Button to launch comparison
    compare_button = st.button("Compare Models", type="primary")

    # Validate input before proceeding
    if not prompt.strip():
        st.info("Please select a template or enter a prompt to begin comparison.")
        return
    if len(selected_models) < 2:
        st.warning("Please select at least 2 models to compare")
        return

    # Run comparison and persist results across reruns
    if compare_button:
        with st.spinner("Generating responses..."):
            results = []
            for model in selected_models:
                response = st.session_state.openai_manager.execute_prompt(
                    prompt,
                    model,
                    temperature=temperature,
                    max_tokens=max_tokens
                )
                results.append({
                    'model': model,
                    'response': response,
                    'length': len(response),
                    'word_count': len(response.split()),
                    'avg_word_length': round(len(response) / len(response.split()), 2) if response else 0
                })
            st.session_state.comparison_results = results  # Save to session state

    # Retrieve results (after compute, or post-reload)
    results = st.session_state.get("comparison_results")

    if results:
        st.subheader("Responses")
        cols = st.columns(len(results))
        for i, result in enumerate(results):
            with cols[i]:
                st.subheader(f"{result['model']}")
                st.text_area("Output", result['response'], height=300, disabled=True, key=f"output_{i}")

        st.subheader("Comparison Metrics")
        metrics = st.columns(3)
        with metrics[0]:
            st.write("**Response Length**")
            for result in results:
                st.metric(result['model'], result['length'])
        with metrics[1]:
            st.write("**Word Count**")
            for result in results:
                st.metric(result['model'], result['word_count'])
        with metrics[2]:
            st.write("**Avg Word Length**")
            for result in results:
                st.metric(result['model'], result['avg_word_length'])

def show_model_tester():
    """Model testing interface"""
    st.header("🧪 Model Tester")
    
    # Initialize session state if needed
    if 'model_tester_prompt' not in st.session_state:
        st.session_state.model_tester_prompt = ''
    
    # Clear comparison prompt if we added to tester
    if st.session_state.get('template_added_to') == 'tester':
        st.session_state.comparison_prompt = ''
    
    # Input section
    st.subheader("Input")
    prompt = st.text_area(
        "Enter your prompt:",
        value=st.session_state.get('model_tester_prompt', ''),
        key='model_tester_text_area'
    )
    
    col1, col2, col3 = st.columns(3)
    with col1:
        model = st.selectbox("Model", st.session_state.openai_manager.available_models)
    with col2:
        temperature = st.slider("Temperature", 0.0, 2.0, 0.7)
    with col3:
        max_tokens = st.slider("Max Tokens", 100, 4000, 1000)
    
    if st.button("Test") and prompt:
        with st.spinner("Generating response..."):
            response = st.session_state.openai_manager.execute_prompt(
                prompt,
                model,
                temperature=temperature,
                max_tokens=max_tokens
            )
            
            st.subheader("Response")
            st.write(response)
def show_collaboration():
    """Collaboration interface with team features, comments, history and tagging"""
    st.header("👥 Collaboration")
    
    if not hasattr(st.session_state, 'db_manager'):
        st.warning("Database not initialized - please restart the application")
        return
        
        
    tab1, tab2, tab3, tab4 = st.tabs([
        "👥 Teams",
        "💬 Comments",
        "🕒 History",
        "🏷️ Tags & Cloning"
    ])
    
    with tab1:
        st.subheader("Team Management")
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("### Create New Team")
            team_name = st.text_input("Team Name")
            if st.button("Create Team"):
                if team_name:
                    team_id = st.session_state.db_manager.create_team(team_name, st.session_state.current_user_id)
                    st.success(f"Team '{team_name}' created!")
        
        with col2:
            st.write("### Invite Members")
            teams = st.session_state.db_manager.get_teams_for_user(st.session_state.current_user_id)
            if teams:
                team_options = {team.name: team.id for team in teams}
                selected_team_name = st.selectbox("Select Team", list(team_options.keys()))
                selected_team_id = team_options[selected_team_name]
            else:
                st.info("No teams available. Create one first.")
                selected_team_id = None
                selected_team_name=None
            email = st.text_input("Member Email")
            role = st.selectbox("Role", ["member", "admin"])
            send_invite = st.button("Send Invite")
            if send_invite:
                if not selected_team_id or not selected_team_name:
                    st.warning("Please select or create a team first")
                elif not email:
                    st.warning("Please enter an email.")
                else:
                    from mail_service_smtp import SMTPMailer
                    mailer = SMTPMailer()
                    token = st.session_state.db_manager.create_invitation(
                        selected_team_id, 
                        selected_team_name,    # (always UUID, never blank!)
                        email,
                        role
                    )
                    if token:
                        accept_url = f"http://localhost:8000/accept-invite?token={token}"
                        # Option 1: Normal server-side mail
                        send_ok = mailer.send_invitation(email, selected_team_name, accept_url)
                        if send_ok:
                            st.success(f"Invite sent to {email}")
                        else:
                            st.error("Failed to send invitation email. Check SMTP settings.")

                        # Option 2: OPEN MAIL APP via mailto on invite!
                        mailto_link = (
                            f"mailto:{email}"
                            f"?subject=Invitation to join {selected_team_name} on PromptForge"
                            f"&body=Hi,%0D%0A%0D%0AYou've been invited to join the team '{selected_team_name}' on PromptForge."
                            f"%0D%0AClick the following link to accept your invitation:%0D%0A{accept_url}%0D%0A"
                        )
                        st.markdown(
                            f"[📧 Open Mail App and send invite manually]({mailto_link})",
                            unsafe_allow_html=True
                        )
                        st.info("Alternatively, you can copy and share the invite link manually above.")
                    else:
                        st.error("Failed to create invitation in database")
    
    with tab2:
     st.subheader("Comments")
    
    # Check if workflow is selected
     current_workflow_id = st.session_state.get('current_workflow_id')
     if not current_workflow_id:
        st.info("Please select a workflow to view and add comments.")
     else:
        # Comments functionality here
        
      try:
        # Display existing comments
        comments = st.session_state.db_manager.get_comments("workflow", str(current_workflow_id))
        
        if comments:
            st.write("**Existing Comments:**")
            for comment in comments:
                with st.container():
                    st.markdown(f"**{comment['user_id']}** - {comment['created_at'].strftime('%Y-%m-%d %H:%M')}")
                    st.write(comment['content'])
                    st.markdown("---")
        else:
            st.info("No comments yet. Be the first to add one!")
        
        # Add new comment section
        st.write("**Add New Comment:**")
        new_comment = st.text_area("Your comment:", key="new_comment_input")
        
        if st.button("Post Comment", key="post_comment_btn"):
            if new_comment.strip():
                try:
                    st.session_state.db_manager.add_comment(
                        new_comment.strip(),
                        st.session_state.current_user_id,
                        "workflow",
                        str(current_workflow_id)  # Ensure string conversion
                    )
                    
                    # Add to history
                    st.session_state.db_manager.add_history_entry(
                        "commented_on",
                        "workflow", 
                        str(current_workflow_id),
                        st.session_state.current_user_id,
                        {"comment_preview": new_comment[:50] + "..." if len(new_comment) > 50 else new_comment}
                    )
                    
                    st.success("Comment added successfully!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Failed to add comment: {str(e)}")
            else:
                st.warning("Please enter a comment before posting.")
                
      except Exception as e:
        st.error(f"Error loading comments: {str(e)}")

    with tab3:
     st.subheader("History")
    
     try:
        history = st.session_state.db_manager.get_history(limit=100)
        
        if history:
            st.write("**Recent Activity:**")
            for entry in history:
                with st.container():
                    # Format timestamp
                    timestamp_str = entry['timestamp'].strftime('%Y-%m-%d %H:%M:%S')
                    
                    # Create readable action description
                    action_desc = f"{entry['user_id']} {entry['action']} {entry['entity_type']}"
                    if entry.get('details'):
                        if 'comment_preview' in entry['details']:
                            action_desc += f": {entry['details']['comment_preview']}"
                    
                    st.write(f"**{timestamp_str}** - {action_desc}")
                    
                st.markdown("---")
        else:
            st.info("No history entries found.")
            
     except Exception as e:
        st.error(f"Error loading history: {str(e)}")

    with tab4:
     st.subheader("Tags & Cloning")
     st.write("### Workflow Selection")
     workflows = st.session_state.workflow_engine.workflows

     if workflows and len(workflows) > 0:
        workflow_ids = list(workflows.keys())
        workflow_names = [workflows[wf_id]['name'] for wf_id in workflow_ids]
        
        # Convert UUIDs to strings to prevent slicing errors
        workflow_ids_str = [str(wf_id) for wf_id in workflow_ids]
        
        # Create selectbox for workflow selection
        selected_workflow_index = st.selectbox(
            "Choose a workflow to work with:",
            range(len(workflow_ids)),
            format_func=lambda i: f"{workflow_names[i]} ({workflow_ids_str[i][:8]})",  # Use string version for slicing
            key="tags_workflow_selector"
        )
        
        if selected_workflow_index is not None:
            # Update session state with selected workflow (original UUID)
            st.session_state.current_workflow_id = workflow_ids[selected_workflow_index]
            selected_workflow = workflows[workflow_ids[selected_workflow_index]]
            st.success(f"✅ Selected: {selected_workflow['name']}")
     else:
        st.warning("No workflows available. Create a workflow first in the Workflow Builder tab.")
        st.session_state.current_workflow_id = None

     st.markdown("---")
     st.write("### 🏷️ Tag Management")
     try:
            tags = st.session_state.db_manager.get_tags()
            if tags:
                st.write("**Existing Tags:**")
                
                # Create a visual tag display
                tag_cols = st.columns(min(len(tags), 4))
                for i, tag in enumerate(tags):
                    col_idx = i % 4
                    with tag_cols[col_idx]:
                        # Display tag with color background
                        st.markdown(
                            f"""<div style="
                                background-color: {tag['color']};
                                color: white;
                                padding: 5px 10px;
                                border-radius: 15px;
                                text-align: center;
                                margin: 2px;
                                font-size: 12px;
                                text-shadow: 1px 1px 1px rgba(0,0,0,0.5);
                            ">{tag['name']}</div>""",
                            unsafe_allow_html=True
                        )
                
                # Tag management buttons
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("🔄 Refresh Tags", key="refresh_tags_btn"):
                        st.rerun()
                
                with col2:
                    # Delete tag functionality
                    tag_to_delete = st.selectbox(
                        "Delete Tag:", 
                        [t['name'] for t in tags], 
                        key="delete_tag_select"
                    )
                    if st.button("🗑️ Delete Selected Tag", key="delete_tag_btn"):
                        tag = next((t for t in tags if t['name'] == tag_to_delete), None)
                        if tag:
                            try:
                                st.session_state.db_manager.delete_tag(tag['id'])
                                st.success(f"Tag '{tag_to_delete}' deleted!")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Failed to delete tag: {str(e)}")
            else:
                st.info("No tags created yet. Create your first tag below!")
                
     except Exception as e:
            st.error(f"Error loading tags: {str(e)}")
        
        # Create new tag section
     st.write("**Create New Tag:**")
     col1, col2, col3 = st.columns([2, 1, 1])
        
     with col1:
            tag_name = st.text_input("Tag Name", key="tag_name_input")
     with col2:
            tag_color = st.color_picker("Color", "#FF5733", key="tag_color_picker")
     with col3:
            st.write("")  # Spacer
            st.write("")  # Spacer
            if st.button("➕ Create", key="create_tag_btn"):
                if tag_name.strip():
                    try:
                        st.session_state.db_manager.create_tag(tag_name.strip(), tag_color)
                        st.success(f"Tag '{tag_name}' created!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Failed to create tag: {str(e)}")
                else:
                    st.warning("Please enter a tag name")
        
        # Show color preview
     if tag_name.strip():
            st.markdown(
                f"""<div style="
                    background-color: {tag_color};
                    color: white;
                    padding: 5px 10px;
                    border-radius: 15px;
                    text-align: center;
                    margin: 5px 0;
                    font-size: 12px;
                    text-shadow: 1px 1px 1px rgba(0,0,0,0.5);
                    width: fit-content;
                ">Preview: {tag_name.strip()}</div>""",
                unsafe_allow_html=True
            )
        
     st.markdown("---")
        
        # Tag Application and Workflow Operations
     col1, col2 = st.columns(2)
        
     with col1:
            st.write("### Apply Tags to Workflow")
            current_workflow_id = st.session_state.get('current_workflow_id')
            
            if current_workflow_id:
                try:
                    tags = st.session_state.db_manager.get_tags()
                    if tags:
                        # Show currently applied tags
                        current_tags = st.session_state.db_manager.get_tags_for_entity(
                            "workflow", str(current_workflow_id)
                        )
                        
                        if current_tags:
                            st.write("**Currently Applied:**")
                            for tag in current_tags:
                                st.markdown(
                                    f"""<div style="
                                        background-color: {tag['color']};
                                        color: white;
                                        padding: 3px 8px;
                                        border-radius: 10px;
                                        display: inline-block;
                                        margin: 2px;
                                        font-size: 11px;
                                        text-shadow: 1px 1px 1px rgba(0,0,0,0.5);
                                    ">{tag['name']}</div>""",
                                    unsafe_allow_html=True
                                )
                        
                        # Tag selection interface
                        selected_tags = st.multiselect(
                            "Select tags to apply:",
                            [t['name'] for t in tags],
                            default=[t['name'] for t in current_tags] if current_tags else [],
                            key="tag_multiselect"
                        )
                        
                        if st.button("💾 Save Tag Selection", key="apply_tags_btn"):
                            workflow_id_str = str(current_workflow_id)
                            try:
                                # Clear existing tags
                                st.session_state.db_manager.clear_entity_tags("workflow", workflow_id_str)
                                
                                # Apply selected tags
                                success_count = 0
                                for tag_name in selected_tags:
                                    tag = next((t for t in tags if t['name'] == tag_name), None)
                                    if tag:
                                        st.session_state.db_manager.tag_entity(
                                            tag['id'], "workflow", workflow_id_str
                                        )
                                        success_count += 1
                                
                                st.success(f"Applied {success_count} tag(s) to workflow!")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Failed to apply tags: {str(e)}")
                    else:
                        st.info("No tags available. Create tags first!")
                        
                except Exception as e:
                    st.error(f"Error loading tags: {str(e)}")
            else:
                st.info("👆 Select a workflow above to apply tags")
        
     with col2:
            st.write("### Clone Workflow")
            current_workflow_id = st.session_state.get('current_workflow_id')
            
            if current_workflow_id:
                try:
                    workflow = st.session_state.db_manager.get_workflow(str(current_workflow_id))
                    if workflow:
                        st.info(f"Cloning: {workflow.name}")
                        new_name = st.text_input("New Workflow Name", key="clone_name_input")
                        copy_tags = st.checkbox("Copy tags to cloned workflow", value=True)
                        
                        if st.button("📋 Clone Workflow", key="clone_workflow_btn"):
                            try:
                                clone_name = new_name.strip() or f"Copy of {workflow.name}"
                                new_workflow = st.session_state.db_manager.create_workflow(
                                    clone_name, workflow.description, workflow.nodes
                                )
                                
                                # Copy tags if requested
                                if copy_tags:
                                    original_tags = st.session_state.db_manager.get_tags_for_entity(
                                        "workflow", str(current_workflow_id)
                                    )
                                    for tag in original_tags:
                                        st.session_state.db_manager.tag_entity(
                                            tag['id'], "workflow", str(new_workflow.id)
                                        )
                                
                                st.success(f"Workflow cloned as '{new_workflow.name}'!")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Failed to clone workflow: {str(e)}")
                    else:
                        st.error("Selected workflow not found in database")
                except Exception as e:
                    st.error(f"Failed to load workflow: {str(e)}")
            else:
                st.info("👆 Select a workflow above to clone it")


def build_python_script(workflow_code: str) -> bytes:
    """Return a .py file that can be downloaded."""
    script = f'''\
    # Auto-generated on {datetime.utcnow().isoformat()}Z
    # ------------------------------------------------------------
    import json
    import argparse

    # --- BEGIN WORKFLOW CODE ------------------------------------
    {workflow_code}
    # --- END WORKFLOW CODE --------------------------------------

    if __name__ == "__main__":
        parser = argparse.ArgumentParser()
        parser.add_argument("--input", required=True,
                            help="Path to JSON file with model inputs")
        args = parser.parse_args()
        data = json.load(open(args.input))
        print(predict(data))
    '''
    return textwrap.dedent(script).encode()

def build_fastapi_app(workflow_code: str) -> bytes:
    """Return a FastAPI micro-service ready for Uvicorn."""
    app_code = f'''\
    # Auto-generated on {datetime.utcnow().isoformat()}Z
    from fastapi import FastAPI
    from pydantic import BaseModel
    import uvicorn
    # --- BEGIN WORKFLOW CODE ------------------------------------
    {workflow_code}
    # --- END WORKFLOW CODE --------------------------------------

    class InputSchema(BaseModel):
        data: dict

    app = FastAPI()

    @app.post("/predict")
    async def predict_endpoint(payload: InputSchema):
        return {{ "prediction": predict(payload.data) }}

    if __name__ == "__main__":
        uvicorn.run("app:app", host="0.0.0.0", port=8000)
    '''
    return textwrap.dedent(app_code).encode()

def build_docker_bundle(workflow_code: str) -> bytes:
    """Return a ZIP file containing app.py, requirements.txt, Dockerfile."""
    mem_zip = io.BytesIO()
    with zipfile.ZipFile(mem_zip, "w") as zf:
        zf.writestr("app.py", build_fastapi_app(workflow_code))
        zf.writestr("requirements.txt", "fastapi\nuvicorn\npydantic\n")
        dockerfile = """\
        FROM python:3.11-slim
        WORKDIR /app
        COPY requirements.txt .
        RUN pip install --no-cache-dir -r requirements.txt
        COPY app.py .
        CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
        """
        zf.writestr("Dockerfile", textwrap.dedent(dockerfile))
    mem_zip.seek(0)
    return mem_zip.read()

# ------------------------------------------------------------------
# Main panel ───────────────────────────────────────────────────────
# ------------------------------------------------------------------
def show_export_deploy():
    """Export and deploy workflows as JSON, script, or an API stub."""
    st.header("📤 Export & Deploy")
    workflows = st.session_state.workflow_engine.workflows
    curr_wf_id = st.session_state.get('current_workflow_id')
    if not workflows or not curr_wf_id or curr_wf_id not in workflows:
        st.warning("Please select or create a workflow in the Workflow Builder before exporting or deploying.")
        return

    workflow = workflows[curr_wf_id]
    st.subheader(f"Export/Deploy: {workflow['name']}")

    # 1. Export as JSON
    st.write("### Export Workflow as JSON")
    wf_json = json.dumps(workflow, indent=2)
    st.download_button(
        label="Download workflow as JSON",
        data=wf_json,
        file_name=f"{workflow['name'].replace(' ', '_')}.json",
        mime="application/json"
    )

    # 2. Export as Standalone Python Script
    st.write("### Export as Standalone Python Script")
    py_script = f"""\

import openai
import os

workflow = {json.dumps(workflow, indent=4)}

def predict(x):
    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key:
        raise RuntimeError("Set the OPENAI_API_KEY environment variable to run this script.")
    client = openai.OpenAI(api_key=api_key)
    value = x['input'] if isinstance(x, dict) and 'input' in x else x
    outputs = []
    for node in workflow['nodes']:
        if node['type'] == "prompt":
            prompt_string = node['prompt'].format(input=value)
            chat_response = client.chat.completions.create(
                model=node['model'],
                messages=[{{"role": "user", "content": prompt_string}}],
                max_tokens=node['max_tokens'],
                temperature=node['temperature']
            )
            value = chat_response.choices[0].message.content.strip()
            outputs.append({{
                "node_id": node['id'],
                "prompt": node['prompt'],
                "output": value
            }})
    return outputs


if __name__ == "__main__":
    input_text = input("Enter input: ")
    node_outputs = predict({{"input": input_text}})
    for i, out in enumerate(node_outputs):
        print(f"\\nNode {{i+1}}:")
        print(f"Prompt: {{out['prompt']}}")
        print(f"Output:\\n{{out['output']}}\\n")
"""
    st.download_button(
        label="Download as Python Script",
        data=py_script,
        file_name=f"{workflow['name'].replace(' ', '_')}_script.py",
        mime="text/x-python"
    )

    # 3. Export as FastAPI microservice
    st.write("### Export as FastAPI API Server")
    fastapi_code = f"""\

from fastapi import FastAPI
from pydantic import BaseModel
import uvicorn
import openai
import os

workflow = {json.dumps(workflow, indent=2)}

def predict(x):
    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key:
        raise RuntimeError("Set the OPENAI_API_KEY environment variable to run this script.")
    client = openai.OpenAI(api_key=api_key)
    value = x['input'] if isinstance(x, dict) and 'input' in x else x
    outputs = []
    for node in workflow['nodes']:
        if node['type'] == "prompt":
            prompt_string = node['prompt'].format(input=value)
            chat_response = client.chat.completions.create(
                model=node['model'],
                messages=[{{"role": "user", "content": prompt_string}}],
                max_tokens=node['max_tokens'],
                temperature=node['temperature']
            )
            value = chat_response.choices[0].message.content.strip()
            outputs.append({{
                "node_id": node['id'],
                "prompt": node['prompt'],
                "output": value
            }})
    return outputs

class InputSchema(BaseModel):
    data: dict

app = FastAPI()
@app.post("/predict")
async def predict_endpoint(payload: InputSchema):
    return {{"prediction": predict(payload.data)}}

if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=8000)
"""
    st.download_button(
        label="Download as FastAPI Server Script",
        data=fastapi_code,
        file_name=f"{workflow['name'].replace(' ', '_')}_fastapi.py",
        mime="text/x-python"
    )
    st.info(
        "After download, set your OPENAI_API_KEY environment variable.\n"
        "Run FastAPI code with: uvicorn <filename>:app --reload\n"
        "For the script, run with python <filename>."
    )



if __name__ == "__main__":
    main()