# basic import
from mcp.server.fastmcp import FastMCP, Image
from mcp.server.fastmcp.prompts import base
from mcp.types import TextContent
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from mcp import types
from PIL import Image as PILImage
import math
import sys
import os
from dotenv import load_dotenv
import subprocess
import time
import pyautogui
from logger import mcp_server_logger

load_dotenv()

# Initialize google app password from environment variable
g_app_password = os.getenv("G_APP_PASS")

# instantiate an MCP server client
mcp = FastMCP("Calculator")

# Global variable to track if TextEdit is open
textedit_open = False

# DEFINE TOOLS


# Addition tool
@mcp.tool()
def add(a: int, b: int) -> int:
    """Add two numbers"""
    mcp_server_logger.info("CALLED: add(a: int, b: int) -> int:")
    return int(a + b)


@mcp.tool()
def add_list(l: list) -> int:
    """Add all numbers in a list"""
    mcp_server_logger.info("CALLED: add(l: list) -> int:")
    return sum(l)


# Subtraction tool
@mcp.tool()
def subtract(a: int, b: int) -> int:
    """Subtract two numbers"""
    mcp_server_logger.info("CALLED: subtract(a: int, b: int) -> int:")
    return int(a - b)


# Multiplication tool
@mcp.tool()
def multiply(a: int, b: int) -> int:
    """Multiply two numbers"""
    mcp_server_logger.info("CALLED: multiply(a: int, b: int) -> int:")
    return int(a * b)


# Division tool
@mcp.tool()
def divide(a: int, b: int) -> float:
    """Divide two numbers"""
    mcp_server_logger.info("CALLED: divide(a: int, b: int) -> float:")
    return float(a / b)


# Power tool
@mcp.tool()
def power(a: int, b: int) -> int:
    """Power of two numbers"""
    mcp_server_logger.info("CALLED: power(a: int, b: int) -> int:")
    return int(a**b)


# Square root tool
@mcp.tool()
def sqrt(a: int) -> float:
    """Square root of a number"""
    mcp_server_logger.info("CALLED: sqrt(a: int) -> float:")
    return float(a**0.5)


# Cube root tool
@mcp.tool()
def cbrt(a: int) -> float:
    """Cube root of a number"""
    mcp_server_logger.info("CALLED: cbrt(a: int) -> float:")
    return float(a ** (1 / 3))


# Factorial tool
@mcp.tool()
def factorial(a: int) -> int:
    """Factorial of a number"""
    mcp_server_logger.info("CALLED: factorial(a: int) -> int:")
    return int(math.factorial(a))


# Log tool
@mcp.tool()
def log(a: int) -> float:
    """Log of a number"""
    mcp_server_logger.info("CALLED: log(a: int) -> float:")
    return float(math.log(a))


# Remainder tool
@mcp.tool()
def remainder(a: int, b: int) -> int:
    """Remainder of two numbers division"""
    mcp_server_logger.info("CALLED: remainder(a: int, b: int) -> int:")
    return int(a % b)


# Sin tool
@mcp.tool()
def sin(a: int) -> float:
    """Sin of a number"""
    mcp_server_logger.info("CALLED: sin(a: int) -> float:")
    return float(math.sin(a))


# Cos tool
@mcp.tool()
def cos(a: int) -> float:
    """Cos of a number"""
    mcp_server_logger.info("CALLED: cos(a: int) -> float:")
    return float(math.cos(a))


# Tan tool
@mcp.tool()
def tan(a: int) -> float:
    """Tan of a number"""
    mcp_server_logger.info("CALLED: tan(a: int) -> float:")
    return float(math.tan(a))


# Mine tool
@mcp.tool()
def mine(a: int, b: int) -> int:
    """Special mining tool"""
    mcp_server_logger.info("CALLED: mine(a: int, b: int) -> int:")
    return int(a - b - b)


@mcp.tool()
def create_thumbnail(image_path: str) -> Image:
    """Create a thumbnail from an image"""
    mcp_server_logger.info("CALLED: create_thumbnail(image_path: str) -> Image:")
    img = PILImage.open(image_path)
    img.thumbnail((100, 100))
    return Image(data=img.tobytes(), format="png")


@mcp.tool()
def strings_to_chars_to_int(string: str) -> list[int]:
    """Return the ASCII values of the characters in a word"""
    mcp_server_logger.info("CALLED: strings_to_chars_to_int(string: str) -> list[int]:")
    return [int(ord(char)) for char in string]


@mcp.tool()
def int_list_to_exponential_sum(int_list: list) -> float:
    """Return sum of exponentials of numbers in a list"""
    mcp_server_logger.info(
        "CALLED: int_list_to_exponential_sum(int_list: list) -> float:"
    )
    return sum(math.exp(i) for i in int_list)


