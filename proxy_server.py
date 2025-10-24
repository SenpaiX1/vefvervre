#!/usr/bin/env python3
import http.server
import socketserver
import urllib.request
import urllib.parse
from urllib.error import HTTPError, URLError

PORT = 5000

class CORSProxyHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        # Check if this is a Firebase Storage proxy request
        if self.path.startswith('/firebase-proxy/'):
            # Extract the Firebase URL
            firebase_path = self.path[len('/firebase-proxy/'):]
            firebase_url = urllib.parse.unquote(firebase_path)
            
            try:
                # Fetch from Firebase
                print(f"Proxying request to: {firebase_url}")
                req = urllib.request.Request(firebase_url)
                
                with urllib.request.urlopen(req) as response:
                    # Send response headers
                    self.send_response(200)
                    self.send_header('Content-Type', response.headers.get('Content-Type', 'application/octet-stream'))
                    self.send_header('Access-Control-Allow-Origin', '*')
                    self.send_header('Access-Control-Allow-Methods', 'GET, OPTIONS')
                    self.send_header('Access-Control-Allow-Headers', '*')
                    content_length = response.headers.get('Content-Length')
                    if content_length:
                        self.send_header('Content-Length', content_length)
                    self.end_headers()
                    
                    # Send the content
                    self.wfile.write(response.read())
                    
            except HTTPError as e:
                print(f"HTTP Error: {e.code} - {e.reason}")
                self.send_error(e.code, e.reason)
            except URLError as e:
                print(f"URL Error: {e.reason}")
                self.send_error(502, f"Bad Gateway: {e.reason}")
            except Exception as e:
                print(f"Error: {str(e)}")
                self.send_error(500, str(e))
        else:
            # Serve static files normally
            super().do_GET()
    
    def do_OPTIONS(self):
        # Handle preflight CORS requests
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', '*')
        self.end_headers()
    
    def end_headers(self):
        # Add CORS headers to all responses
        if not self.path.startswith('/firebase-proxy/'):
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Methods', 'GET, OPTIONS')
            self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
            self.send_header('Pragma', 'no-cache')
            self.send_header('Expires', '0')
        super().end_headers()

with socketserver.TCPServer(("0.0.0.0", PORT), CORSProxyHandler) as httpd:
    print(f"Server running on port {PORT}")
    httpd.serve_forever()
