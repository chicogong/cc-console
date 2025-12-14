# cc-console

A lightweight local console for managing Claude Code extensions. Runs on `127.0.0.1` and provides:

- **Inventory**: View all installed MCP servers, Skills, Commands, and Agents
- **Health Check**: Monitor MCP server connectivity and status
- **Catalog**: Browse and install popular MCP servers with one-click copy

## Features

### Inventory Scanner
- Scans Claude Code configurations from:
  - `~/.claude.json` (user-level MCP servers)
  - `.mcp.json` (project-level MCP servers)
  - `~/.claude/skills`, `.claude/skills` (skills)
  - `~/.claude/commands`, `.claude/commands` (slash commands)
  - `~/.claude/agents`, `.claude/agents` (agents/subagents)

### Real-time Status
- File watcher for automatic refresh on config changes
- MCP health checks:
  - stdio: Verifies command exists and is executable
  - sse/http: Checks URL reachability

### Hot Install Catalog
- Curated list of popular MCP servers
- Copy-to-clipboard install commands
- Filterable by tags (official, database, web, etc.)

## Installation

```bash
# Clone the repository
git clone https://github.com/chicogong/cc-console.git
cd cc-console

# Install dependencies
pip install -r requirements.txt

# Or install as a package
pip install -e .
```

## Usage

```bash
# Run from the repository
python -m cc_console.app

# Or if installed as a package
cc-console
```

Then open http://127.0.0.1:8080 in your browser.

## Security

- **Localhost only**: Binds exclusively to `127.0.0.1`
- **Read-only by default**: Does not modify `~/.claude.json`
- **Project-level safe**: Only touches `.mcp.json` within workspace root
- **No secrets exposed**: Masks environment variable values

## Project Structure

```
cc-console/
  cc_console/
    __init__.py      # Package init
    app.py           # NiceGUI web application
    scanner.py       # Config file scanner
    health.py        # MCP health checks
    watcher.py       # File change watcher
    catalog.py       # Install catalog manager
  catalog.json       # Curated MCP server catalog
  requirements.txt   # Python dependencies
  pyproject.toml     # Package configuration
  README.md
  LICENSE
```

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run with auto-reload (for development)
python -m cc_console.app
```

## License

MIT
