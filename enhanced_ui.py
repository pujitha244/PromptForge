
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from datetime import datetime, timedelta
from monitoring import PerformanceMonitor
from config import Config

def show_performance_dashboard():
    """Performance monitoring dashboard with enhanced UI"""
    st.set_page_config(layout="wide")
    
    # Custom CSS for better styling
    st.markdown("""
    <style>
        .metric-card {
            border-radius: 10px;
            padding: 15px;
            background-color: #f8f9fa;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        .metric-title {
            font-size: 14px;
            color: #6c757d;
        }
        .metric-value {
            font-size: 24px;
            font-weight: bold;
            color: #212529;
        }
    </style>
    """, unsafe_allow_html=True)
    
    st.header("📊 Performance Dashboard", divider="rainbow")
    
    if 'performance_monitor' not in st.session_state:
        st.session_state.performance_monitor = PerformanceMonitor()
    
    monitor = st.session_state.performance_monitor
    
    # Overview metrics with improved layout
    st.subheader("Key Metrics")
    col1, col2, col3, col4, col5 = st.columns(5)
    
    summary = monitor.get_metrics_summary()
    
    def metric_card(title, value, delta=None):
        return f"""
        <div class="metric-card">
            <div class="metric-title">{title}</div>
            <div class="metric-value">{value}</div>
        </div>
        """
    
    with col1:
        st.markdown(metric_card("Total Executions", summary.get('total_executions', 0)), unsafe_allow_html=True)
    
    with col2:
        success_rate = summary.get('success_rate', 0)
        st.markdown(metric_card("Success Rate", f"{success_rate:.1%}"), unsafe_allow_html=True)
    
    with col3:
        avg_time = summary.get('avg_execution_time', 0)
        st.markdown(metric_card("Avg Time", f"{avg_time:.2f}s"), unsafe_allow_html=True)
    
    with col4:
        total_tokens = summary.get('total_input_tokens', 0) + summary.get('total_output_tokens', 0)
        st.markdown(metric_card("Total Tokens", f"{total_tokens:,}"), unsafe_allow_html=True)
        
    with col5:
        error_rate = 1 - success_rate if success_rate else 0
        st.markdown(metric_card("Error Rate", f"{error_rate:.1%}"), unsafe_allow_html=True)
    
    # Time range selector
    st.subheader("Time Range")
    time_range = st.selectbox("Select time range",
                            ["Last hour", "Last 24 hours", "Last 7 days", "All time"],
                            index=2)
    
    # Filter metrics based on time range
    now = datetime.now()
    if time_range == "Last hour":
        cutoff = now - timedelta(hours=1)
    elif time_range == "Last 24 hours":
        cutoff = now - timedelta(days=1)
    elif time_range == "Last 7 days":
        cutoff = now - timedelta(days=7)
    else:
        cutoff = datetime.min
    
    filtered_metrics = [m for m in monitor.metrics if m.timestamp >= cutoff]
    
    # Charts
    if filtered_metrics:
        # Create dataframe from filtered metrics
        df = pd.DataFrame([{
            'timestamp': m.timestamp,
            'execution_time': m.execution_time,
            'workflow_id': m.workflow_id,
            'success': m.success,
            'model': m.model
        } for m in filtered_metrics])
        
        # Execution metrics in tabs
        st.subheader("Execution Metrics")
        tab1, tab2, tab3 = st.tabs(["Execution Time", "Success Rate", "Model Usage"])
        
        with tab1:
            fig = px.line(df, x='timestamp', y='execution_time',
                         color='workflow_id',
                         title="Execution Time Over Time",
                         template="plotly_white",
                         labels={'execution_time': 'Time (seconds)'},
                         hover_data=['model'])
            fig.update_layout(
                hovermode="x unified",
                plot_bgcolor='rgba(0,0,0,0)',
                yaxis_title="Execution Time (seconds)"
            )
            st.plotly_chart(fig, use_container_width=True)
        
        with tab2:
            success_df = df.groupby('workflow_id')['success'].mean().reset_index()
            fig = px.bar(success_df, x='workflow_id', y='success',
                        title="Success Rate by Workflow",
                        labels={'success': 'Success Rate', 'workflow_id': 'Workflow'},
                        color='workflow_id',
                        text_auto='.1%')
            fig.update_layout(
                yaxis_tickformat=".0%",
                yaxis_range=[0, 1.1]
            )
            st.plotly_chart(fig, use_container_width=True)
        
        with tab3:
            model_dist = df['model'].value_counts().to_dict()
            if model_dist:
                fig = px.pie(values=list(model_dist.values()),
                            names=list(model_dist.keys()),
                            title="Model Usage Distribution",
                            hole=0.3)
                st.plotly_chart(fig, use_container_width=True)
        
        # Recent executions table with improved styling
        st.subheader("Recent Executions")
        st.dataframe(
            df.sort_values('timestamp', ascending=False).head(10),
            column_config={
                "timestamp": "Time",
                "workflow_id": "Workflow",
                "execution_time": st.column_config.NumberColumn("Time (s)", format="%.2f"),
                "success": st.column_config.CheckboxColumn("Success"),
                "model": "Model"
            },
            hide_index=True,
            use_container_width=True
        )
    
    else:
        st.info("No execution metrics available yet. Run some workflows to see performance data.")