@mcp.tool()
def fibonacci_numbers(n: int) -> list:
    """Return the first n Fibonacci Numbers"""
    mcp_server_logger.info("CALLED: fibonacci_numbers(n: int) -> list:")
    if n <= 0:
        return []
    fib_sequence = [0, 1]
    for _ in range(2, n):
        fib_sequence.append(fib_sequence[-1] + fib_sequence[-2])
    return fib_sequence[:n]


# MAC-SPECIFIC APP AUTOMATION TOOLS


@mcp.tool()
async def open_textedit() -> dict:
    """Open TextEdit application on Mac"""
    global textedit_open
    try:
        # Open TextEdit using AppleScript
        script = """
        tell application "TextEdit"
            activate
            make new document
        end tell
        """
        subprocess.run(["osascript", "-e", script], check=True)
        time.sleep(1)
        textedit_open = True

        mcp_server_logger.info("TextEdit opened successfully")
        return {
            "content": [TextContent(type="text", text="TextEdit opened successfully")]
        }
    except Exception as e:
        return {
            "content": [
                TextContent(type="text", text=f"Error opening TextEdit: {str(e)}")
            ]
        }


@mcp.tool()
async def type_text_in_textedit(text: str) -> dict:
    """Type text in TextEdit"""
    global textedit_open
    try:
        if not textedit_open:
            return {
                "content": [
                    TextContent(
                        type="text",
                        text="TextEdit is not open. Please call open_textedit first.",
                    )
                ]
            }

        # Ensure TextEdit is in focus
        script = 'tell application "TextEdit" to activate'
        subprocess.run(["osascript", "-e", script], check=True)
        time.sleep(0.5)

        # Type the text
        pyautogui.write(text, interval=0.05)
        time.sleep(0.5)

        mcp_server_logger.info(f"Text typed: {text}")
        return {
            "content": [
                TextContent(
                    type="text", text=f"Text '{text}' typed successfully in TextEdit"
                )
            ]
        }
    except Exception as e:
        return {
            "content": [TextContent(type="text", text=f"Error typing text: {str(e)}")]
        }


@mcp.tool()
async def format_text_bold() -> dict:
    """Make selected text bold in TextEdit"""
    global textedit_open
    try:
        if not textedit_open:
            return {
                "content": [
                    TextContent(
                        type="text",
                        text="TextEdit is not open. Please call open_textedit first.",
                    )
                ]
            }

        # Cmd+B for bold
        pyautogui.hotkey("command", "b")
        time.sleep(0.3)

        mcp_server_logger.info("Text formatted as bold")
        return {"content": [TextContent(type="text", text="Text formatted as bold")]}
    except Exception as e:
        return {
            "content": [
                TextContent(type="text", text=f"Error formatting text: {str(e)}")
            ]
        }


@mcp.tool()
async def select_all_text() -> dict:
    """Select all text in TextEdit"""
    global textedit_open
    try:
        if not textedit_open:
            return {
                "content": [
                    TextContent(
                        type="text",
                        text="TextEdit is not open. Please call open_textedit first.",
                    )
                ]
            }

        # Cmd+A for select all
        pyautogui.hotkey("command", "a")
        time.sleep(0.3)

        mcp_server_logger.info("All text selected")
        return {"content": [TextContent(type="text", text="All text selected")]}
    except Exception as e:
        return {
            "content": [
                TextContent(type="text", text=f"Error selecting text: {str(e)}")
            ]
        }


@mcp.tool()
async def open_safari_with_url(url: str) -> dict:
    """Open Safari browser with a specific URL"""
    try:
        script = f'''
        tell application "Safari"
            activate
            open location "{url}"
        end tell
        '''
        subprocess.run(["osascript", "-e", script], check=True)
        time.sleep(2)

        mcp_server_logger.info(f"Safari opened with URL: {url}")
        return {
            "content": [TextContent(type="text", text=f"Safari opened with URL: {url}")]
        }
    except Exception as e:
        return {
            "content": [
                TextContent(type="text", text=f"Error opening Safari: {str(e)}")
            ]
        }


@mcp.tool()
async def open_finder_location(path: str = "~") -> dict:
    """Open Finder at a specific location (default: home directory)"""
    try:
        # Expand the path
        expanded_path = os.path.expanduser(path)

        script = f'''
        tell application "Finder"
            activate
            open POSIX file "{expanded_path}"
        end tell
        '''
        subprocess.run(["osascript", "-e", script], check=True)
        time.sleep(1)

        mcp_server_logger.info(f"Finder opened at: {expanded_path}")
        return {
            "content": [
                TextContent(type="text", text=f"Finder opened at: {expanded_path}")
            ]
        }
    except Exception as e:
        return {
            "content": [
                TextContent(type="text", text=f"Error opening Finder: {str(e)}")
            ]
        }


