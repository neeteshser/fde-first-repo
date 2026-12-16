# MCP sample results

## 1. Official sample server (server-everything)
```
Connected to: mcp-servers/everything

TOOLS (16)
 - echo: Echoes back the input string
 - get-annotated-message: Demonstrates how annotations can be used to provide metadata
 - get-env: Returns all environment variables, helpful for debugging MCP
 - get-header-params: Returns its region argument and the Mcp-Param-Region HTTP he
 - get-resource-links: Returns up to ten resource links that reference different ty
 - get-resource-reference: Returns a resource reference that can be used by MCP clients
 - get-structured-content: Returns structured content along with an output schema for c
 - get-sum: Returns the sum of two numbers
 - get-tiny-image: Returns a tiny MCP logo image.
 - gzip-file-as-resource: Compresses a single file using gzip compression. Depending u
 - trigger-list-changed: Sends a notifications/<list>/list_changed for the tool, prom
 - trigger-log-messages: Sends one log message at each logging level during the call.
 - trigger-long-running-operation: Demonstrates a long running operation with progress updates.
 - trigger-resource-update: Sends a notifications/resources/updated for a resource URI. 
 - toggle-simulated-logging: Toggles simulated, random-leveled logging on or off. Depreca
 - toggle-subscriber-updates: Toggles simulated resource subscription updates on or off. D

RESOURCES (8 fixed, 4 templates)
 - demo://resource/static/document/architecture.md
 - demo://resource/static/document/extension.md
 - demo://resource/static/document/features.md
 - demo://resource/static/document/how-it-works.md
 - demo://resource/static/document/instructions.md
 - demo://resource/dynamic/text/{resourceId}  (template)
 - demo://resource/dynamic/blob/{resourceId}  (template)
 - demo://resource/collection/by-category/{category}  (template)
 - demo://resource/collection/item/{itemId}  (template)

PROMPTS (4)
 - simple-prompt  args=[]
 - args-prompt  args=['city', 'state']
 - completable-prompt  args=['department', 'name']
 - resource-prompt  args=['resourceType', 'resourceId']

TOOL CALLS
 - echo({'message': 'hello mcp'}) -> error=False | Echo: hello mcp
 - get-sum({'a': 2, 'b': 3}) -> error=False | The sum of 2 and 3 is 5.
 - get-sum({'a': 2}) -> error=True | Input validation error: Invalid arguments for tool get-sum: b: Invalid input: expected number, received undefined

READ RESOURCE demo://resource/static/document/architecture.md
# Everything Server – Architecture

**Architecture
| [Project Structure](structure.md)
| [Startup Process](startup.md)
| [Server Features](features.md)
| [Extension Points](extension.md)
| [How It Wor

GET PROMPT args-prompt({'city': 'Pune', 'state': 'MH'})
 [user] What's weather in Pune, MH?
```

## 2. My server (notes_server.py)
```
Connected to: learning-notes

TOOLS (1)
 - search_notes: Search my day notes for a keyword. Returns matching lines wi

RESOURCES (1 fixed, 1 templates)
 - notes://index
 - notes://{name}  (template)

PROMPTS (1)
 - summarize_note  args=['name']

TOOL CALLS
 - search_notes({'keyword': 'ollama'}) -> error=False | [rag] Same 12-page PDF as before. Embeddings are all-MiniLM-L6-v2, stored in Chroma (cosine). The LLM is gpt-oss-20b on Groq, and rag.py can switch to
 - search_notes({'keyword': 'kubernetes'}) -> error=False | No notes mention 'kubernetes'.
 - search_notes({}) -> error=True | Error executing tool search_notes: 1 validation error for search_notesArguments
keyword
  Field required [type=missing, input_value={}, input_type=dic

READ RESOURCE notes://hitl
# Human approval notes (day 14)

## Workflow

![Human approval workflow](hitl.svg)

Same graph as day 13, but nothing gets accepted until a person says yes at human_review.

## How the pause works

hu

GET PROMPT summarize_note({'name': 'rag'})
 [user] Read the resource notes://rag and summarize it in 3 short bullets for a beginner.
```
