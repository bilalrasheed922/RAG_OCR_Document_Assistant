import pyodbc
from datetime import datetime, timedelta

def get_connection():
    conn = pyodbc.connect(
        "DRIVER={ODBC Driver 17 for SQL Server};"
        "SERVER=localhost\\SQLEXPRESS;"
        "DATABASE=rag_db;"
        "Trusted_Connection=yes;"
    )
    return conn

def save_chat(question, answer):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO chat_history (question, answer, created_at)
        VALUES (?, ?, ?)
    """, (question, answer, datetime.now()))

    conn.commit()
    cursor.close()
    conn.close()

def get_chat_history():
    """Retrieve all chat history from database"""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, question, answer, created_at
            FROM chat_history
            ORDER BY created_at DESC
        """)
        
        results = cursor.fetchall()
        cursor.close()
        conn.close()
        
        return results
    except Exception as e:
        print(f"Error retrieving chat history: {e}")
        return []

def categorize_by_date(chat_records):
    """Categorize chat records by date (Today, Yesterday, etc.)"""
    categorized = {}
    today = datetime.now().date()
    
    for record in chat_records:
        try:
            # Handle different timestamp formats
            if isinstance(record[3], str):
                created_date = datetime.fromisoformat(record[3]).date()
            else:
                created_date = record[3].date()
            
            # Determine category
            days_diff = (today - created_date).days
            
            if days_diff == 0:
                category = "Today"
            elif days_diff == 1:
                category = "Yesterday"
            elif days_diff < 7:
                category = "This Week"
            elif days_diff < 30:
                category = "This Month"
            else:
                category = "Earlier"
            
            if category not in categorized:
                categorized[category] = []
            
            categorized[category].append(record)
        except Exception as e:
            print(f"Error processing record: {e}")
    
    return categorized