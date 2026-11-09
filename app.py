import os
import json
import importlib.util
from http.server import SimpleHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse

PORT = 8080
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UI_DIR = os.path.join(BASE_DIR, 'ui')
APPS_DIR = os.path.join(BASE_DIR, 'app')

class MinimaluxCoreHandler(SimpleHTTPRequestHandler):
    def translate_path(self, path):
        # Mappa i percorsi delle richieste alle cartelle corrette
        parsed_path = urlparse(path)
        path_str = parsed_path.path

        # 1. Se la richiesta inizia con /app/, punta alla cartella delle app
        if path_str.startswith('/app/'):
            # Es: /app/system/index.html -> D:\minimalux\app\system\index.html
            relative_path = path_str[5:]
            return os.path.join(APPS_DIR, relative_path)
        
        # 2. Per tutto il resto (es. /, /style.css, /app.js), punta alla cartella ui/
        if path_str == '/' or path_str == '':
            path_str = '/index.html'
        
        return os.path.join(UI_DIR, path_str.lstrip('/'))

    def do_GET(self):
        parsed_path = urlparse(self.path)
        path = parsed_path.path

        # Gestione API dinamiche delle app (es. /app/system/api)
        if path.startswith('/app/') and path.endswith('/api'):
            parts = path.split('/')
            if len(parts) >= 4:
                app_name = parts[2]
                api_file_path = os.path.join(APPS_DIR, app_name, 'api.py')
                
                if os.path.exists(api_file_path):
                    try:
                        spec = importlib.util.spec_from_file_location(f"{app_name}_api", api_file_path)
                        app_module = importlib.util.module_from_spec(spec)
                        spec.loader.exec_module(app_module)
                        
                        if hasattr(app_module, 'get_data'):
                            data = app_module.get_data()
                            self.send_response(200)
                            self.send_header('Content-type', 'application/json')
                            self.end_headers()
                            self.wfile.write(json.dumps(data).encode('utf-8'))
                            return
                    except Exception as e:
                        self.send_error(500, f"Internal App API Error: {str(e)}")
                        return

        # Endpoint per scoprire tutte le app installate (legge i manifest.json)
        if path == '/api/apps':
            apps = []
            if os.path.exists(APPS_DIR):
                for app_name in os.listdir(APPS_DIR):
                    manifest_path = os.path.join(APPS_DIR, app_name, 'manifest.json')
                    if os.path.isfile(manifest_path):
                        try:
                            with open(manifest_path, 'r', encoding='utf-8') as f:
                                manifest = json.load(f)
                                manifest['route'] = f"/app/{app_name}/index.html"
                                apps.append(manifest)
                        except:
                            pass
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(apps).encode('utf-8'))
            return

        # Comportamento standard per i file statici (gestito da translate_path)
        super().do_GET()

if __name__ == "__main__":
    server_address = ("127.0.0.1", PORT)
    httpd = HTTPServer(server_address, MinimaluxCoreHandler)
    print(f"Minimalux OS Core running on http://127.0.0.1:{PORT}")
    httpd.serve_forever()