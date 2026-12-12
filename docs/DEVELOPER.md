# **Minimalux App Development Guide (DEVELOPER.md)**

In Minimalux, each application is an isolated web app running inside a dedicated **WPE WebKit (\`cog\`)** window on a **Wayland/Weston** compositor, served by the central controller \`[milux.py](http://milux.py)\`.

The architecture is designed to be modular: **installing or creating a new application never requires modifying \`[milux.py](http://milux.py)\`**. Every app lives entirely inside its own directory under \`/app/\<app\_id\>/\`.

## 1\. Directory Structure

Every folder inside \`app/\` is automatically detected by the launcher if it contains at least an \`index.html\` file. The unique application ID (\`\<app\_id\>\`) matches the folder name (e.g., \`app/terminal/\` \-\> \`id: "terminal"\`).

• \`manifest.json\`: Metadata, window mode, icon behavior, and network permissions

• \`index.html\`: Main UI entry point (required)

• \`style.css\`: App stylesheets (optional)

• \`[app.js](http://app.js)\`: Frontend logic and calls to local APIs (optional)

• \`[api.py](http://api.py)\`: Dynamic Python backend for the app (optional)

• \`icon.svg\`: Static or animated/interactive vector icon (recommended)

• \`[README.md](http://readme.md)\`: Usage notes or app-specific instructions (optional)

## 2\. Standardizing \`manifest.json\`

\`manifest.json\` describes the application to the system and launcher. If missing, \`[milux.py](http://milux.py)\` applies safe defaults (uppercase title, \`windowed\` mode, no icon, no external exposure).

Full example: { "title": "System Monitor", "description": "Real-time CPU, RAM, and disk monitoring", "icon": "icon.svg", "icon\_behavior": "static", "mode": "windowed", "tunnel": false }

Field reference:

• **title** (\`string\`, default: uppercase \`\<APP\_ID\>\`): Human-readable name displayed under the icon on the desktop/launcher.

• **description** (\`string\`, default: \`""\`): Short text description of the application.

• **icon** (\`string\`, default: \`null\`): Relative path to the icon file inside the app folder (e.g., \`"icon.svg"\`, \`"icon.png"\`) or an absolute URL.

• **icon\_behavior** (\`string\`, default: \`"static"\`): \`"static"\` for a standard fixed icon; \`"live"\` to indicate to the launcher that the icon (typically an SVG) updates dynamically or reflects live state.

• **mode** (\`string\`, default: \`"windowed"\`): \`"windowed"\` (standard resizable window), \`"fullscreen"\` (automatically sends \`F11\` on launch to put the window into fullscreen), \`"hybrid"\` (starts windowed with quick mode switching).

• **tunnel** (\`boolean\`, default: \`false\`): **Network opt-in.** Indicates whether the app is eligible to be exposed externally via a reverse proxy / Tailscale Funnel.

*Security note on \`tunnel: true\`:* The \`tunnel\` field is purely declarative and is used by the routing/proxy layer to decide which applications to publish. Never set \`"tunnel": true\` on applications that execute arbitrary system commands (such as terminals, unauthenticated file managers, or admin panels), as this would expose the system to unauthorized access.

## 3\. Frontend: \`index.html\`, \`style.css\`, and \`[app.js](http://app.js)\`

When launching an application, \`[milux.py](http://milux.py)\` starts a dedicated \`cog\` process (\`--gapplication-app-id=com.igalia.Cog.\<app\_id\>\`) pointing to \`localhost:8080/app/\<app\_id\>/index.html\`.

UI development guidelines:

• **No mandatory external dependencies:** The app must work offline too. Any JS libraries or fonts should be bundled locally inside the app folder, preferring vanilla HTML5, CSS3, and JavaScript to keep RAM and CPU usage low (target hardware: low-power ARM/x86 SoCs with 1-4 GB RAM).

• **Relative paths:** Always load stylesheets, scripts, and assets using relative paths (\`href="style.css"\`, \`src="[app.js](http://app.js)"\`) or paths relative to the app (\`/app/\<app\_id\>/...\`).

• **Adaptability:** Since users can toggle between windowed and fullscreen (\`F11\`) or resize the Weston window, avoid fixed pixel sizes for main containers; use flexible layouts (\`flex\`, \`grid\`, \`100vh\`/\`100vw\`).

• **Avoid unwanted scrolling:** Set \`box-sizing: border-box\` and keep scrolling inside dedicated containers (e.g., log areas or lists) while keeping toolbars fixed.

## 4\. Static and Interactive Icons: \`icon.svg\`

The recommended icon format is **SVG** (\`icon.svg\`), lightweight and scalable to any resolution.

• **Static icon (\`"icon\_behavior": "static"\`):** A standard SVG file with an explicit \`viewBox\` (e.g., \`viewBox="0 0 64 64"\`).

• **Live / interactive icon (\`"icon\_behavior": "live"\`):** An SVG file can include internal CSS/SMIL animations or small embedded \`\<script\>\` blocks, or be updated by the launcher to show live status indicators (e.g., a CPU load badge, an analog clock, a notification indicator, or active process count).

## 5\. Per-App Backend: \`[api.py](http://api.py)\`

If an application needs to read system data, persist state in SQLite, or run server-side operations, create an \`[api.py](http://api.py)\` file inside the app directory. \`[milux.py](http://milux.py)\` dynamically imports \`app/\<app\_id\>/[api.py](http://api.py)\` on HTTP requests without requiring a restart of the main server.

Endpoint and function conventions:

• **GET \`/app/\<app\_id\>/api\`** \-\> \`get\_data()\` or \`handle\_get(query)\`: Read state, metrics, or data. Must return a JSON-serializable \`dict\` (\`query\` is a dict from \`urllib.parse.parse\_qs\`).

• **GET \`/app/\<app\_id\>/api/stream\`** \-\> \`stream\_get(query)\`: Python generator (\`yield\`) emitting JSON lines (NDJSON) for continuous read streams.

• **POST \`/app/\<app\_id\>/api\`** \-\> \`handle\_post(body)\`: Trigger actions, send commands, or save data. \`body\` is the parsed JSON payload (\`dict\`). May return a \`dict\` (status \`200\`) or a tuple \`(dict, status\_code)\`.

• **POST \`/app/\<app\_id\>/api/stream\`** \-\> \`stream\_post(body)\`: Python generator (\`yield\`) emitting NDJSON chunks in response to a \`POST\` (ideal for long-running commands or progressive output).

Best practices for \`[api.py](http://api.py)\`:

• **Clean imports:** Requests load/execute the module dynamically; avoid heavy top-level side effects on import. If persistent state is needed (such as connections or active processes), handle it carefully or store state in local files/SQLite inside the app folder.

• **Error handling:** Always return clear JSON error dicts with appropriate HTTP status codes (e.g., \`{"error": "message"}, 400\`) rather than letting unhandled exceptions bubble up.

• **Data isolation:** Keep configuration files or SQLite databases inside \`app/\<app\_id\>/data/\` (or a dedicated subfolder) so the app remains easy to package and remove.

## 6\. Quick Checklist for Publishing a New App

1\. Create the \`app/\<app\_name\>/\` folder.

2\. Add \`manifest.json\` with \`title\`, \`icon\`, \`mode\`, and \`tunnel: false\`.

3\. Add \`icon.svg\` (making sure it has a proper \`viewBox\`).

4\. Create \`index.html\` (plus optional \`style.css\` and \`[app.js](http://app.js)\`) using relative paths.

5\. If backend logic is needed, create \`[api.py](http://api.py)\` implementing \`get\_data()\` and/or \`handle\_post(body)\`.

6\. Verify in the launcher that the icon appears, the window opens properly, and any \`/app/\<app\_name\>/api\` calls return \`200 OK\`.