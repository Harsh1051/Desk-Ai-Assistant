import time
import webbrowser
import threading
from app import app

def open_browser():
    time.sleep(1.2)
    print("\n[JARVIS HUD] Launching browser interface at http://localhost:5000 ...")
    webbrowser.open("http://localhost:5000")

if __name__ == "__main__":
    print("=" * 60)
    print("      JARVIS 2.0 — NEURAL DESKTOP AI ASSISTANT HUD")
    print("=" * 60)
    print("Server starting at http://localhost:5000")
    print("Press Ctrl+C in terminal to stop server.\n")

    threading.Thread(target=open_browser, daemon=True).start()
    app.run(host="127.0.0.1", port=5000, debug=False)