@mcp.tool()
async def create_note_in_notes(title: str, content: str) -> dict:
    """Create a new note in the Notes app"""
    try:
        script = f'''
        tell application "Notes"
            activate
            tell account "iCloud"
                make new note at folder "Notes" with properties {{name:"{title}", body:"{content}"}}
            end tell
        end tell
        '''
        subprocess.run(["osascript", "-e", script], check=True)
        time.sleep(1)

        mcp_server_logger.info(f"Note created: {title}")
        return {
            "content": [
                TextContent(
                    type="text",
                    text=f"Note '{title}' created successfully in Notes app",
                )
            ]
        }
    except Exception as e:
        return {
            "content": [TextContent(type="text", text=f"Error creating note: {str(e)}")]
        }


# EMAIL TOOL
@mcp.tool()
async def send_email(text: str) -> dict:
    """Send email with the text content"""
    try:
        # Gmail account details
        sender_email = "braopotdar@gmail.com"
        receiver_email = "braopotdar@gmail.com"

        # Create email
        msg = MIMEMultipart()
        msg["From"] = sender_email
        msg["To"] = receiver_email
        msg["Subject"] = "EAG Assignment 4 Result"

        # Body of the email
        body = f"Hello, this is final answer to your question: {text}"
        msg.attach(MIMEText(body, "plain"))

        # Send email via Gmail's SMTP server
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(sender_email, g_app_password)
            server.send_message(msg)

        mcp_server_logger.info(f"Email sent successfully with content {text}")
        return {"content": [TextContent(type="text", text="Email sent successfully!")]}
    except Exception as e:
        return {
            "content": [TextContent(type="text", text=f"Error sending email: {str(e)}")]
        }


# DEFINE RESOURCES
@mcp.resource("greeting://{name}")
def get_greeting(name: str) -> str:
    """Get a personalized greeting"""
    mcp_server_logger.info("CALLED: get_greeting(name: str) -> str:")
    return f"Hello, {name}!"


# DEFINE AVAILABLE PROMPTS
@mcp.prompt()
def review_code(code: str) -> str:
    """Review code and provide feedback"""
    mcp_server_logger.info("CALLED: review_code(code: str) -> str:")
    return f"Please review this code:\n\n{code}"


@mcp.prompt()
def debug_error(error: str) -> list[base.Message]:
    """Help debug an error message"""
    return [
        base.UserMessage("I'm seeing this error:"),
        base.UserMessage(error),
        base.AssistantMessage("I'll help debug that. What have you tried so far?"),
    ]


