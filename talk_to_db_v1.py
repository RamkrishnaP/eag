import os
import sqlite3
import pandas as pd
import google.generativeai as genai
import json
from dotenv import load_dotenv
from datetime import datetime

# --- Configuration ---
DB_FILE_PATH = os.path.join(os.path.dirname(__file__), 'slurpp_sales.db')
MAX_HISTORY_TURNS = 5  # Keep last 5 conversation turns for context

# Load environment variables from a .env file
load_dotenv()

# --- Gemini API Setup ---
try:
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError("GOOGLE_API_KEY not found. Please check your .env file.")
    genai.configure(api_key=api_key)
    MODEL = 'gemini-2.5-flash'
    #MODEL = 'gemini-2.0-flash-lite'
    model = genai.GenerativeModel(MODEL)
except (ValueError, KeyError) as e:
    print(f"\nERROR: {e}")
    print("Please make sure you have a '.env' file in this directory with your GOOGLE_API_KEY.")
    exit()
except Exception as e:
    print(f"\nAn error occurred during Gemini configuration: {e}")
    exit()


class ConversationHistory:
    """Manages conversation history for context-aware queries."""
    
    def __init__(self, max_turns=MAX_HISTORY_TURNS):
        self.history = []
        self.max_turns = max_turns
    
    def add_turn(self, question, sql_query, result_summary):
        """Add a conversation turn to history."""
        self.history.append({
            "question": question,
            "sql_query": sql_query,
            "result_summary": result_summary,
            "timestamp": datetime.now().isoformat()
        })
        
        # Keep only the last N turns
        if len(self.history) > self.max_turns:
            self.history = self.history[-self.max_turns:]
    
    def get_context_string(self):
        """Format history for inclusion in prompt."""
        if not self.history:
            return "No previous conversation."
        
        context_parts = []
        for i, turn in enumerate(self.history, 1):
            context_parts.append(f"""
Turn {i}:
  User Question: {turn['question']}
  Generated SQL: {turn['sql_query']}
  Result Summary: {turn['result_summary']}
""")
        return "\n".join(context_parts)
    
    def clear(self):
        """Clear conversation history."""
        self.history = []


def summarize_results(df):
    """
    Create a concise summary of query results for context.
    
    Args:
        df (pd.DataFrame): Query results
    
    Returns:
        str: Summary of results
    """
    if df is None or df.empty:
        return "No results found."
    
    row_count = len(df)
    col_count = len(df.columns)
    
    # For small results, include actual data
    if row_count <= 3:
        return f"{row_count} row(s) returned: {df.to_dict('records')}"
    
    # For larger results, provide summary statistics
    summary_parts = [f"{row_count} rows, {col_count} columns"]
    
    # Add column names
    summary_parts.append(f"Columns: {', '.join(df.columns)}")
    
    # Add sample of first few values for numeric columns
    numeric_cols = df.select_dtypes(include=['number']).columns
    if len(numeric_cols) > 0:
        summary_parts.append(f"Sample values from top row: {df.iloc[0].to_dict()}")
    
    return "; ".join(summary_parts)


def get_sql_from_gemini(user_question, conversation_history):
    """
    Uses the Gemini API to convert a user's natural language question into an SQL query
    with conversation context awareness.

    Args:
        user_question (str): The question asked by the user.
        conversation_history (ConversationHistory): The conversation history object.

    Returns:
        dict: A dictionary containing the model's response, or None if an error occurs.
    """
    schema = """
    CREATE TABLE weekly_sales (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        week_start_date TEXT NOT NULL, -- Format 'YYYY-MM-DD'
        channel TEXT NOT NULL,         -- e.g., 'Retail Store', 'Online Delivery', 'Kiosk/Cart'
        location TEXT NOT NULL,        -- e.g., 'New Delhi', 'Bengaluru'
        region TEXT NOT NULL,          -- e.g., 'North', 'South', 'West', 'East'
        sales_units INTEGER NOT NULL
    );
    """

    context_string = conversation_history.get_context_string()

    prompt = f"""
    You are a data analyst assistant. Your task is to help users by converting their natural language questions into SQLite queries.
    You must follow a strict reasoning process and respond in a specific JSON format.

    ### Database Schema:
    {schema}

    ### Conversation History:
    {context_string}

    ### Instructions:
    1.  **Analyze Context**: Review the conversation history. Does the current question reference previous queries or results? (e.g., "What about the South region?" or "Show me more details")
    2.  **Think Step-by-Step**: Analyze the user's question to understand the goal. Identify the key metrics, dimensions, and filters required.
    3.  **Identify Reasoning Type**: Categorize the user's request (e.g., "Aggregation", "Filtering", "Time-Series", "Comparison", "Follow-up Query").
    4.  **Construct the Query**: Based on your analysis, conversation history, and the database schema, build a valid SQLite query.
    5.  **Self-Check**: Review your generated query. Does it correctly answer the user's question in context? Is it valid for the given schema? Does it use SQLite functions correctly (e.g., `strftime`)?
    6.  **Format Output**: Provide your response as a single JSON object.

    ### Context-Aware Query Guidelines:
    - If the user asks a follow-up question (e.g., "what about online?", "show me just the top 3"), use the previous query as a reference
    - If the user asks for "more details" or "drill down", expand on the previous query
    - If the user starts a completely new question, treat it independently
    - Always indicate in your thought process if you're building on previous context

    ### Output Format Example:
    ```json
    {{
      "thought": "The user wants to find the total sales for each region. I need to sum the `sales_units` and group the results by the `region` column. I should also order the results to show the highest sales first. The query looks correct.",
      "reasoning_type": "Aggregation",
      "context_used": false,
      "sql_query": "SELECT region, SUM(sales_units) AS total_sales FROM weekly_sales GROUP BY region ORDER BY total_sales DESC;"
    }}
    ```

    ### Context-Aware Example:
    Previous query showed sales by region. User now asks "What about just the South region?"
    ```json
    {{
      "thought": "The user is asking for a follow-up on the previous regional sales query. They want to focus specifically on the South region. I'll modify the previous aggregation to filter for South region only.",
      "reasoning_type": "Follow-up Query - Filtering",
      "context_used": true,
      "sql_query": "SELECT region, SUM(sales_units) AS total_sales FROM weekly_sales WHERE region = 'South' GROUP BY region;"
    }}
    ```

    ### Fallback Mechanism:
    If the question is ambiguous, unclear, or cannot be answered with the provided schema, respond with an error message in the JSON format.
    Example:
    ```json
    {{
      "thought": "The user is asking about profit margins, but there is no profit or cost data in the schema. I cannot answer this question.",
      "error": "I'm sorry, I cannot answer questions about profit margins as the database only contains sales unit data.",
      "context_used": false
    }}
    ```

    ### Current User Question:
    {user_question}

    ### Your JSON Response:
    """

    try:
        response = model.generate_content(prompt)
        # Clean up potential markdown formatting from the response
        cleaned_response = response.text.strip().replace("```json", "").replace("```", "")
        return json.loads(cleaned_response)
    except json.JSONDecodeError:
        print("\nError: Could not decode the JSON response from the model.")
        print(f"Model's raw response: {response.text}")
        return None
    except Exception as e:
        print(f"\nAn error occurred while calling the Gemini API: {e}")
        return None


