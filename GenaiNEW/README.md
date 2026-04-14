# Natural Language CAD Script Generator (FastAPI + Gemini/Groq)

A full-stack Python backend project that converts natural-language CAD instructions into:
- Blender Python (`bpy`) script text
- CadQuery script text
- Next.js frontend for prompt input and script inspection

The system uses a configurable LLM provider (Google Gemini or Groq) to produce structured component JSON, validates and normalizes it, and then generates merged scripts.

## Project Structure

- app/
  - main.py
  - gemini_service.py
  - parser.py
  - validator.py
  - merger.py
- components/
  - base.py
  - gear.py
  - hole.py
  - cylinder.py
  - utils.py
- requirements.txt
- .env
- cli.py
- sample_prompts.txt
- frontend/
  - app/
    - layout.js
    - page.js
    - globals.css
  - package.json
  - next.config.mjs
  - .env.local.example

## Requirements

- Python 3.12+
- A valid Google Gemini or Groq API key

## Setup (No venv)

1. Install dependencies:

```bash
py -3.12 -m pip install -r requirements.txt
```

2. Update `.env`:

```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_real_key
GEMINI_MODEL=gemini-2.0-flash
GEMINI_SINGLE_REQUEST=true

GROQ_API_KEY=
GROQ_MODEL=llama-3.3-70b-versatile
LOG_LEVEL=INFO
```

Provider switching:

- Use Gemini:

```env
LLM_PROVIDER=gemini
```

- Use Groq:

```env
LLM_PROVIDER=groq
GROQ_API_KEY=your_groq_key
GROQ_MODEL=llama-3.3-70b-versatile
```

After changing provider or keys, restart the backend.

3. Start API server:

```bash
py -3.12 -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

or run from file:

```bash
py -3.12 app/main.py
```

## Frontend (Next.js)

1. Install frontend dependencies:

```bash
cd frontend
npm install
```

2. Create frontend env file:

```bash
copy .env.local.example .env.local
```

3. Start Next.js app:

```bash
npm run dev
```

4. Open:

http://localhost:3000

The frontend calls the backend at `NEXT_PUBLIC_API_BASE_URL`.

## API Usage

### POST /generate

Request body:

```json
{
  "prompt": "Create a gear with 20 teeth and a center hole"
}
```

Example curl:

```bash
curl -X POST "http://localhost:8000/generate" \
  -H "Content-Type: application/json" \
  -d "{\"prompt\":\"Create a gear with 20 teeth and a center hole\"}"
```

Response shape:

```json
{
  "components": [
    {
      "type": "gear",
      "parameters": {
        "teeth": 20,
        "module": 2.0,
        "thickness": 8.0,
        "bore_radius": 3.0,
        "x": 0.0,
        "y": 0.0,
        "z": 0.0
      }
    }
  ],
  "blender_script": "...",
  "cadquery_script": "..."
}
```

## CLI Usage

```bash
py -3.12 cli.py "Create a base 100x50x10 with 4 corner holes"
```

With normalized component JSON output:

```bash
py -3.12 cli.py "Create a cylinder radius 10 height 30" --json
```

## Security Note

Generated scripts are never executed by the API or CLI. They are returned only as text.

## Error Handling

- Invalid Gemini output JSON -> HTTP 502/422 with message
- Missing/invalid parameters -> HTTP 422 with message
- LLM API failures -> HTTP 502 with message
- Quota/rate-limit failures -> HTTP 429 with message
- Unexpected failures -> HTTP 500 with message
