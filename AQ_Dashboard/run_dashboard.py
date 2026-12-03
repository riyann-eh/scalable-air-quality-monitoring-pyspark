"""One-command launcher:  python run_dashboard.py
1) If ../outputs/tables exists, refreshes data/data.js from your real project outputs.
2) Starts a local web server and opens the dashboard in your browser."""
import os, sys, subprocess, threading, webbrowser, http.server, socketserver
here = os.path.dirname(os.path.abspath(__file__)); os.chdir(here)
tables = os.path.join(here, "..", "outputs", "tables")
if os.path.isdir(tables):
    try: subprocess.run([sys.executable, "export_data.py"], check=True)
    except Exception as e: print("Could not refresh data (using bundled data/data.js):", e)
else: print("outputs/tables not found next to this folder - using bundled data/data.js")
PORT = 8000
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
socketserver.TCPServer.allow_reuse_address = True
while True:
    try: srv = socketserver.TCPServer(("", PORT), Q); break
    except OSError: PORT += 1
url = f"http://localhost:{PORT}/index.html"
print(f"\nAirWatch India dashboard running at {url}\nPress Ctrl+C to stop.")
threading.Timer(1, lambda: webbrowser.open(url)).start()
try: srv.serve_forever()
except KeyboardInterrupt: print("\nStopped.")
