import streamlit as st
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
import uuid
import pandas as pd
from datetime import datetime
import json

# Import all backend functions
try:
    from App_backend import (
        chatbot, get_export_data, save_thread, save_message, 
        load_thread_messages, get_all_threads, delete_thread, 
        update_thread_title, generate_thread_title,
        save_last_active_thread, get_last_active_thread, generate_smart_title,
        update_thread_title_smart, get_thread_summary
    )
except ImportError as e:
    st.error(f"Error importing backend functions: {e}")
    st.stop()

# Page configuration with custom theme
st.set_page_config(
    page_title="AI Assistant Pro",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for beautiful UI
st.markdown("""
<style>
/* Import Google Fonts */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

/* Global Styles */
.stApp {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    font-family: 'Inter', sans-serif;
}

/* Main container styling */
.main-container {
    background: rgba(255, 255, 255, 0.95);
    backdrop-filter: blur(20px);
    border-radius: 20px;
    padding: 2rem;
    margin: 1rem;
    box-shadow: 0 20px 40px rgba(0, 0, 0, 0.1);
    border: 1px solid rgba(255, 255, 255, 0.2);
}

/* Sidebar styling */
.css-1d391kg {
    background: linear-gradient(180deg, #2D1B69 0%, #11998e 100%);
    border-radius: 0 20px 20px 0;
}

.sidebar-content {
    padding: 1rem;
}

/* Chat container */
.chat-container {
    background: white;
    border-radius: 15px;
    padding: 1.5rem;
    height: 500px;
    overflow-y: auto;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.1);
    border: 1px solid #e1e8ed;
    margin-bottom: 1rem;
}

/* Message styling */
.user-message {
    background: linear-gradient(135deg, #B5AD88 100%);
    color: Black;
    padding: 1rem 1.5rem;
    border-radius: 20px 20px 5px 20px;
    margin: 0.5rem 0;
    margin-left: 3rem;
    box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3);
    animation: slideInRight 0.3s ease-out;
}

.assistant-message {
    background: linear-gradient(135deg, #B5AD88 100%);
    color: black;
    padding: 1rem 1.5rem;
    border-radius: 20px 20px 20px 5px;
    margin: 0.5rem 0;
    margin-right: 3rem;
    box-shadow: 0 4px 15px rgba(240, 147, 251, 0.3);
    animation: slideInLeft 0.3s ease-out;
}

/* Animations */
@keyframes slideInRight {
    from { transform: translateX(100px); opacity: 0; }
    to { transform: translateX(0); opacity: 1; }
}

@keyframes slideInLeft {
    from { transform: translateX(-100px); opacity: 0; }
    to { transform: translateX(0); opacity: 1; }
}

/* Button styling */
.stButton > button {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
    border: none;
    border-radius: 25px;
    padding: 0.5rem 2rem;
    font-weight: 600;
    transition: all 0.3s ease;
    box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3);
}

.stButton > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 25px rgba(102, 126, 234, 0.4);
}

/* Export panel styling */
.export-panel {
    background: linear-gradient(135deg, #ffecd2 0%, #fcb69f 100%);
    padding: 1.5rem;
    border-radius: 15px;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.1);
    margin-bottom: 1rem;
}

/* Statistics cards */
.stat-card {
    background: white;
    padding: 1.5rem;
    border-radius: 15px;
    text-align: center;
    box-shadow: 0 8px 25px rgba(0, 0, 0, 0.1);
    border: 1px solid #e1e8ed;
    transition: transform 0.3s ease;
}

.stat-card:hover {
    transform: translateY(-5px);
    box-shadow: 0 15px 35px rgba(0, 0, 0, 0.15);
}

/* Thread list styling */
.thread-item {
    background: rgba(255, 255, 255, 0.1);
    backdrop-filter: blur(10px);
    border-radius: 12px;
    padding: 1rem;
    margin: 0.5rem 0;
    border: 1px solid rgba(255, 255, 255, 0.2);
    transition: all 0.3s ease;
}

.thread-item:hover {
    background: rgba(255, 255, 255, 0.2);
    transform: translateX(5px);
}

.current-thread {
    background: rgba(255, 255, 255, 0.3);
    border: 2px solid #FFD700;
    box-shadow: 0 0 20px rgba(255, 215, 0, 0.3);
}

/* Quick actions */
.quick-action {
    background: linear-gradient(135deg, #84fab0 0%, #8fd3f4 100%);
    border-radius: 12px;
    padding: 1rem;
    margin: 0.5rem 0;
    text-align: center;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.3s ease;
    box-shadow: 0 4px 15px rgba(132, 250, 176, 0.3);
}

.quick-action:hover {
    transform: translateY(-3px);
    box-shadow: 0 8px 25px rgba(132, 250, 176, 0.4);
}

/* Welcome message styling */
.welcome-message {
    background: linear-gradient(135deg, #a8edea 0%, #fed6e3 100%);
    border-radius: 15px;
    padding: 1.5rem;
    margin: 1rem 0;
    border-left: 5px solid #667eea;
    box-shadow: 0 8px 25px rgba(0, 0, 0, 0.1);
}

/* Title styling */
.main-title {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    font-size: 3rem;
    font-weight: 700;
    text-align: center;
    margin-bottom: 1rem;
}

/* Hide default Streamlit elements */
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
.stDeployButton {display:none;}

/* Custom scrollbar */
::-webkit-scrollbar {
    width: 8px;
}

::-webkit-scrollbar-track {
    background: rgba(255, 255, 255, 0.1);
    border-radius: 10px;
}

::-webkit-scrollbar-thumb {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    border-radius: 10px;
}

::-webkit-scrollbar-thumb:hover {
    background: linear-gradient(135deg, #764ba2 0%, #667eea 100%);
}
</style>
""", unsafe_allow_html=True)

# ************************************** Utility functions *********************************
def generate_thread_id():
    return str(uuid.uuid4())

def reset_chat():
    thread_id = generate_thread_id()
    st.session_state['thread_id'] = thread_id
    st.session_state["message_history"] = []
    st.session_state["export_data"] = {}
    save_thread(thread_id, "💬 New Chat")
    save_last_active_thread(thread_id)

def switch_to_thread(thread_id):
    """Switch to a specific thread and load its messages"""
    st.session_state["thread_id"] = thread_id
    st.session_state["message_history"] = load_conversation(thread_id)
    st.session_state["export_data"] = {}
    save_last_active_thread(thread_id)

def load_conversation(thread_id):
    return load_thread_messages(thread_id)

def parse_tool_response(content):
    """Parse tool response to extract SQL results if present"""
    try:
        if isinstance(content, str) and content.strip().startswith('{'):
            data = json.loads(content)
            if 'results' in data and 'columns' in data:
                return data
    except:
        pass
    return None

# *************************************** Session setup ****************************************
if "message_history" not in st.session_state:
    st.session_state["message_history"] = []

if "export_data" not in st.session_state:
    st.session_state["export_data"] = {}

# Initialize thread_id and load last conversation
if "thread_id" not in st.session_state:
    try:
        last_thread = get_last_active_thread()
        if last_thread:
            st.session_state["thread_id"] = last_thread
            st.session_state["message_history"] = load_conversation(last_thread)
            smart_title = update_thread_title_smart(last_thread)
            # if st.session_state["message_history"]:
            #     thread_summary = get_thread_summary(last_thread)
            #     st.markdown(f"""
            #     <div class="welcome-message">
            #         <h3>👋 Welcome back!</h3>
            #         <p><strong>Resumed:</strong> {smart_title}</p>
            #         <p><small>📋 {thread_summary}</small></p>
            #     </div>
            #     """, unsafe_allow_html=True)
            # Add CSS styling once at the top of your app
            st.markdown("""
                    <style>
                        .welcome-message {
                        background: #f8f9fa;
                        padding: 16px 20px;
                        border-radius: 12px;
                        box-shadow: 0 2px 6px rgba(0,0,0,0.1);
                        margin-bottom: 20px;
                        font-family: 'Segoe UI', sans-serif;
                        }
                        .welcome-message h3 {
                            margin: 0;
                            color: #2c3e50;
                        }
                        .welcome-message p {
                            margin: 6px 0;
                            color: #444;
                        }
                        .welcome-message p small {
                            color: #777;
                            font-size: 13px;
                        }
                        </style>
                        """, unsafe_allow_html=True)

            # Your block
            if st.session_state.get("message_history"):
                thread_summary = get_thread_summary(last_thread)
                st.markdown(f"""
                <div class="welcome-message">
                    <h3>👋 Welcome back!</h3>
                    <p><strong>Resumed:</strong> {smart_title}</p>
                    <p><small>📋 {thread_summary}</small></p>
                </div>
                """, unsafe_allow_html=True)




        else:
            st.session_state["thread_id"] = generate_thread_id()
            save_thread(st.session_state["thread_id"], "💬 New Chat")
            save_last_active_thread(st.session_state["thread_id"])
            st.markdown("""
            <div class="welcome-message">
                <h3>🆕 Welcome to AI Assistant Pro!</h3>
                <p>Your intelligent companion for chat, database queries, calculations, and more.</p>
                <p><small>💾 All conversations are automatically saved with meaningful titles.</small></p>
            </div>
            """, unsafe_allow_html=True)
    except Exception as e:
        st.session_state["thread_id"] = generate_thread_id()
        save_thread(st.session_state["thread_id"], "💬 New Chat")
        save_last_active_thread(st.session_state["thread_id"])

# Auto-load feature
try:
    if st.session_state["thread_id"] and not st.session_state["message_history"]:
        st.session_state["message_history"] = load_conversation(st.session_state["thread_id"])
        if st.session_state["message_history"]:
            smart_title = update_thread_title_smart(st.session_state["thread_id"])
            thread_summary = get_thread_summary(st.session_state["thread_id"])
            st.info(f"📂 **Auto-loaded:** {smart_title} | {thread_summary}")
except Exception as e:
    st.session_state["message_history"] = []

# *************************************** Sidebar UI ************************************
with st.sidebar:
    # Sidebar header
    st.markdown("""
    <div style="text-align: center; padding: 1rem 0;">
        <h1 style="color: white; font-size: 2rem; margin: 0;">🤖</h1>
        <h2 style="color: white; font-size: 1.2rem; margin: 0;">AI Assistant Pro</h2>
        <p style="color: rgba(255,255,255,0.7); font-size: 0.9rem;">Your Intelligent Companion</p>
    </div>
    """, unsafe_allow_html=True)
    
    # New Chat Button
    if st.button("🆕 New Conversation", use_container_width=True, key="new_chat"):
        reset_chat()
        st.rerun()

    st.markdown("---")
    
    # Chat History Section
    st.markdown("""
    <h3 style="color: white; margin-bottom: 1rem;">💬 Conversation History</h3>
    """, unsafe_allow_html=True)

    try:
        all_threads = get_all_threads()
        
        if all_threads:
            # Search functionality
            search_term = st.text_input("🔍 Search conversations", key="search_threads", 
                                      placeholder="Type to search...")
            
            # Filter threads
            filtered_threads = all_threads
            if search_term:
                filtered_threads = [
                    thread for thread in all_threads 
                    if search_term.lower() in thread['title'].lower()
                ]
            
            # Display threads
            for i, thread in enumerate(filtered_threads[:15]):
                is_current = st.session_state["thread_id"] == thread['thread_id']
                summary = get_thread_summary(thread['thread_id'])
                
                # Thread container
                container_class = "current-thread" if is_current else "thread-item"
                
                col1, col2, col3 = st.columns([4, 1, 1])
                
                with col1:
                    button_key = f"thread_{thread['thread_id']}_{i}"
                    if st.button(
                        f"{'🔸' if is_current else '💬'} {thread['title'][:25]}{'...' if len(thread['title']) > 25 else ''}", 
                        key=button_key,
                        help=f"{summary} | Updated: {thread['updated_at'][:16]}",
                        use_container_width=True,
                        type="primary" if is_current else "secondary"
                    ):
                        switch_to_thread(thread['thread_id'])
                        st.rerun()
                
                with col2:
                    if st.button("✏️", key=f"edit_{thread['thread_id']}_{i}", help="Edit title"):
                        st.session_state[f"editing_{thread['thread_id']}"] = True
                        st.rerun()
                
                with col3:
                    delete_disabled = is_current
                    if st.button(
                        "🗑️", 
                        key=f"delete_{thread['thread_id']}_{i}",
                        help="Delete" if not delete_disabled else "Can't delete current",
                        disabled=delete_disabled
                    ):
                        delete_thread(thread['thread_id'])
                        if is_current:
                            reset_chat()
                        st.rerun()
                
                # Show summary for current thread
                if is_current:
                    st.markdown(f"<small style='color: #FFD700;'>🔸 Current: {summary}</small>", 
                              unsafe_allow_html=True)
                
                # Edit interface
                if st.session_state.get(f"editing_{thread['thread_id']}", False):
                    new_title = st.text_input(
                        "New title:", 
                        value=thread['title'], 
                        key=f"new_title_{thread['thread_id']}"
                    )
                    col_save, col_cancel, col_smart = st.columns(3)
                    with col_save:
                        if st.button("💾", key=f"save_{thread['thread_id']}", help="Save"):
                            update_thread_title(thread['thread_id'], new_title)
                            st.session_state[f"editing_{thread['thread_id']}"] = False
                            st.rerun()
                    with col_cancel:
                        if st.button("❌", key=f"cancel_{thread['thread_id']}", help="Cancel"):
                            st.session_state[f"editing_{thread['thread_id']}"] = False
                            st.rerun()
                    with col_smart:
                        if st.button("🤖", key=f"smart_{thread['thread_id']}", help="Smart title"):
                            update_thread_title_smart(thread['thread_id'])
                            st.session_state[f"editing_{thread['thread_id']}"] = False
                            st.rerun()
        else:
            st.markdown("""
            <div style="text-align: center; color: rgba(255,255,255,0.7); padding: 2rem;">
                <h4>No conversations yet</h4>
                <p>Start chatting to see your history here!</p>
            </div>
            """, unsafe_allow_html=True)
            
    except Exception as e:
        st.error(f"Error loading chat history: {e}")

    st.markdown("---")
    
    # Statistics
    try:
        all_threads_stats = get_all_threads()
        total_conversations = len(all_threads_stats)
        total_messages = sum(thread['message_count'] for thread in all_threads_stats)
        
        st.markdown("""
        <div style="text-align: center; color: white;">
            <h4>📊 Statistics</h4>
        </div>
        """, unsafe_allow_html=True)
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Chats", total_conversations, delta=None)
        with col2:
            st.metric("Messages", total_messages, delta=None)
    except:
        pass

# **************************************** Main UI ******************************************
# Title
st.markdown(
    """
    <h1 style="text-align: center;">🤖 AI Assistant Pro</h1>
    """,
    unsafe_allow_html=True
)
st.markdown("""
<div style="text-align: center; margin-bottom: 2rem;">
    <p style="font-size: 1.5rem; color: #000000; font-weight: 500;">
        Your intelligent companion for conversations, database queries, calculations & more
    </p>
</div>
""", unsafe_allow_html=True)

# Main layout
col1, col2 = st.columns([2.5, 1])

with col1:
    # Chat Container
    # st.markdown('<div class="chat-container">', unsafe_allow_html=True)
    
    # Display chat messages
    for message in st.session_state["message_history"]:
        if message["role"] == "user":
            st.markdown(f"""
            <div class="user-message">
                <strong>You:</strong><br>
                {message["content"]}
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown(f"""
            <div class="assistant-message">
                <strong>🤖 Assistant:</strong><br>
                {message["content"]}
            </div>
            """, unsafe_allow_html=True)
            
            # Show SQL results if available
            sql_data = parse_tool_response(message["content"])
            if sql_data:
                if 'error' in sql_data:
                    st.markdown(f'<div class="operation-error">❌ {sql_data["error"]}</div>', unsafe_allow_html=True)
                elif sql_data.get('operation') in ['INSERT', 'UPDATE', 'DELETE']:
                    st.markdown(f'<div class="operation-success">{sql_data["message"]}</div>', unsafe_allow_html=True)
                    if sql_data.get('sql_query'):
                        with st.expander("🔍 View SQL Query"):
                            st.code(sql_data['sql_query'], language="sql")
                elif sql_data.get('results'):
                    st.success(f"📊 Found {len(sql_data['results'])} records")
                    df = pd.DataFrame(sql_data['results'])
                    st.dataframe(df, use_container_width=True)
                    
                    if sql_data.get('sql_query'):
                        with st.expander("🔍 View SQL Query"):
                            st.code(sql_data['sql_query'], language="sql")
                else:
                    st.info("ℹ️ No results found for your query.")
    
    st.markdown('</div>', unsafe_allow_html=True)
    
    # Chat Input
    user_input = st.chat_input("💬 Type your message here...", key="main_input")

with col2:
    # Export Panel
    # st.markdown('<div class="export-panel">', unsafe_allow_html=True)
    st.markdown("### 📁 Export Options")
    
    if st.session_state.get("export_data"):
        export_data = st.session_state["export_data"]
        
        if export_data.get('csv'):
            st.download_button(
                label="📄 CSV Format",
                data=export_data['csv'],
                file_name=f"results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv",
                use_container_width=True
            )
        
        if export_data.get('excel'):
            st.download_button(
                label="📊 Excel Format",
                data=export_data['excel'],
                file_name=f"results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True
            )
        
        if export_data.get('pdf'):
            st.download_button(
                label="📑 PDF Report",
                data=export_data['pdf'],
                file_name=f"results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
                mime="application/pdf",
                use_container_width=True
            )
    else:
        st.markdown("""
        <div style="text-align: center; padding: 2.2rem; color: #66;">
            <p>🔍 Execute a database query to see export options here</p>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown('</div>', unsafe_allow_html=True)

    # Quick Actions
    st.markdown("### ⚡ Quick Actions")
    
    quick_actions = [
        ("📚 All Students", "Show all students from the database"),
        ("🏆 Top Performers", "Show students with marks greater than 90"),
        ("📊 Class Stats", "Get average marks by class"),
        ("🔍 Search Web", "Search for latest technology news")
    ]
    
    for action_text, action_query in quick_actions:
        if st.button(action_text, use_container_width=True, 
                    key=f"quick_{action_text.replace(' ', '_')}"):
            user_input = action_query

    # Features Info
    st.markdown("---")
    with st.expander("🎯 Available Features"):
        st.markdown("""
        **🗄️ Database Queries:**
        - Natural language to SQL conversion
        - Student records analysis
        - Automatic result export
        
        **🧮 Calculations:**
        - Mathematical operations
        - Financial computations
        
        **📈 Stock Data:**
        - Real-time stock prices
        - Market information
        
        **🔍 Web Search:**
        - Current information lookup
        - Research assistance
        """)

# Process user input
clean_input = str(user_input).strip() if user_input else None

if clean_input:
    # Add user message and save
    st.session_state['message_history'].append({"role": "user", "content": clean_input})
    save_message(st.session_state["thread_id"], "user", clean_input)
    save_last_active_thread(st.session_state["thread_id"])
    
    # Generate smart title for first message
    if len(st.session_state['message_history']) == 1:
        smart_title = generate_smart_title(st.session_state['message_history'])
        update_thread_title(st.session_state["thread_id"], smart_title)

    CONFIG = {"configurable": {"thread_id": st.session_state["thread_id"]}}

    # Process with chatbot
    with st.spinner("🤖 Thinking..."):
        status_holder = {"box": None}
        full_response = ""
        
        def ai_stream():
            for message_chunk, metadata in chatbot.stream(
                {"messages": [HumanMessage(content=clean_input)]},
                config=CONFIG,
                stream_mode="messages",
            ):
                # Handle tool messages
                if isinstance(message_chunk, ToolMessage):
                    tool_name = getattr(message_chunk, "name", "tool")
                    if status_holder["box"] is None:
                        status_holder["box"] = st.status(f"🔧 Using {tool_name}...", expanded=True)
                    else:
                        status_holder["box"].update(
                            label=f"🔧 Using {tool_name}...",
                            state="running",
                            expanded=True,
                        )
                    
                    # Handle SQL query tool response
                    if tool_name == "sql_query_tool":
                        try:
                            tool_response = json.loads(message_chunk.content)
                            if 'results' in tool_response and 'columns' in tool_response:
                                if tool_response['results'] and tool_response['columns']:
                                    export_data = get_export_data(
                                        [list(row.values()) for row in tool_response['results']],
                                        tool_response['columns'],
                                        clean_input,
                                        tool_response.get('sql_query', '')
                                    )
                                    st.session_state["export_data"] = export_data
                        except:
                            pass
                
                # Handle AI messages
                if isinstance(message_chunk, AIMessage):
                    yield message_chunk.content

        # Stream response
        try:
            ai_message = st.write_stream(ai_stream())
            full_response = ai_message if ai_message else ""
            
            # Update status
            if status_holder["box"] is not None:
                status_holder["box"].update(label="✅ Complete", state="complete", expanded=False)
            
            # Save assistant message
            if ai_message:
                st.session_state["message_history"].append({"role": "assistant", "content": ai_message})
                save_message(st.session_state["thread_id"], "assistant", ai_message)
            
            # Rerun to update UI
            st.rerun()
            
        except Exception as e:
            st.error(f"Error processing your request: {e}")

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; padding: 2rem;'>
    <p style='color: #66; font-size: 0.9rem; margin: 0;'>
        🤖 <strong>AI Assistant Pro</strong> | Powered by LangGraph & Streamlit
    </p>
    <p style='color: #66; font-size: 0.8rem; margin: 0.5rem 0 0 0;'>
        Built for intelligent conversations, database queries, and productivity
    </p>
</div>
""", unsafe_allow_html=True)