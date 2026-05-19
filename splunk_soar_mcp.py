#!/usr/bin/env python3
"""
MCP Server for Splunk SOAR (On-premises)
Exposes Splunk SOAR REST API endpoints as MCP tools.
"""

import json
import sys
import os
import requests
from typing import Dict, Any, Optional, List
from urllib.parse import urljoin

# Configuration from environment variables
SOAR_URL = os.getenv('SOAR_URL', '').rstrip('/')
PH_AUTH_TOKEN = os.getenv('PH_AUTH_TOKEN', '')

if not SOAR_URL:
    print("Error: SOAR_URL environment variable must be set", file=sys.stderr)
    sys.exit(1)

if not PH_AUTH_TOKEN:
    print("Warning: PH_AUTH_TOKEN not set; some operations may fail", file=sys.stderr)

# Default headers for API requests
DEFAULT_HEADERS = {
    'Content-Type': 'application/json',
    'Accept': 'application/json'
}

if PH_AUTH_TOKEN:
    DEFAULT_HEADERS['ph-auth-token'] = PH_AUTH_TOKEN


class SplunkSOARMCPServer:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(DEFAULT_HEADERS)
        # Disable SSL warnings if needed (for self-signed certs in dev)
        # requests.packages.urllib3.disable_warnings()

    def _make_request(self, method: str, endpoint: str, **kwargs) -> Dict[str, Any]:
        """Make HTTP request to SOAR REST API."""
        url = urljoin(SOAR_URL + '/', endpoint.lstrip('/'))
        if not url.startswith('https://'):
            url = 'https://' + url  # Ensure HTTPS
        
        try:
            response = self.session.request(method, url, verify=False, **kwargs)
            response.raise_for_status()
            return response.json() if response.content else {}
        except requests.exceptions.RequestException as e:
            # Try to get error details from response
            error_detail = str(e)
            if hasattr(e, 'response') and e.response is not None:
                try:
                    error_detail = e.response.json()
                except:
                    error_detail = e.response.text or str(e)
            raise Exception(f"SOAR API error: {error_detail}")

    # Tool implementations
    def _tool_ping(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Check connection to SOAR instance."""
        try:
            # Try to get server info or just make a simple request
            result = self._make_request('GET', '/rest/system/info')
            return {"status": "success", "message": "Connected to SOAR", "data": result}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def _tool_list_containers(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """List containers (incidents) with optional filtering."""
        params = {
            'page_size': args.get('page_size', 100),
            'offset': args.get('offset', 0)
        }
        # Add filter parameters if provided
        if 'filter' in args:
            params.update(args['filter'])
        
        result = self._make_request('GET', '/rest/container/', params=params)
        return {"containers": result.get('data', []), "total": result.get('count', 0)}

    def _tool_get_container(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Get a specific container by ID."""
        container_id = args.get('container_id')
        if not container_id:
            raise ValueError("container_id is required")
        
        result = self._make_request('GET', f'/rest/container/{container_id}')
        return result.get('data', {})

    def _tool_create_container(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new container."""
        container_data = args.get('container_data', {})
        if not container_data:
            raise ValueError("container_data is required")
        
        result = self._make_request('POST', '/rest/container/', json=container_data)
        return result.get('data', {})

    def _tool_update_container(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Update an existing container."""
        container_id = args.get('container_id')
        update_data = args.get('update_data', {})
        
        if not container_id:
            raise ValueError("container_id is required")
        if not update_data:
            raise ValueError("update_data is required")
        
        # SOAR uses _fields parameter for partial updates
        params = {'_fields': json.dumps(update_data)}
        result = self._make_request('POST', f'/rest/container/{container_id}', params=params)
        return result.get('data', {})

    def _tool_delete_container(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Delete a container."""
        container_id = args.get('container_id')
        if not container_id:
            raise ValueError("container_id is required")
        
        # DELETE requests may require auth; SOAR might accept DELETE with token in header
        result = self._make_request('DELETE', f'/rest/container/{container_id}')
        return {"status": "success", "message": f"Container {container_id} deleted"}

    def _tool_list_artifacts(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """List artifacts, optionally filtered by container."""
        params = {
            'page_size': args.get('page_size', 100),
            'offset': args.get('offset', 0)
        }
        if 'container_id' in args:
            params['container_id'] = args['container_id']
        
        result = self._make_request('GET', '/rest/artifact/', params=params)
        return {"artifacts": result.get('data', []), "total": result.get('count', 0)}

    def _tool_create_artifact(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new artifact."""
        artifact_data = args.get('artifact_data', {})
        if not artifact_data:
            raise ValueError("artifact_data is required")
        
        result = self._make_request('POST', '/rest/artifact/', json=artifact_data)
        return result.get('data', {})

    def _tool_run_playbook(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Run a playbook on a container."""
        playbook_id = args.get('playbook_id')
        container_id = args.get('container_id')
        inputs = args.get('inputs', {})
        
        if not playbook_id:
            raise ValueError("playbook_id is required")
        if not container_id:
            raise ValueError("container_id is required")
        
        payload = {
            'playbook_id': playbook_id,
            'container_id': container_id,
            'inputs': inputs
        }
        
        result = self._make_request('POST', '/rest/playbook/run', json=payload)
        return result.get('data', {})

    def _tool_get_system_info(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Get SOAR system information."""
        result = self._make_request('GET', '/rest/system/info')
        return result.get('data', {})

    # Tool registry
    TOOLS = {
        "ping": {
            "description": "Check connection to Splunk SOAR instance",
            "inputSchema": {
                "type": "object",
                "properties": {},
                "required": []
            }
        },
        "list_containers": {
            "description": "List containers (incidents) with optional filtering and pagination",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "page_size": {"type": "integer", "default": 100},
                    "offset": {"type": "integer", "default": 0},
                    "filter": {
                        "type": "object",
                        "description": "Filter parameters (e.g., {'status': 'new'})"
                    }
                },
                "required": []
            }
        },
        "get_container": {
            "description": "Get a specific container by ID",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "container_id": {"type": "string", "description": "Container ID"}
                },
                "required": ["container_id"]
            }
        },
        "create_container": {
            "description": "Create a new container",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "container_data": {
                        "type": "object",
                        "description": "Container data to create (see SOAR API docs)"
                    }
                },
                "required": ["container_data"]
            }
        },
        "update_container": {
            "description": "Update an existing container",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "container_id": {"type": "string", "description": "Container ID"},
                    "update_data": {
                        "type": "object",
                        "description": "Fields to update (SOAR uses _fields parameter)"
                    }
                },
                "required": ["container_id", "update_data"]
            }
        },
        "delete_container": {
            "description": "Delete a container",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "container_id": {"type": "string", "description": "Container ID"}
                },
                "required": ["container_id"]
            }
        },
        "list_artifacts": {
            "description": "List artifacts (events), optionally filtered by container",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "page_size": {"type": "integer", "default": 100},
                    "offset": {"type": "integer", "default": 0},
                    "container_id": {"type": "string", "description": "Filter by container ID"}
                },
                "required": []
            }
        },
        "create_artifact": {
            "description": "Create a new artifact",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "artifact_data": {
                        "type": "object",
                        "description": "Artifact data to create (see SOAR API docs)"
                    }
                },
                "required": ["artifact_data"]
            }
        },
        "run_playbook": {
            "description": "Run a playbook on a container",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "playbook_id": {"type": "string", "description": "Playbook ID"},
                    "container_id": {"type": "string", "description": "Container ID"},
                    "inputs": {
                        "type": "object",
                        "description": "Input parameters for the playbook",
                        "default": {}
                    }
                },
                "required": ["playbook_id", "container_id"]
            }
        },
        "get_system_info": {
            "description": "Get SOAR system information",
            "inputSchema": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    }

    def handle_initialize(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Handle MCP initialize request."""
        return {
            "jsonrpc": "2.0",
            "id": request.get("id"),
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {
                    "tools": {}
                },
                "serverInfo": {
                    "name": "splunk-soar-mcp",
                    "version": "0.1.0"
                }
            }
        }

    def handle_tools_list(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Handle tools/list request."""
        tools_list = []
        for name, tool_info in self.TOOLS.items():
            tools_list.append({
                "name": name,
                "description": tool_info["description"],
                "inputSchema": tool_info["inputSchema"]
            })
        
        return {
            "jsonrpc": "2.0",
            "id": request.get("id"),
            "result": {
                "tools": tools_list
            }
        }

    def handle_tools_call(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Handle tools/call request."""
        params = request.get("params", {})
        tool_name = params.get("name")
        arguments = params.get("arguments", {})
        
        if tool_name not in self.TOOLS:
            return {
                "jsonrpc": "2.0",
                "id": request.get("id"),
                "error": {
                    "code": -32601,
                    "message": f"Tool not found: {tool_name}"
                }
            }
        
        try:
            # Call the appropriate tool method
            method_name = f"_tool_{tool_name}"
            if hasattr(self, method_name):
                method = getattr(self, method_name)
                result = method(arguments)
                
                return {
                    "jsonrpc": "2.0",
                    "id": request.get("id"),
                    "result": {
                        "content": [
                            {
                                "type": "text",
                                "text": json.dumps(result, indent=2)
                            }
                        ]
                    }
                }
            else:
                raise Exception(f"Tool method not implemented: {tool_name}")
                
        except Exception as e:
            return {
                "jsonrpc": "2.0",
                "id": request.get("id"),
                "error": {
                    "code": -32603,
                    "message": str(e)
                }
            }

    def run(self):
        """Main MCP server loop over stdio."""
        while True:
            try:
                line = sys.stdin.readline()
                if not line:
                    break
                
                line = line.strip()
                if not line:
                    continue
                
                request = json.loads(line)
                method = request.get("method")
                
                if method == "initialize":
                    response = self.handle_initialize(request)
                elif method == "tools/list":
                    response = self.handle_tools_list(request)
                elif method == "tools/call":
                    response = self.handle_tools_call(request)
                else:
                    response = {
                        "jsonrpc": "2.0",
                        "id": request.get("id"),
                        "error": {
                            "code": -32601,
                            "message": f"Method not found: {method}"
                        }
                    }
                
                print(json.dumps(response))
                sys.stdout.flush()
                
            except json.JSONDecodeError as e:
                error_response = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {
                        "code": -32700,
                        "message": f"Parse error: {str(e)}"
                    }
                }
                print(json.dumps(error_response))
                sys.stdout.flush()
            except Exception as e:
                error_response = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {
                        "code": -32603,
                        "message": f"Internal error: {str(e)}"
                    }
                }
                print(json.dumps(error_response))
                sys.stdout.flush()


if __name__ == "__main__":
    # For development, allow disabling SSL verification warnings
    import warnings
    warnings.filterwarnings('ignore', message='Unverified HTTPS request')
    
    server = SplunkSOARMCPServer()
    server.run()