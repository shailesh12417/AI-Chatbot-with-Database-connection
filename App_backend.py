from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Annotated
from langchain_groq import ChatGroq
from langgraph.checkpoint.sqlite import SqliteSaver
from langchain_core.messages import BaseMessage, HumanMessage
from langgraph.graph.message import add_messages
import sqlite3
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_core.tools import tool
from langchain.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
import requests
import mysql.connector
import pandas as pd
import io
from datetime import datetime
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.units import inch
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()
groq_api_key = os.getenv("GROQ_API_KEY")

# Database connections
conn = sqlite3.connect(database="chatbot.db", check_same_thread=False)

# Initialize chat history database
def init_chat_database():
    """Initialize SQLite database for chat history"""
    chat_conn = sqlite3.connect("chat_history.db", check_same_thread=False)
    cursor = chat_conn.cursor()
    
    # Create threads table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_threads (
            thread_id TEXT PRIMARY KEY,
            title TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Create messages table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            thread_id TEXT,
            role TEXT,
            content TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (thread_id) REFERENCES chat_threads (thread_id)
        )
    """)
    
    chat_conn.commit()
    chat_conn.close()

# Chat history functions
def save_thread(thread_id, title=None):
    """Save or update a chat thread"""
    chat_conn = sqlite3.connect("chat_history.db", check_same_thread=False)
    cursor = chat_conn.cursor()
    
    if not title:
        title = f"Chat {thread_id[:8]}"
    
    cursor.execute("""
        INSERT OR REPLACE INTO chat_threads (thread_id, title, updated_at)
        VALUES (?, ?, CURRENT_TIMESTAMP)
    """, (thread_id, title))
    
    chat_conn.commit()
    chat_conn.close()

def save_message(thread_id, role, content):
    """Save a message to the database"""
    chat_conn = sqlite3.connect("chat_history.db", check_same_thread=False)
    cursor = chat_conn.cursor()
    
    cursor.execute("""
        INSERT INTO chat_messages (thread_id, role, content)
        VALUES (?, ?, ?)
    """, (thread_id, role, content))
    
    # Update thread timestamp
    cursor.execute("""
        UPDATE chat_threads SET updated_at = CURRENT_TIMESTAMP
        WHERE thread_id = ?
    """, (thread_id,))
    
    chat_conn.commit()
    chat_conn.close()

def load_thread_messages(thread_id):
    """Load messages for a specific thread"""
    chat_conn = sqlite3.connect("chat_history.db", check_same_thread=False)
    cursor = chat_conn.cursor()
    
    cursor.execute("""
        SELECT role, content FROM chat_messages
        WHERE thread_id = ?
        ORDER BY timestamp ASC
    """, (thread_id,))
    
    messages = cursor.fetchall()
    chat_conn.close()
    
    return [{"role": role, "content": content} for role, content in messages]

def get_all_threads():
    """Get all chat threads ordered by last update"""
    chat_conn = sqlite3.connect("chat_history.db", check_same_thread=False)
    cursor = chat_conn.cursor()
    
    cursor.execute("""
        SELECT thread_id, title, created_at, updated_at,
               (SELECT COUNT(*) FROM chat_messages WHERE thread_id = chat_threads.thread_id) as message_count
        FROM chat_threads
        ORDER BY updated_at DESC
    """)
    
    threads = cursor.fetchall()
    chat_conn.close()
    
    return [
        {
            "thread_id": thread[0],
            "title": thread[1],
            "created_at": thread[2],
            "updated_at": thread[3],
            "message_count": thread[4]
        }
        for thread in threads
    ]

def delete_thread(thread_id):
    """Delete a chat thread and all its messages"""
    chat_conn = sqlite3.connect("chat_history.db", check_same_thread=False)
    cursor = chat_conn.cursor()
    
    # Delete messages first
    cursor.execute("DELETE FROM chat_messages WHERE thread_id = ?", (thread_id,))
    # Delete thread
    cursor.execute("DELETE FROM chat_threads WHERE thread_id = ?", (thread_id,))
    
    chat_conn.commit()
    chat_conn.close()

def update_thread_title(thread_id, title):
    """Update thread title"""
    chat_conn = sqlite3.connect("chat_history.db", check_same_thread=False)
    cursor = chat_conn.cursor()
    
    cursor.execute("""
        UPDATE chat_threads SET title = ?, updated_at = CURRENT_TIMESTAMP
        WHERE thread_id = ?
    """, (title, thread_id))
    
    chat_conn.commit()
    chat_conn.close()

def generate_thread_title(first_message):
    """Generate a meaningful title from the first message"""
    if len(first_message) > 50:
        return first_message[:47] + "..."
    return first_message

def generate_smart_title(messages):
    """Generate a smart title based on conversation context"""
    if not messages:
        return "New Chat"
    
    # Get first user message
    first_user_msg = None
    for msg in messages:
        if msg.get('role') == 'user':
            first_user_msg = msg.get('content', '')
            break
    
    if not first_user_msg:
        return "New Chat"
    
    # Check for common patterns and generate meaningful titles
    msg_lower = first_user_msg.lower()
    
    # SQL/Database queries
    if any(keyword in msg_lower for keyword in ['student', 'marks', 'class', 'show all', 'database', 'query', 'add', 'update', 'delete']):
        if 'add' in msg_lower or 'insert' in msg_lower:
            return "➕ Add Student Record"
        elif 'update' in msg_lower or 'modify' in msg_lower:
            return "✏️ Update Student Data"
        elif 'delete' in msg_lower or 'remove' in msg_lower:
            return "❌ Delete Student Record"
        elif 'marks' in msg_lower:
            return "📊 Student Marks Analysis"
        elif 'class' in msg_lower:
            return "🎓 Class Information Query"
        elif 'show all' in msg_lower:
            return "📋 Database Records View"
        else:
            return "🗄️ Database Query"
    
    # Stock/Finance related
    elif any(keyword in msg_lower for keyword in ['stock', 'price', 'aapl', 'tsla', 'market', 'finance']):
        return "📈 Stock Price Inquiry"
    
    # Calculator/Math
    elif any(keyword in msg_lower for keyword in ['calculate', 'math', '+', '-', '*', '/', 'add', 'multiply']):
        return "🧮 Math Calculation"
    
    # Search related
    elif any(keyword in msg_lower for keyword in ['search', 'find', 'look up', 'information about']):
        return "🔍 Web Search"
    
    # General questions
    elif first_user_msg.strip().endswith('?'):
        if len(first_user_msg) > 30:
            return f"❓ {first_user_msg[:27]}..."
        return f"❓ {first_user_msg}"
    
    # Default: use first message with appropriate icon
    if len(first_user_msg) > 30:
        return f"💬 {first_user_msg[:27]}..."
    return f"💬 {first_user_msg}"


def get_thread_summary(thread_id):
    """Get a summary of the conversation for better context"""
    try:
        messages = load_thread_messages(thread_id)
        if not messages:
            return "No messages"
        
        user_messages = [msg for msg in messages if msg.get('role') == 'user']
        topics = []
        
        # Analyze conversation topics
        for msg in user_messages:
            content = msg.get('content', '').lower()
            if any(keyword in content for keyword in ['student', 'marks', 'class', 'database', 'add', 'update', 'delete']):
                topics.append("database")
            elif any(keyword in content for keyword in ['stock', 'price', 'market']):
                topics.append("stocks")
            elif any(keyword in content for keyword in ['calculate', '+', '-', '*', '/']):
                topics.append("math")
            elif 'search' in content:
                topics.append("search")
        
        topics = list(set(topics))[:2]  # Remove duplicates, max 2
        topic_str = f" • {', '.join(topics)}" if topics else ""
        
        return f"{len(user_messages)} msgs{topic_str}"
    except Exception as e:
        return f"Error: {str(e)[:20]}"

def update_thread_title_smart(thread_id):
    """Update thread title based on conversation content"""
    messages = load_thread_messages(thread_id)
    if messages:
        smart_title = generate_smart_title(messages)
        update_thread_title(thread_id, smart_title)
        return smart_title
    return "New Chat"

def save_last_active_thread(thread_id):
    """Save the last active thread to a settings table"""
    chat_conn = sqlite3.connect("chat_history.db", check_same_thread=False)
    cursor = chat_conn.cursor()
    
    # Create settings table if not exists
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS app_settings (
            key TEXT PRIMARY KEY,
            value TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Save last active thread
    cursor.execute("""
        INSERT OR REPLACE INTO app_settings (key, value, updated_at)
        VALUES ('last_active_thread', ?, CURRENT_TIMESTAMP)
    """, (thread_id,))
    
    chat_conn.commit()
    chat_conn.close()

def get_last_active_thread():
    """Get the last active thread from settings"""
    chat_conn = sqlite3.connect("chat_history.db", check_same_thread=False)
    cursor = chat_conn.cursor()
    
    try:
        cursor.execute("""
            SELECT value FROM app_settings
            WHERE key = 'last_active_thread'
        """)
        
        result = cursor.fetchone()
        chat_conn.close()
        
        if result:
            # Verify the thread still exists
            chat_conn = sqlite3.connect("chat_history.db", check_same_thread=False)
            cursor = chat_conn.cursor()
            cursor.execute("SELECT thread_id FROM chat_threads WHERE thread_id = ?", (result[0],))
            exists = cursor.fetchone()
            chat_conn.close()
            
            return result[0] if exists else None
        return None
        
    except sqlite3.OperationalError:
        # Settings table doesn't exist yet
        chat_conn.close()
        return None

# Initialize the database
init_chat_database()

class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]

# Initialize LLM
llm = ChatGroq(
    groq_api_key=groq_api_key,
    model_name="openai/gpt-oss-120b"
)

# SQL Query Setup
sql_prompt = PromptTemplate(
    input_variables=["question", "table_info"],
    template="""
