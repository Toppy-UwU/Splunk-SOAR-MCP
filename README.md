# Splunk SOAR MCP Server

An MCP (Model Context Protocol) server that exposes Splunk SOAR (On-premises) REST API endpoints as MCP tools, allowing AI agents to interact with Splunk SOAR through a standardized interface.

## Features

- **Authentication**: Supports token-based authentication using `ph-auth-token` header
- **Container Management**: Create, read, update, delete containers (incidents)
- **Artifact Management**: Create and list artifacts (events)
- **Playbook Execution**: Run playbooks on containers
- **System Info**: Retrieve SOAR system information
- **Standard MCP Interface**: Follows the Model Context Protocol specification

## Prerequisites

- Python 3.7+
- Splunk SOAR (On-premises) instance accessible via HTTPS
- Automation user with REST API token (IP-restricted to your MCP server)
- `requests` Python library

## Installation

1. Clone this repository:
   ```bash
   git clone <repository-url>
   cd Splunk-SOAR-MCP
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Configure environment variables:
   ```bash
   export SOAR_URL="https://your-soar-instance.com"
   export PH_AUTH_TOKEN="your-automation-token-here"
   ```

## Usage

Run the MCP server:
```bash
python splunk_soar_mcp.py
```

The server communicates over stdio (standard input/output) following the MCP specification.

## Available Tools

### `ping`
Check connection to SOAR instance.
- Input: `{}`
- Output: Connection status and system info

### `list_containers`
List containers with optional filtering and pagination.
- Input: 
  ```json
  {
    "page_size": 100,
    "offset": 0,
    "filter": {"status": "new"}
  }
  ```
- Output: List of containers and total count

### `get_container`
Get a specific container by ID.
- Input: `{"container_id": "123"}`
- Output: Container details

### `create_container`
Create a new container.
- Input: 
  ```json
  {
    "container_data": {
      "name": "Test Incident",
      "description": "Created via MCP",
      "severity": "high",
      "status": "new",
      "label": "event"
    }
  }
  ```
- Output: Created container details

### `update_container`
Update an existing container.
- Input: 
  ```json
  {
    "container_id": "123",
    "update_data": {
      "status": "closed",
      "resolution": "resolved"
    }
  }
  ```
- Output: Updated container details

### `delete_container`
Delete a container.
- Input: `{"container_id": "123"}`
- Output: Success message

### `list_artifacts`
List artifacts (events), optionally filtered by container.
- Input: 
  ```json
  {
    "page_size": 100,
    "offset": 0,
    "container_id": "123"
  }
  ```
- Output: List of artifacts and total count

### `create_artifact`
Create a new artifact.
- Input: 
  ```json
  {
    "artifact_data": {
      "container_id": "123",
      "type": "host",
      "cef": {
        "sourceAddress": "192.168.1.100"
      },
      "description": "Suspicious host"
    }
  }
  ```
- Output: Created artifact details

### `run_playbook`
Run a playbook on a container.
- Input: 
  ```json
  {
    "playbook_id": "1",
    "container_id": "123",
    "inputs": {
      "action": "block_ip",
      "ip_address": "192.168.1.100"
    }
  }
  ```
- Output: Playbook execution details

### `get_system_info`
Get SOAR system information.
- Input: `{}`
- Output: System version, configuration, etc.

## Environment Variables

- `SOAR_URL`: Base URL of your SOAR instance (e.g., `https://soar.example.com`)
- `PH_AUTH_TOKEN`: Authorization token from SOAR automation user

## Security Notes

1. **Token Security**: The `ph-auth-token` provides access to your SOAR instance. Keep it secure and restrict it to specific IP addresses in SOAR user settings.
2. **HTTPS**: All communication uses HTTPS. In development, SSL verification can be disabled if using self-signed certificates (not recommended for production).
3. **IP Restriction**: SOAR tokens are IP-restricted. Ensure your MCP server's IP is allowed in the automation user's "Allowed IPs" setting.

## Development

To modify or extend the MCP server:

1. Edit `splunk_soar_mcp.py` to add new tools or modify existing ones
2. Follow the pattern: implement a `_tool_*` method and register it in the `TOOLS` dictionary
3. Update the tool's `inputSchema` in the `TOOLS` registry to define its parameters

## Example MCP Client Interaction

```json
// Client -> Server (initialize)
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "initialize"
}

// Server -> Client
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "protocolVersion": "2024-11-05",
    "capabilities": {"tools": {}},
    "serverInfo": {"name": "splunk-soar-mcp", "version": "0.1.0"}
  }
}

// Client -> Server (list tools)
{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "tools/list"
}

// Server -> Client
{
  "jsonrpc": "2.0",
  "id": 2,
  "result": {
    "tools": [
      {
        "name": "ping",
        "description": "Check connection to Splunk SOAR instance",
        "inputSchema": {"type": "object", "properties": {}, "required": []}
      },
      // ... other tools
    ]
  }
}

// Client -> Server (call tool)
{
  "jsonrpc": "2.0",
  "id": 3,
  "method": "tools/call",
  "params": {
    "name": "ping",
    "arguments": {}
  }
}

// Server -> Client
{
  "jsonrpc": "2.0",
  "id": 3,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "{\n  \"status\": \"success\",\n  \"message\": \"Connected to SOAR\",\n  \"data\": {\n    \"version\": \"6.0.0\",\n    \"hostname\": \"soar-server\"\n  }\n}"
      }
    ]
  }
}
```

## License

MIT

## Disclaimer

This MCP server is a community project and not officially supported by Splunk. Use at your own risk.