def execute_query(sql_query):
    """
    Executes the given SQL query on the database and returns the results.

    Args:
        sql_query (str): The SQL query to execute.
    
    Returns:
        pd.DataFrame or None: Query results or None if error occurred.
    """
    if not isinstance(sql_query, str) or not sql_query.lower().strip().startswith("select"):
        print("\n[Safety Check Failed] Only SELECT queries are allowed.")
        return None

    print(f"\nExecuting query: {sql_query}")
    try:
        conn = sqlite3.connect(DB_FILE_PATH)
        df = pd.read_sql_query(sql_query, conn)
        conn.close()

        print("\n--- Query Results ---")
        if df.empty:
            print("No results found.")
        else:
            print(df.to_string())
        print("---------------------\n")
        
        return df

    except sqlite3.Error as e:
        print(f"\nDatabase Error: {e}")
        print("The generated query might be invalid.")
        return None
    except Exception as e:
        print(f"\nAn unexpected error occurred: {e}")
        return None


def main():
    """Main function to run the interactive Q&A loop with conversation context."""
    if not os.path.exists(DB_FILE_PATH):
        print(f"Error: Database file '{DB_FILE_PATH}' not found.")
        print("Please run 'generate_data.py' first to create the database.")
        return

    print("=" * 60)
    print("--- Slurpp Sales AI Assistant (Context-Aware) ---")
    print("=" * 60)
    print("\nFeatures:")
    print("  • Ask follow-up questions based on previous queries")
    print("  • Type 'exit' or 'quit' to end")
    print("  • Type 'clear' to reset conversation history")
    print("  • Type 'history' to view conversation context")
    print()

    conversation = ConversationHistory()

    while True:
        user_input = input("\n💬 Your question: ").strip()
        
        if user_input.lower() in ['exit', 'quit']:
            print("\n👋 Goodbye!")
            break
        
        if user_input.lower() == 'clear':
            conversation.clear()
            print("\n🗑️  Conversation history cleared.")
            continue
        
        if user_input.lower() == 'history':
            print("\n📜 Conversation History:")
            print(conversation.get_context_string())
            continue
        
        if not user_input:
            print("Please enter a question.")
            continue

        model_response = get_sql_from_gemini(user_input, conversation)

        if not model_response:
            print("❌ Could not get a valid response from the AI. Please try again.")
            continue

        if "error" in model_response:
            print(f"\n🤖 [AI Assistant]: {model_response['error']}")
            if model_response.get('thought'):
                print(f"   [Reasoning]: {model_response['thought']}")
            continue

        if "sql_query" in model_response:
            # Show reasoning
            print(f"\n🧠 [AI Reasoning]: {model_response.get('thought', 'No reasoning provided.')}")
            
            # Show if context was used
            if model_response.get('context_used'):
                print("   ℹ️  [Using previous conversation context]")
            
            # Execute query
            result_df = execute_query(model_response["sql_query"])
            
            # Add to conversation history
            if result_df is not None:
                result_summary = summarize_results(result_df)
                conversation.add_turn(
                    question=user_input,
                    sql_query=model_response["sql_query"],
                    result_summary=result_summary
                )
        else:
            print("\n❌ AI did not return a valid query or error. Please rephrase your question.")


if __name__ == '__main__':
    main()
