# API Documentation

## Base URL
```
http://localhost:8000/api/v1
```

---

## Health & Status

### GET `/health`
Health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-11-30T12:00:00.000Z",
  "version": "1.0.0",
  "service": "AI Code Documentation Generator"
}
```

---

## Repository Analysis

### POST `/analyze`
Basic repository analysis - returns file list only.

**Request:**
```json
{
  "url": "https://github.com/pallets/flask"
}
```

**Response:**
```json
{
  "files": [
    {
      "path": "src/flask/app.py",
      "language": "python",
      "size": 12345,
      "elements": [
        {
          "type": "function",
          "name": "create_app",
          "start_line": 10,
          "end_line": 50,
          "docstring": "Create Flask application...",
          "parameters": ["config"]
        }
      ],
      "imports": ["werkzeug", "click"],
      "raw_imports": []
    }
  ],
  "metadata": {
    "repository_url": "https://github.com/pallets/flask",
    "total_files": 45,
    "languages": {"python": 45},
    "analysis_time_seconds": 8.23
  }
}
```

---

### POST `/analyze/graph`
Full dependency graph analysis with statistics.

**Request:**
```json
{
  "url": "https://github.com/pallets/flask"
}
```

**Response:**
```json
{
  "nodes": [
    {
      "id": "src/flask/app.py",
      "type": "custom",
      "data": {
        "label": "app.py",
        "language": "python",
        "path": "src/flask/app.py",
        "imports": ["werkzeug", "click"],
        "elements_count": 15
      },
      "position": {"x": 0, "y": 0}
    }
  ],
  "edges": [
    {
      "id": "e0",
      "source": "src/flask/app.py",
      "target": "src/flask/helpers.py",
      "animated": false
    }
  ],
  "metadata": {
    "repository_url": "https://github.com/pallets/flask",
    "total_files": 45,
    "languages": {"python": 45},
    "analysis_time_seconds": 12.5
  },
  "statistics": {
    "most_imported": [
      {"path": "src/flask/helpers.py", "count": 12}
    ],
    "most_importing": [
      {"path": "src/flask/app.py", "count": 8}
    ],
    "isolated_files": [],
    "circular_dependencies": [
      ["src/flask/a.py", "src/flask/b.py", "src/flask/a.py"]
    ]
  }
}
```

**Notes:**
- Node positions are (0,0) - calculate layout client-side using dagre
- Edges show import relationships between files
- Circular dependencies are detected using DFS

---

### POST `/analyze/dependencies`
Lightweight endpoint - statistics only (no graph construction).

**Request:**
```json
{
  "url": "https://github.com/pallets/flask"
}
```

**Response:**
```json
{
  "statistics": {
    "most_imported": [
      {"path": "src/flask/helpers.py", "count": 12}
    ],
    "most_importing": [
      {"path": "src/flask/app.py", "count": 8}
    ],
    "isolated_files": ["src/flask/isolated.py"],
    "circular_dependencies": []
  },
  "metadata": {
    "repository_url": "https://github.com/pallets/flask",
    "total_files": 45,
    "languages": {"python": 45},
    "analysis_time_seconds": 6.1
  }
}
```

---

## AI Documentation Generation

### GET `/generate/documentation/stream`
Stream documentation generation with real-time progress.

**Method:** GET (required for EventSource compatibility)

**Query Parameters:**
- `url` (required): GitHub repository URL

**Example:**
```bash
curl -N "http://localhost:8000/api/v1/generate/documentation/stream?url=https://github.com/pallets/flask"
```

**Response:** Server-Sent Events (SSE) stream

**Event Types:**

#### 1. `log` - Progress messages
```json
{
  "message": "Starting analysis for repository...",
  "level": "info"
}
```

#### 2. `parse_complete` - Repository parsed
```json
{
  "total_files": 45,
  "languages": {"python": 45}
}
```

#### 3. `file_start` - Starting documentation for file
```json
{
  "file_path": "src/flask/app.py",
  "file_number": 1,
  "total_files": 45
}
```

#### 4. `file_complete` - Documentation generated
```json
{
  "file_path": "src/flask/app.py",
  "documentation": "# Flask App Module\n\n## Overview\n...",
  "file_number": 1,
  "total_files": 45
}
```

#### 5. `error` - Error occurred
```json
{
  "error": "Failed to parse file",
  "file_path": "src/flask/broken.py"
}
```

#### 6. `complete` - All documentation generated
```json
{
  "total_files_documented": 45,
  "total_time_seconds": 127.5
}
```

**JavaScript Example:**
```javascript
const eventSource = new EventSource(
  'http://localhost:8000/api/v1/generate/documentation/stream?url=https://github.com/pallets/flask'
);

eventSource.addEventListener('file_complete', (e) => {
  const data = JSON.parse(e.data);
  console.log('Documented:', data.file_path);
  console.log('Content:', data.documentation);
});