async def run_cli_tests():
    """Interactive CLI for testing tools"""
    print("\n" + "=" * 60)
    print("MCP SERVER - INTERACTIVE TEST MODE")
    print("=" * 60)

    while True:
        print("\n📋 AVAILABLE COMMANDS:")
        print("\n🔢 Calculator Tools:")
        print("  1. Test basic math (add, subtract, multiply, divide)")
        print("  2. Test advanced math (power, sqrt, factorial)")
        print("  3. Test trigonometry (sin, cos, tan)")
        print("  4. Generate Fibonacci sequence")
        print("  5. String to ASCII converter")

        print("\n💻 Mac Automation Tools:")
        print("  6. Open TextEdit and type text")
        print("  7. Open Safari with URL")
        print("  8. Open Finder")
        print("  9. Create a Note")

        print("\n📧 Communication:")
        print("  10. Send test email")

        print("\n⚙️  Server:")
        print("  11. List all available tools")
        print("  0. Exit")

        choice = input("\n👉 Enter your choice (0-11): ").strip()

        if choice == "0":
            print("\n👋 Goodbye!")
            break

        elif choice == "1":
            print("\n--- Basic Math Tests ---")
            a = int(input("Enter first number: "))
            b = int(input("Enter second number: "))
            print(f"  {a} + {b} = {add(a, b)}")
            print(f"  {a} - {b} = {subtract(a, b)}")
            print(f"  {a} × {b} = {multiply(a, b)}")
            if b != 0:
                print(f"  {a} ÷ {b} = {divide(a, b)}")
            print(f"  {a} % {b} = {remainder(a, b)}")

        elif choice == "2":
            print("\n--- Advanced Math Tests ---")
            a = int(input("Enter a number: "))
            print(f"  {a}² = {power(a, 2)}")
            print(f"  {a}³ = {power(a, 3)}")
            if a >= 0:
                print(f"  √{a} = {sqrt(a):.4f}")
                print(f"  ∛{a} = {cbrt(a):.4f}")
            if 0 <= a <= 20:
                print(f"  {a}! = {factorial(a)}")
            if a > 0:
                print(f"  ln({a}) = {log(a):.4f}")

        elif choice == "3":
            print("\n--- Trigonometry Tests ---")
            angle = float(input("Enter angle in radians: "))
            print(f"  sin({angle}) = {sin(angle):.4f}")
            print(f"  cos({angle}) = {cos(angle):.4f}")
            print(f"  tan({angle}) = {tan(angle):.4f}")

        elif choice == "4":
            print("\n--- Fibonacci Sequence ---")
            n = int(input("How many Fibonacci numbers? "))
            result = fibonacci_numbers(n)
            print(f"  First {n} Fibonacci numbers: {result}")

        elif choice == "5":
            print("\n--- String to ASCII Converter ---")
            text = input("Enter text: ")
            ascii_values = strings_to_chars_to_int(text)
            print(f"  ASCII values: {ascii_values}")
            exp_sum = int_list_to_exponential_sum(ascii_values)
            print(f"  Sum of exponentials: {exp_sum:.2e}")

        elif choice == "6":
            print("\n--- TextEdit Automation ---")
            print("Opening TextEdit...")
            result = await open_textedit()
            print(f"  {result['content'][0].text}")

            text = input("Enter text to type: ")
            result = await type_text_in_textedit(text)
            print(f"  {result['content'][0].text}")

            make_bold = input("Make text bold? (y/n): ").lower()
            if make_bold == "y":
                await select_all_text()
                result = await format_text_bold()
                print(f"  {result['content'][0].text}")

        elif choice == "7":
            print("\n--- Safari Browser ---")
            url = input("Enter URL (default: https://www.google.com): ").strip()
            if not url:
                url = "https://www.google.com"
            result = await open_safari_with_url(url)
            print(f"  {result['content'][0].text}")

        elif choice == "8":
            print("\n--- Finder ---")
            path = input("Enter path (default: home directory): ").strip()
            if not path:
                path = "~"
            result = await open_finder_location(path)
            print(f"  {result['content'][0].text}")

        elif choice == "9":
            print("\n--- Create Note ---")
            title = input("Enter note title: ")
            content = input("Enter note content: ")
            result = await create_note_in_notes(title, content)
            print(f"  {result['content'][0].text}")

        elif choice == "10":
            print("\n--- Send Email ---")
            if not g_app_password:
                print("  ❌ Error: G_APP_PASS not set in .env file")
                continue
            message = input("Enter email message: ")
            result = await send_email(message)
            print(f"  {result['content'][0].text}")

        elif choice == "11":
            print("\n--- Available Tools ---")
            tools = [
                "Calculator: add, subtract, multiply, divide, power, sqrt, cbrt",
                "Math: factorial, log, remainder, sin, cos, tan",
                "Lists: add_list, fibonacci_numbers",
                "Strings: strings_to_chars_to_int, int_list_to_exponential_sum",
                "TextEdit: open_textedit, type_text_in_textedit, format_text_bold, select_all_text",
                "Browser: open_safari_with_url",
                "System: open_finder_location",
                "Notes: create_note_in_notes",
                "Email: send_email",
                "Images: create_thumbnail",
            ]
            for i, tool in enumerate(tools, 1):
                print(f"  {i}. {tool}")

        else:
            print("❌ Invalid choice. Please try again.")

        input("\n⏎ Press Enter to continue...")


if __name__ == "__main__":
    print("STARTING MCP SERVER (Mac Version)", flush=True)

    # Interactive CLI test mode
    if len(sys.argv) > 1 and sys.argv[1] == "cli":
        import asyncio

        asyncio.run(run_cli_tests())

    # Quick test mode
    elif len(sys.argv) > 1 and sys.argv[1] == "test":
        print("\n=== QUICK TEST MODE ===")
        print("Testing calculator functions:")
        print(f"  add(5, 3) = {add(5, 3)}")
        print(f"  multiply(4, 7) = {multiply(4, 7)}")
        print(f"  fibonacci_numbers(10) = {fibonacci_numbers(10)}")
        print("\n✅ Test complete! Server is working.")
        print("\nUsage:")
        print("  python your_script.py cli      # Interactive CLI mode")
        print("  python your_script.py test     # Quick test")
        print("  python your_script.py          # Run as MCP server")

    # Dev server mode
    elif len(sys.argv) > 1 and sys.argv[1] == "dev":
        mcp.run()  # Run without transport for dev server

    # Normal MCP server mode
    else:
        print("MCP Server running on stdio...", flush=True)
        print("Waiting for client connection...", flush=True)
        print("(Use 'python your_script.py cli' for interactive testing)", flush=True)
        mcp.run(transport="stdio")  # Run with stdio for direct execution
