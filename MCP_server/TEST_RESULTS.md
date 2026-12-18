# Test results – docs-and-checklists MCP server

Connected to `docs-and-checklists`

## Discovered tools

### search_documents

Search the local knowledge base (PDF documents) and return the most
    relevant passages with file and page number. Read-only.

readOnlyHint: True

```json
{'properties': {'query': {'description': "What to look for, e.g. 'how does vector search work'", 'maxLength': 200, 'minLength': 3, 'title': 'Query', 'type': 'string'}, 'top_k': {'default': 3, 'description': 'How many passages to return (1-5)', 'maximum': 5, 'minimum': 1, 'title': 'Top K', 'type': 'integer'}}, 'required': ['query'], 'type': 'object', 'title': 'search_documentsArguments'}
```

### get_checklist

Return a checklist for a topic, filtered by level and an optional focus word.
    Read-only: the checklist source is never changed.

readOnlyHint: True

```json
{'properties': {'topic': {'description': 'Which checklist to return', 'enum': ['rag', 'agent', 'mcp_server', 'human_approval'], 'title': 'Topic', 'type': 'string'}, 'level': {'default': 'all', 'description': 'Only basic items, only advanced, or all', 'enum': ['basic', 'advanced', 'all'], 'title': 'Level', 'type': 'string'}, 'focus': {'default': '', 'description': "Optional word to filter items, e.g. 'threshold'", 'maxLength': 50, 'title': 'Focus', 'type': 'string'}}, 'required': ['topic'], 'type': 'object', 'title': 'get_checklistArguments'}
```

## Test cases

| ID | Tool | Arguments | Expected | Got | Pass |
|---|---|---|---|---|---|
| T1 | search_documents | `{'query': 'how does vector search work'}` | ok | ok | ✅ |
| T2 | search_documents | `{'query': 'semantic search', 'top_k': 1}` | ok | ok | ✅ |
| T3 | search_documents | `{'query': 'pizza recipe'}` | ok | ok | ✅ |
| T4 | search_documents | `{}` | error | error | ✅ |
| T5 | search_documents | `{'query': 'ab'}` | error | error | ✅ |
| T6 | search_documents | `{'query': 'vector', 'top_k': 9}` | error | error | ✅ |
| T7 | search_documents | `{'query': 'the and of'}` | error | error | ✅ |
| T8 | get_checklist | `{'topic': 'rag', 'level': 'basic'}` | ok | ok | ✅ |
| T9 | get_checklist | `{'topic': 'mcp_server', 'focus': 'read'}` | ok | ok | ✅ |
| T10 | get_checklist | `{'topic': 'cooking'}` | error | error | ✅ |
| T11 | get_checklist | `{'topic': 'rag', 'focus': 'kubernetes'}` | error | error | ✅ |
| T12 | delete_file | `{'path': 'knowledge/checklists.json'}` | error | error | ✅ |

**12/12 passed**

**Read-only check:** knowledge files unchanged after all calls: True

## Responses

**T1** `search_documents({'query': 'how does vector search work'})`

```
[search_guide.pdf page 4, 3/3 words, 44 hits]
...Which One is Best for Your Business? It depends on your needs: Need a fast, simple search? → Lexical search works well. Want smarter, more relevant results? → Semantic search is the way to go. Looking for deep pattern recognition? → Vector search is your best bet. Sometimes, the best approach is a hybrid search—a mix of keyword search and vector search for maximum accuracy. Key Differences Between...

[search_guide.pdf page 1, 3/3 words, 34 hits]

```

**T2** `search_documents({'query': 'semantic search', 'top_k': 1})`

```
[search_guide.pdf page 4, 2/2 words, 38 hits]
...Which One is Best for Your Business? It depends on your needs: Need a fast, simple search? → Lexical search works well. Want smarter, more relevant results? → Semantic search is the way to go. Looking for deep pattern recognition? → Vector search is your best bet. Sometimes, the best approach is a hybrid search—a mix of keyword search and vector search for maximum accuracy. Key Differences Between...
```

**T3** `search_documents({'query': 'pizza recipe'})`

```
No passages found for 'pizza recipe'.
```

**T4** `search_documents({})`

```
Error executing tool search_documents: 1 validation error for search_documentsArguments
query
  Field required [type=missing, input_value={}, input_type=dict]
    For further information visit https://errors.pydantic.dev/2.14/v/missing
```

**T5** `search_documents({'query': 'ab'})`

```
Error executing tool search_documents: 1 validation error for search_documentsArguments
query
  String should have at least 3 characters [type=string_too_short, input_value='ab', input_type=str]
    For further information visit https://errors.pydantic.dev/2.14/v/string_too_short
```

**T6** `search_documents({'query': 'vector', 'top_k': 9})`

```
Error executing tool search_documents: 1 validation error for search_documentsArguments
top_k
  Input should be less than or equal to 5 [type=less_than_equal, input_value=9, input_type=int]
    For further information visit https://errors.pydantic.dev/2.14/v/less_than_equal
```

**T7** `search_documents({'query': 'the and of'})`

```
Error executing tool search_documents: Query has no searchable words. Try something like 'semantic search'.
```

**T8** `get_checklist({'topic': 'rag', 'level': 'basic'})`

```
RAG pipeline checklist (basic, 5 items)
[ ] Load and clean the source documents
[ ] Pick a chunk size and overlap, and compare at least two strategies
[ ] Use cosine distance in the vector store
[ ] Set a relevance score threshold and refuse below it
[ ] Return sources (page numbers) with every answer
```

**T9** `get_checklist({'topic': 'mcp_server', 'focus': 'read'})`

```
MCP server checklist (all, 2 items)
[ ] Mark read-only tools with readOnlyHint
[ ] Only read from an allow-listed folder
```

**T10** `get_checklist({'topic': 'cooking'})`

```
Error executing tool get_checklist: 1 validation error for get_checklistArguments
topic
  Input should be 'rag', 'agent', 'mcp_server' or 'human_approval' [type=literal_error, input_value='cooking', input_type=str]
    For further information visit https://errors.pydantic.dev/2.14/v/literal_error
```

**T11** `get_checklist({'topic': 'rag', 'focus': 'kubernetes'})`

```
Error executing tool get_checklist: No all items in the 'rag' checklist mention 'kubernetes'. Try another word or leave focus empty.
```

**T12** `delete_file({'path': 'knowledge/checklists.json'})`

```
Unknown tool: delete_file
```