You are a helpful assistant that converts natural language questions into SQL queries.
Given the table schema and a user's question, generate a syntactically correct SQL query and please don't add sql word in the query and always add ; end of the query.
Only output the raw SQL query without any explanation or formatting.
### Table Schema:
{table_info}
### Question:
{question}
### SQL Query:
"""
)

table_info = """
TABLE: STUDENT1
-name VARCHAR(25)
-class VARCHAR(25)
-section VARCHAR(25)
-marks (INT)
"""

sql_chain = sql_prompt | llm | StrOutputParser()

# Database Functions
def run_sql_query(sql, confirm=False):
    """Execute SQL query and return results with safety checks"""
    unsafe_keywords = ["delete", "update", "insert", "drop", "truncate", "alter"]

    if any(keyword in sql.lower() for keyword in unsafe_keywords) and not confirm:
        return [], [], "CONFIRMATION_REQUIRED"

    try:
        conn_mysql = mysql.connector.connect(
            host="localhost",
            user="root",
            password="My love12@",
            database="college"
        )
        cursor = conn_mysql.cursor()
        cursor.execute(sql)

        rows = []
        columns = []
        if cursor.description:  # Only SELECT-type queries return rows
            rows = cursor.fetchall()
            columns = [desc[0] for desc in cursor.description]

        conn_mysql.commit()
        cursor.close()
        conn_mysql.close()
        return rows, columns, None

    except Exception as e:
        return [], [], str(e)

def export_to_csv(data, columns):
    """Convert data to CSV format"""
    df = pd.DataFrame(data, columns=columns)
    return df.to_csv(index=False)

def export_to_excel(data, columns):
    """Convert data to Excel format"""
    df = pd.DataFrame(data, columns=columns)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        df.to_excel(writer, sheet_name='Query_Results', index=False)
        workbook = writer.book
        worksheet = writer.sheets['Query_Results']
        
        header_format = workbook.add_format({
            'bold': True,
            'text_wrap': True,
            'valign': 'top',
            'fg_color': '#D7E4BC',
            'border': 1
        })
        
        for col_num, value in enumerate(df.columns.values):
            worksheet.write(0, col_num, value, header_format)
        
        for i, col in enumerate(df.columns):
            column_len = max(df[col].astype(str).str.len().max(), len(col)) + 2
            worksheet.set_column(i, i, column_len)
    
    return output.getvalue()

def export_to_pdf(data, columns, question, sql_query):
    """Convert data to PDF format"""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    elements = []
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=16,
        spaceAfter=30,
        textColor=colors.HexColor('#2E86AB'),
        alignment=1
    )
    title = Paragraph("SQL Query Results Report", title_style)
    elements.append(title)
    elements.append(Spacer(1, 12))
    
    question_style = ParagraphStyle(
        'QuestionStyle',
        parent=styles['Heading2'],
        fontSize=12,
        spaceAfter=10,
        textColor=colors.HexColor('#A23B72')
    )
    question_para = Paragraph(f"<b>Question:</b> {question}", question_style)
    elements.append(question_para)
    elements.append(Spacer(1, 12))
    
    sql_style = ParagraphStyle(
        'SQLStyle',
        parent=styles['Code'],
        fontSize=10,
        spaceAfter=20,
        leftIndent=20,
        backgroundColor=colors.HexColor('#F8F9FA')
    )
    sql_para = Paragraph(f"<b>SQL Query:</b><br/><font name='Courier'>{sql_query}</font>", sql_style)
    elements.append(sql_para)
    elements.append(Spacer(1, 12))
    
    if data:
        table_data = [columns]
        table_data.extend(data)
        
        table = Table(table_data)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#D7E4BC')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        
        elements.append(Paragraph("<b>Results:</b>", styles['Heading2']))
        elements.append(Spacer(1, 12))
        elements.append(table)
    else:
        elements.append(Paragraph("No results found.", styles['Normal']))
    
    elements.append(Spacer(1, 20))
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    elements.append(Paragraph(f"Generated on: {timestamp}", styles['Italic']))
    
    doc.build(elements)
    return buffer.getvalue()

# Tools
search_tool = DuckDuckGoSearchRun()

@tool
def calculator(first_num: float, second_num: float, operation: str) -> dict:
    """
    Perform a basic arithmetic operation on two numbers.
    supported operations: add, sub, mul, div
    """
    try:
        if operation == "add":
            result = first_num + second_num
        elif operation == "sub":
            result = first_num - second_num
        elif operation == "mul":
            result = first_num * second_num
        elif operation == "div":
            if second_num == 0:
                return {"error": "Division by zero is not allowed"}
            result = first_num / second_num
        else:
            return {"error": f"Unsupported operation '{operation}'"}
        return {"first_num": first_num, "second_num": second_num, "operation": operation, "result": result}
    except Exception as e:
        return {"error": str(e)}

@tool
def get_stock_price(symbol: str) -> dict:
    """
    Fetch latest stock price for the given symbol (e.g. 'AAPL','TSLA')
    using Alpha Vantage with API key in the URL
    """
    url = f"https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol={symbol}&apikey=FTW08SWSBAGD1QT9"
    r = requests.get(url)
    return r.json()

@tool
def sql_query_tool(question: str, confirm: bool = False, user_response: str = None) -> dict:
    """
    Convert natural language question to SQL query and execute it.
    - SELECT queries run directly.
    - Dangerous queries (DELETE/UPDATE/INSERT/...) trigger confirmation prompt.
    - If user_response='yes', query executes with confirm=True.
    """
    try:
        sql_query = sql_chain.invoke({"table_info": table_info, "question": question})
        results, columns, error = run_sql_query(sql_query, confirm=confirm)

        # Handle confirmation
        if error == "CONFIRMATION_REQUIRED" and not user_response:
            return {
                "message": f"⚠️ This query may modify data:\n```sql\n{sql_query}\n```\nDo you want to continue? (yes/no)",
                "needs_confirmation": True,
                "sql_query": sql_query
            }

        if error == "CONFIRMATION_REQUIRED" and user_response:
            if user_response.lower() == "yes":
                results, columns, error = run_sql_query(sql_query, confirm=True)
            else:
                return {"message": "❌ Operation cancelled by user.", "sql_query": sql_query}

        if error:
            return {"error": error, "sql_query": sql_query}

        if not results and not columns:
            return {
                "message": "✅ Query executed successfully (no results returned).",
                "sql_query": sql_query,
                "results": [],
                "columns": []
            }

        formatted_results = [dict(zip(columns, row)) for row in results]

        return {
            "message": f"✅ Query executed successfully. Found {len(results)} records." if results else "✅ Query executed successfully.",
            "sql_query": sql_query,
            "results": formatted_results,
            "columns": columns,
            "total_records": len(results)
        }

    except Exception as e:
        return {"error": f"Error processing query: {str(e)}"}
# Tool list
tools = [get_stock_price, calculator, search_tool, sql_query_tool]

# Make LLM tool-aware
llm_with_tools = llm.bind_tools(tools)

# Graph nodes
def chat_node(state: ChatState):
    """LLM node that can answer questions or request tool calls"""
    messages = state['messages']
    response = llm_with_tools.invoke(messages)
    return {"messages": [response]}

tool_node = ToolNode(tools)

# Graph structure
graph = StateGraph(ChatState)
graph.add_node("chat_node", chat_node)
graph.add_node("tools", tool_node)

graph.add_edge(START, "chat_node")
graph.add_conditional_edges("chat_node", tools_condition)
graph.add_edge("tools", "chat_node")

checkpointer = SqliteSaver(conn=conn)
chatbot = graph.compile(checkpointer=checkpointer)

def retrieve_all_threads():
    """Retrieve all conversation threads"""
    all_threads = set()
    for checkpoint in checkpointer.list(None):
        all_threads.add(checkpoint.config["configurable"]["thread_id"])
    return list(all_threads)

def get_export_data(results, columns, question, sql_query):
    """Get export data in different formats"""
    export_data = {}
    if results and columns:
        export_data['csv'] = export_to_csv(results, columns)
        export_data['excel'] = export_to_excel(results, columns)
        export_data['pdf'] = export_to_pdf(results, columns, question, sql_query)
    return export_data

# Make sure all functions are properly defined at module level
__all__ = [
    'chatbot', 'get_export_data', 'save_thread', 'save_message', 
    'load_thread_messages', 'get_all_threads', 'delete_thread', 
    'update_thread_title', 'generate_thread_title'
]