def show_advanced_workflow_builder():
    """Advanced workflow builder with conditional logic"""
    st.header("🧱 Advanced Workflow Builder")
    
    # Workflow canvas with more sophisticated node types
    node_types = {
        "prompt": "🔤 Prompt",
        "condition": "🔀 Condition",
        "merge": "🔄 Merge",
        "parallel": "⚡ Parallel",
        "loop": "🔁 Loop",
        "webhook": "🌐 Webhook"
    }
    
    with st.expander("Add Advanced Node"):
        col1, col2 = st.columns(2)
        
        with col1:
            node_type = st.selectbox("Node Type", list(node_types.keys()), 
                                   format_func=lambda x: node_types[x])
            
            if node_type == "condition":
                st.subheader("Condition Settings")
                condition_type = st.selectbox("Condition Type", 
                                            ["contains", "length", "sentiment", "custom"])
                condition_value = st.text_input("Condition Value")
                
            elif node_type == "parallel":
                st.subheader("Parallel Execution")
                parallel_branches = st.number_input("Number of Branches", min_value=2, max_value=5, value=2)
                
            elif node_type == "loop":
                st.subheader("Loop Settings")
                loop_condition = st.text_input("Loop Condition")
                max_iterations = st.number_input("Max Iterations", min_value=1, max_value=100, value=10)
        
        with col2:
            st.subheader("Advanced Settings")
            retry_count = st.number_input("Retry Count", min_value=1, max_value=10, value=3)
            timeout = st.number_input("Timeout (seconds)", min_value=5, max_value=300, value=30)
            
            st.subheader("Validation Rules")
            validation_rules = st.multiselect("Validation Rules", [
                "not_empty", "max_length_500", "min_length_10", 
                "contains:keyword", "no_profanity"
            ])
            
            fallback_prompt = st.text_area("Fallback Prompt", 
                                         placeholder="Prompt to use if main execution fails")

def show_batch_processing():
    """Batch processing interface"""
    st.header("📦 Batch Processing")
    
    uploaded_file = st.file_uploader("Upload CSV file for batch processing", type=['csv'])
    
    if uploaded_file:
        df = pd.read_csv(uploaded_file)
        st.write("Data Preview:")
        st.dataframe(df.head())
        
        # Column selection
        input_column = st.selectbox("Select input column", df.columns)
        
        # Workflow selection
        if st.session_state.workflow_engine.workflows:
            workflow_options = {wf_id: wf_data['name'] 
                             for wf_id, wf_data in st.session_state.workflow_engine.workflows.items()}
            selected_workflow = st.selectbox("Select workflow", 
                                           options=list(workflow_options.keys()),
                                           format_func=lambda x: workflow_options[x])
            
            if st.button("Process Batch"):
                results = []
                progress_bar = st.progress(0)
                
                for i, row in df.iterrows():
                    input_data = str(row[input_column])
                    
                    # Execute workflow
                    result = st.session_state.workflow_engine.execute_workflow(
                        selected_workflow, input_data
                    )
                    
                    # Extract final output
                    final_output = list(result.values())[-1]['output'] if result else "Error"
                    results.append(final_output)
                    
                    # Update progress
                    progress_bar.progress((i + 1) / len(df))
                
                # Add results to dataframe
                df['workflow_output'] = results
                
                st.success("Batch processing completed!")
                st.dataframe(df)
                
                # Download results
                csv = df.to_csv(index=False)
                st.download_button(
                    label="Download Results",
                    data=csv,
                    file_name="batch_results.csv",
                    mime="text/csv"
                )