eventSource.addEventListener('complete', (e) => {
  const data = JSON.parse(e.data);
  console.log('Done!', data);
  eventSource.close();
});
```

---

### POST `/generate/readme`
Generate comprehensive README.md for repository.

**Request:**
```json
{
  "url": "https://github.com/pallets/flask",
  "summary": "A lightweight WSGI web application framework"
}
```

**Response:**
```json
{
  "content": "# Flask\n\n## Description\nA lightweight WSGI web application framework...\n\n## Features\n- Simple routing\n- Template engine\n...",
  "repository_url": "https://github.com/pallets/flask"
}
```

**Notes:**
- `summary` is optional
- Uses Chain-of-Thought prompting for high-quality output
- Includes: title, description, features, installation, usage, structure, technologies

---

### POST `/generate/unit-test`
Generate unit tests for a specific file.

**Request:**
```json
{
  "url": "https://github.com/pallets/flask",
  "file_path": "src/flask/app.py"
}
```

**Response:**
```json
{
  "test_code": "import pytest\nfrom flask import Flask\n\nclass TestFlaskApp:\n    def test_create_app(self):\n        app = Flask(__name__)\n        assert app is not None\n    ...",
  "file_path": "src/flask/app.py",
  "language": "python"
}
```

**Notes:**
- Generates tests using appropriate framework (pytest, Jest, etc.)
- Covers edge cases and error conditions
- Includes setup/teardown if needed

---

## Rate Limiting

### Global Concurrency
- **Limit:** 5 concurrent LLM calls across all models
- **Enforcement:** asyncio.Semaphore

### Gemini 2.5 Pro
- **RPM (Requests Per Minute):** 2
- **RPD (Requests Per Day):** 50

### Gemini 2.5 Flash
- **RPM:** 10
- **RPD:** 250

### Rate Limiting Algorithm
- **Type:** Sliding window
- **Behavior:** Requests wait (sleep) if limit reached, do not fail immediately
- **Implementation:** Per-model timestamp tracking with automatic cleanup

---

## Error Responses

All errors return JSON with consistent structure:

```json
{
  "error": "ErrorType",
  "message": "Human-readable error message",
  "path": "http://localhost:8000/api/v1/endpoint"
}
```

### Common Error Codes

| Code | Error | Description |
|------|-------|-------------|
| 400 | GitHubError | Repository cloning or access failed |
| 422 | ValidationError | Invalid request data |
| 429 | RateLimitExceeded | API rate limit hit |
| 500 | AIGenerationError | AI generation failed |
| 500 | StorageError | File system operation failed |

**Example Error Response:**
```json
{
  "error": "GitHubError",
  "message": "Failed to clone repository: Repository not found",
  "path": "http://localhost:8000/api/v1/analyze/graph"
}
```

---

## Request/Response Examples

### Python Requests
```python
import requests

# Analysis
response = requests.post(
    'http://localhost:8000/api/v1/analyze/graph',
    json={'url': 'https://github.com/pallets/flask'}
)
data = response.json()

# Streaming
import sseclient
response = requests.get(
    'http://localhost:8000/api/v1/generate/documentation/stream',
    params={'url': 'https://github.com/pallets/flask'},
    stream=True
)
client = sseclient.SSEClient(response)
for event in client.events():
    print(f'{event.event}: {event.data}')
```

### cURL
```bash
# Analysis
curl -X POST http://localhost:8000/api/v1/analyze/graph \
  -H "Content-Type: application/json" \
  -d '{"url": "https://github.com/pallets/flask"}'

# Streaming
curl -N http://localhost:8000/api/v1/generate/documentation/stream?url=https://github.com/pallets/flask

# README
curl -X POST http://localhost:8000/api/v1/generate/readme \
  -H "Content-Type: application/json" \
  -d '{"url": "https://github.com/pallets/flask", "summary": "Web framework"}'
```

---

## Performance Considerations

### Repository Size Guidelines

| Size | Files | Expected Time (Analysis) | Expected Time (Documentation) |
|------|-------|--------------------------|-------------------------------|
| Small | 10-20 | 3-5 seconds | 30-60 seconds |
| Medium | 50-100 | 8-15 seconds | 2-5 minutes |
| Large | 200+ | 20-40 seconds | 10-30 minutes |

### Optimization Tips

1. **Use `/analyze/dependencies` for stats-only** - 2x faster than full graph
2. **Stream documentation generation** - Provides progress feedback
3. **Limit concurrent requests** - Respect global semaphore limit
4. **Monitor rate limits** - Check logs for throttling

---

## Security

### CORS Configuration
- **Allowed Origins:** Configured via `CORS_ORIGINS` environment variable
- **Default:** `["http://localhost:3000", "http://127.0.0.1:3000"]`

### Input Validation
- All requests validated with Pydantic models
- GitHub URLs must start with `https://github.com/`
- File paths sanitized to prevent directory traversal

### Ephemeral Storage
- Repositories cloned to `temp_repos/` directory
- Automatic cleanup via background tasks
- No persistent storage of repository data

---

## Environment Variables

See `.env.example` for complete configuration:

```bash
# Required
GEMINI_API_KEY=your_key_here

# Optional (with defaults)
MAX_CONCURRENT_LLM_CALLS=5
GEMINI_PRO_RPM=2
GEMINI_PRO_RPD=50
GEMINI_FLASH_RPM=10
GEMINI_FLASH_RPD=250
GITHUB_CLONE_TIMEOUT=300
LLM_REQUEST_TIMEOUT=120
```

---

## WebSocket vs SSE

This API uses **Server-Sent Events (SSE)** for streaming, not WebSocket.

**Advantages:**
- Simpler protocol (HTTP-based)
- Auto-reconnection
- Native browser support via `EventSource`
- Works with standard HTTP infrastructure

**Limitations:**
- Unidirectional (server → client only)
- Text-based events only

---

## Monitoring & Logging

### Log Levels
- **INFO:** Normal operations
- **WARNING:** Non-fatal issues (parsing errors)
- **ERROR:** Fatal errors (cloning failures)

### Key Metrics to Monitor
- Rate limit wait times
- Repository cleanup success rate
- Average documentation generation time
- Concurrent request count

---

## Next Steps

1. Test all endpoints with the provided test client (`test_client.html`)
2. Monitor rate limiting behavior
3. Verify cleanup of `temp_repos/` directory
4. Proceed to frontend integration (Phase 4)
