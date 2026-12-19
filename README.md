

A lightweight, terminal-based AI chat assistant built with Python. This project features an interactive chat loop to communicate with local AI models using the OpenAI API format and Ollama, and demonstrates advanced agentic behaviors like **Tool Calling**.

## Features
- **Interactive Chat Loop:** Continuous terminal-based conversation until you decide to exit.
- **Local LLM Integration:** Powered by Ollama, allowing you to run models locally without incurring cloud API costs.
- **OpenAI API Standard:** Utilizes the official `openai` Python package, making it easily adaptable to cloud models if needed.
- **Secure Configuration:** Uses environment variables to securely manage API keys and base URLs.
- **Agentic Tool Calling:** The LLM can autonomously decide to run local Python functions (like checking the weather or calculating math) to answer complex queries.

## Prerequisites
Before you begin, ensure you have the following installed:
- Python 3.x
- Ollama (with at least one model downloaded, e.g., `ollama run qwen2.5:3b` or `llama3.2`)

---

## Core AI Concepts Implemented

### 1. Handling Statelessness
LLMs are naturally stateless—they don't have built-in memory. Every API call is a brand new request, and the model forgets the previous turn immediately. 
* **The Fix:** To give the illusion of memory (like ChatGPT or Claude), we send the entire conversation history back to the model on every single API call.
* **Role Management:** We use `"role": "user"` and `"role": "assistant"` in our message history array so the LLM knows which messages it wrote and which ones the user wrote.

### 2. Managing the Context Window
Models cannot read unlimited text at once. The maximum amount of text a model can process in one call is its **Context Window**, measured in tokens. If the conversation history gets too long, it causes API failures, slow responses, and higher costs.
* **Solutions for scaling:**
  * *Sliding Window:* Dropping the oldest messages when a limit is reached.
  * *Summarization:* Asking the LLM to summarize past context before it gets too long.
  * *RAG (Retrieval-Augmented Generation):* Storing history in a vector database and only pulling relevant past chats.

### 3. System Prompts (Personality)
To give the AI a specific personality or behavior rules (e.g., "Act like a technical expert" or "Always answer within 20 words"), we inject a message at the very beginning of the array with `"role": "system"`. This fundamentally guides how the model generates all future responses.

---

## Tool Calling Architecture

Instead of just chatting, this assistant acts as an **Agent**. It has access to a toolkit of Python functions. 

### The Tool Execution Cycle
When a user asks a complex question, the program follows this exact 5-step loop:

<img width="301" height="473" alt="image" src="https://github.com/user-attachments/assets/92a4f1d8-328f-4326-8d34-7da7ba567a7d" />


1. **Tool Definitions + Messages:** The user asks a question (e.g., *"What's the weather in Paris?"*). The system sends this query along with a JSON list of available tools to the LLM.
2. **Tool Calls:** The LLM realizes it needs external data and replies with a `tool_call` request (e.g., `get_weather("Kharagpur")`) instead of generating standard text.
3. **Execute Function Code:** The Python script intercepts this request, maps it to the local function, and executes the actual Python code to get the result (e.g., `{"temperature": 14}`).
4. **Results (Second Call):** The script appends the function's output to the message history and sends all prior messages + the new tool data back to the LLM.
5. **Final Response:** The LLM reads the tool's output and formats it into a natural, human-readable response (e.g., *"It's currently 14°C in Kharagpur."*).

### Available Tools
* **`get_current_time`**: Returns the live system date and time.
* **`get_city_weather(city)`**: Hits the `wttr.in` API to fetch real-time weather data.
* **`calculate(num1, num2, operation)`**: Safely performs exact math operations.

### Why give an LLM a Calculator?
LLMs are probabilistic text engines, not calculators. They guess the next word based on patterns. For large numbers, they often "hallucinate" the wrong answer because they view numbers as text tokens rather than mathematical values.

Turning the AI into a Desktop Assistant

Most basic AI scripts just hit public APIs and print text. I wanted to push this project further by giving the agent actual read/write access to my local machine, turning it into a proper desktop assistant. 

Instead of relying on external web services, I added tools that use Python's built-in system libraries:

* **Browser Automation (`open_website`):** The AI can now physically launch my OS's default web browser and navigate to URLs using the `webbrowser` module. If I type *"Open my GitHub profile"*, it parses the intent and opens the window for me.
* **System Health Monitor (`get_system_info`):** Using the `shutil` and `platform` libraries, the agent can inspect my local hardware. It reads my root drive, calculates raw bytes into Gigabytes, and returns my OS version and free storage space.

## Architecture Notes: Fixing the "One-Pass" Problem

While building this, I realized the current architecture has a major flaw: it only does a single pass. 

Right now, the execution flow is strictly linear: 
User Prompt -> LLM picks a tool -> Python runs the tool -> LLM generates the final response. 

But this completely breaks down for dependent, multi-step questions. For example, if I ask, *"What's the weather at my current location?"* The LLM correctly decides to call the `get_location` tool first. The backend returns "Kharagpur". But because the code is linear, the LLM is forced to reply immediately. It just says "You are in Kharagpur" and the chat loop resets. It never gets the chance to actually check the weather.

### The Fix: Adding an Inner Agent Loop
To solve this, my next step is upgrading the main script to use a chained tool-calling loop (a basic ReAct loop).

Instead of forcing an answer after one tool execution, I'll wrap the LLM call in an inner `while` loop. Once a tool returns data, the code will hand that context *back* to the LLM and let it decide:
1. **"I need more info"** -> It fires another tool (e.g., now that it knows I'm in Kharagpur, it calls `get_city_weather("Kharagpur")`).
2. **"I'm done"** -> It generates the final text response to the user and breaks the loop.

This is the exact logic gap between a simple API wrapper and an autonomous agent, and it's what I'm currently implementing.
**The Fix:** I wrapped the orchestration layer in an inner agent loop (a basic **ReAct** loop). Now, when a tool returns data, the code hands that context *back* to the LLM and lets it decide:
1. **"I need more info"** -> It fires another tool in the chain (e.g., calls `get_city_weather("Kharagpur")`).
2. **"I'm done"** -> It generates the final text response and breaks the loop.

### Safety & Error Handling (Self-Healing)
Running autonomous loops locally introduced some interesting engineering challenges that I had to solve:
- **The Infinite Loop of Death:** If the AI hallucinates or gets confused, it can get stuck calling the same tool forever. I implemented a `MAX_STEPS` limit using a Python `for-else` block. If the AI hits 5 steps without answering, it forces a safe fallback message and breaks the loop to prevent crashes.
- **Self-Healing Tool Crashes:** If a Python function fails (like an API timeout), it used to crash the whole app. Now, I wrap tool executions in `try-except` blocks. If a tool fails, the error is caught, converted to a string, and fed *back* to the LLM. The AI actually reads its own error and apologizes or tries another approach.

---

## Known Limitations & Future Scope

Building this revealed some of the current fundamental limits of autonomous agents, especially on local hardware. Here is what I plan to tackle next:

1. **The Loop Tax (Time & Tokens):** Every iteration of the ReAct loop forces the local model to re-read the entire chat history and all 7 JSON tool schemas. It's computationally heavy. *Future fix: Tool consolidation (e.g., combining IP fetching and weather checking into one single tool).*
2. **Cascading Failures:** If Tool 1 returns a hallucinated or slightly wrong answer, Tool 2 will use that bad data, ruining the whole chain. *Future fix: Implementing self-correction system prompts ("If data looks suspicious, stop and ask the user for clarification before proceeding").*
3. **Small Model Planning Struggles:** Lightweight local models (like 1B or 3B parameters) struggle to juggle 7+ tools and can sometimes call them in the wrong order. *Future fix: Forcing a "Plan-and-Solve" architecture where the model is required to output a `<thought>` block detailing its numbered plan before it is allowed to execute any tools.*
4. **Prompt Injection & Security Risks:** Because this agent has read/write access to my local system (e.g., opening browsers, reading system info), it is vulnerable to prompt injection. A malicious input could trick the LLM into ignoring its system prompt and executing unauthorized, destructive tools. *Future fix: Sandboxing the execution environment, implementing strict input sanitization, and adding an "approval-in-the-loop" step where the agent must ask for explicit Y/N permission before running any system-level commands.*

---

## Developer Tooling & Debug Mode

When building autonomous loops, relying on basic `print()` statements quickly pollutes the terminal and makes it impossible to see what the agent is actually doing under the hood. To solve this, I implemented a custom logging system.

### Environment-Based Debugging
Instead of deleting `print` statements after testing, I introduced a `DEBUG` environment variable toggle in the `.env` file. 
- **Production Mode (`DEBUG=False`):** The user sees a clean, simple chat interface.
- **Developer Mode (`DEBUG=True`):** The terminal reveals the exact mechanical steps the code takes, including the raw JSON payloads being sent to and from the tools.

### Terminal Styling (ANSI Escape Codes)
To make the CLI visually distinct, I implemented terminal colorization from scratch without relying on heavy third-party libraries like `colorama`. 
Using native **ANSI Escape Codes** (e.g., `\033[91m` for red), I separated the UI styling logic into a dedicated `Utilities/utilities.py` module. This ensures the main orchestration loop (`app.py`) and tool definitions (`tools.py`) remain strictly focused on logic, adhering to the principle of separation of concerns.
# Streaming LLM Assistant with Tool Calling

I was building a simple AI assistant and noticed the TTFT (Time To First Token) was way too high when waiting for the full JSON response to generate. To fix the lag, I rewrote the core to handle true streaming. 

The tricky part was handling function/tool calls while streaming. When the model decides to use a tool (like fetching the weather for two different cities at once), it stops streaming text and starts streaming the tool arguments in interleaved chunks. This repo handles mapping those chunks by their index, reconstructing the JSON strings, executing the tools, and sending the results back to the model for the final streamed answer.

## What it does
- **Instant terminal output**: Uses `stream=True` and `flush=True` to print tokens exactly as they arrive.
- **Parallel Tool Calling**: Safely parses the `delta.tool_calls` array, accumulates the fragmented arguments, and fires off multiple tools simultaneously.
- **OpenAI API Compatible**: Works with the official OpenAI API, or local endpoints like Ollama/vLLM (tested with Qwen).

## Setup

1. Make sure you have the `openai` and `python-dotenv` packages installed.
2. Create a `.env` file in the root directory:
```text
base_url=your_api_endpoint_here
api_key=your_api_key_here
MODEL=your_model_name
## Graceful Stream Interruption (Ctrl+C)
If the model starts generating a massive wall of text or you realize you made a typo in your prompt, you don't want to kill the entire Python script just to stop it. 

I added a `try-except KeyboardInterrupt` block around the streaming execution. Now, if you hit `Ctrl+C` while the assistant is streaming, it catches the interrupt, immediately stops printing tokens, clears any pending tool calls, and cleanly drops you right back into the chat loop so you can ask your next question. No ugly Python traceback errors, just a clean exit back to the input prompt.
```
### Vector Embeddings & Semantic Search (RAG)
* **Tokenization & Vector Mapping:** Breaks down input text into tokens and maps each token ID to a high-dimensional dense vector that captures its deep semantic meaning.
* **Mathematical Similarity Matching:** Calculates the semantic relationship between the user's query and stored knowledge by computing the dot product (or cosine similarity) between their respective vectors.
* **Retrieval-Augmented Generation (RAG):** Uses this vector math to perform lightning-fast context retrieval, fetching the most highly correlated documents from a vector database (e.g., PostgreSQL with `pgvector`) and injecting them directly into the LLM's prompt.
*  Basically whenever a query is generated , we find the most similar vector db (by dot product ) of that query , this thing is called semantic search(it searches for similar things not exact literal words) .

## Semantic Search over Documents (doc_search.py)

This is the retrieval part of the assistant. You drop `.txt` files into a knowledge base folder, ask a question in plain English, and it finds the files most related to the question by *meaning*, not by matching keywords.

For example, asking "How many days will I get for maternity leave?" should surface the leave policy file even if it never uses those exact words.

### How it works

1. **Load documents.** Every `.txt` file in the knowledge base folder is read into a list of `{source, text}` entries.
2. **Embed documents.** Each document's text is converted into an embedding vector (a list of numbers that captures its meaning) using a local embedding model.
3. **Embed the query.** The user's question goes through the same embedding model.
4. **Score with cosine similarity.** The query vector is compared with every document vector. A score near 1 means very similar, near 0 means unrelated.
5. **Return the top-k.** Results are sorted by score and the best `k` matches are returned.

### Tech used

- Python, NumPy (for the cosine similarity math)
- Ollama running locally, with `nomic-embed-text` for embeddings
- The `openai` Python client pointed at Ollama's OpenAI-compatible endpoint
- `python-dotenv` for config



### Known limitations 

This is a first working version, so it has some clear weak spots:

1. **Whole-file embeddings are blurry.** Each file becomes a single vector, so for long documents the vector is basically an average of many topics. *Fix:* split documents into smaller overlapping chunks and embed each chunk, so matches point to the exact relevant paragraph.
2. **Embeddings are recomputed on every run.** Nothing is saved, so every restart re-embeds all files. *Fix:* save vectors to disk (JSON or `.npy`) and only re-embed files that are new or changed (tracked by modified time or a hash).
3. **Context size will become a problem.** The plan is to send the user's question plus the top matches to an LLM to generate the final answer. With whole large files, that can easily exceed the LLM's context window. *Fix:* chunking again. Only a few small chunks get sent instead of full files.
4. **Top-k always returns something.** Even if every document is irrelevant, it still returns the "least irrelevant" ones. *Fix:* add a minimum similarity threshold, tuned by testing known-relevant and known-irrelevant queries on the chosen embedding model, and have the assistant say "I don't know" when nothing passes.
<img width="1612" height="1057" alt="IMG_0190" src="https://github.com/user-attachments/assets/304f13b9-c7a8-4e71-9fce-6560e91e9008" />

## Chunking and Saved Embeddings (chunks_search.py)

The first version of the search embedded each `.txt` file as one big vector and rebuilt everything on every run. This update fixes both problems.

### What changed

**1. Section-based chunking**

My knowledge base files are written in sections: a heading line, its content, then a blank line. For example:

```
Hiring Process - Offer
The offer letter is sent within 5 working days after the final round...
```

Instead of embedding the whole file, each section (heading + content) is now one chunk. I split on blank lines, strip whitespace, and skip empty parts. The heading stays inside the chunk text on purpose, because it carries the topic and helps the embedding match questions like "how long do I have to accept the offer?"

Each chunk is stored like this:

```python
{"source": "hiring_process.txt", "chunk_id": 2, "text": "...", "vector": [ ... ]}
```

Search now returns the exact section that matched, not just a file name, so the result shows *where* in the document the answer is.

**2. Saved vector store**

Embedding every chunk on every run was slow and wasteful. Now the chunks and their embeddings are saved to a JSON file after the first run.

- **First run:** load files, chunk them, embed them, save to the vector store file.
- **Later runs:** load the saved file and skip all the embedding work.

The path comes from `VECTOR_STORE_FILE` in `.env` and is resolved relative to the script, so it works no matter which folder I run it from.

### Updated pipeline

```
.txt files -> split into sections -> embed each chunk -> save to JSON
                                                            |
user query -> embed query -> cosine similarity vs. chunks <-+ (loaded on later runs)
                                  |
                          top-k matching sections
```
### Limitations and how I plan to fix them

**1. The saved cache goes stale.**
If I edit, add, or delete a `.txt` file, the program still loads the old JSON and searches outdated text. Right now I delete the file by hand.
*Fix:* store a hash of each file's content next to its chunks. On startup, compare hashes: reuse chunks for unchanged files, re-embed only new or changed files, and drop chunks for deleted ones.

**2. Changing the embedding model breaks the cache.**
Different models produce vectors in different spaces, so the saved vectors are meaningless for the new model. If the dimensions differ, the similarity math crashes. If the dimensions happen to match, it doesn't crash but gives wrong rankings, which is worse.
*Fix:* save the model name in the cache metadata and rebuild everything when it doesn't match the current `EMBED_MODEL`.

**3. One API call per chunk.**
Each chunk is embedded in a separate request, which adds overhead. The embeddings endpoint accepts a list of inputs.
*Fix:* embed chunks in batches (for example 32 at a time) and match results back by position. Since Ollama runs locally the gain may be modest, so I plan to measure the time before and after rather than assume a speedup.

### Sample output
<img width="959" height="565" alt="image" src="https://github.com/user-attachments/assets/362db121-5fb2-4786-9db7-9e7746ddfd88" />


**A limitation visible in this output:** the third result, *Leave Policy - Earned Leave* (0.61), has nothing to do with maternity, yet it scores the same as the genuinely relevant *Medical Policy - Maternity Cover* (0.61). Top-k always returns k results, so weak matches show up even when they don't answer the question. Cosine scores from this model also sit in a narrow band, so a bad match can look close to a good one.

*Planned fix:* add a minimum similarity threshold, tuned by testing relevant and irrelevant queries on this embedding model. Since a plain cutoff could also drop borderline-useful chunks like the maternity cover one, I also want to try re-ranking the top results before sending them to the LLM.

## Adding RAG to the Main Assistant

After building the retrieval part, I added RAG to my main AI assistant file. The agent already supported tool calling, so the main change was one new tool, `search_knowledge_base`, which runs the semantic search and returns the most relevant chunks from the knowledge base. A few lines in the system prompt tell the model when to call it and to answer company questions only from what it returns.
The flow is as shown in the image :-
<img width="1624" height="1658" alt="IMG_0194" src="https://github.com/user-attachments/assets/c6376293-375c-4bf2-853a-df5dcead5b41" />

## Adding RAG to the Agent (rag.py + search_knowledge_base tool)

Until now the agent could only answer from the model's own knowledge or from tools like weather and time. This update lets it answer questions about a company knowledge base (leave, medical, HR, hiring, tech processes, incident reports, travel expenses) using the semantic search I built earlier.

Example of working :-
<img width="928" height="170" alt="image" src="https://github.com/user-attachments/assets/c00c818d-9fab-4823-9c21-6b45023a3630" />


But how is Chroma Vector database searching faster than our brute force approach of finding cosine similarity and then returning top k highest scores . 
<img width="1600" height="1590" alt="WhatsApp Image 2026-12-16 at 13 16 26 (1)" src="https://github.com/user-attachments/assets/66d0837a-fc31-4f02-91e4-41089b6f8493" />

<img width="498" height="394" alt="image" src="https://github.com/user-attachments/assets/5817d582-dbd0-430b-8ef2-b7d0605b2539" />

<img width="1448" height="1599" alt="WhatsApp Image 2026-12-16 at 13 25 31 (1)" src="https://github.com/user-attachments/assets/855c2584-bdbc-4e82-8b45-418c619fd09a" />

## Chat History (memory.py)

Until now, every time I closed the assistant it forgot the whole conversation. This update gives it chat history in the style of ChatGPT or Claude: conversations are saved automatically, and I can come back to them later or start fresh.

### What it does

- **Auto-saves every conversation.** After each finished turn, the chat is written to its own JSON file in a chats folder.
- **Offers to resume on startup.** When I launch the assistant, it asks whether I want to continue my most recent chat.
- **Slash commands** while chatting:
  - `/new` starts a fresh conversation (the old one stays saved)
  - `/chats` lists all saved chats, newest first, with title, message count and last-updated time
  - `/resume` lets me pick a saved chat by number and continue it

### How it works

Each chat is one JSON file named after the time it started, with three fields: a `title`, an `updated` timestamp, and the full list of `messages`. The title is the start of the first thing I asked, cut to 50 characters.

A few decisions I made on purpose:

- **The system prompt is not saved in the chat files.** It's added fresh every time a chat is loaded. If I edit the prompt later, old chats pick up the new version instead of being stuck with the old one.
- **Tool calls and results are saved too**, so a resumed chat still has the context of what the assistant looked up (weather, knowledge base searches, and so on).
- **Unreadable files are skipped.** If a chat file is empty or corrupted, the list ignores it and prints a warning instead of crashing.
- **Paths come from `.env`**, so the chats folder can be changed without touching the code.

### Setup

Add this to your `.env`:

```
# folder where chats are saved
CHAT_FOLDER=chat_history
```

One thing that bit me: `python-dotenv` only treats `#` as a comment when there's a **space before it**. I originally wrote `CHAT_FOLDER=chat_history# for storing chats`, and the comment became part of the folder name. Put comments on their own line, or leave a space before the `#`.

Add the chats folder to `.gitignore`, since it holds my conversations in plain text.
We can see this feature working well here :-
<img width="956" height="474" alt="image" src="https://github.com/user-attachments/assets/e17201db-d4ea-48f4-99f5-dd5fd98f591a" />

We can see the chat history being saved in this folder here 
<img width="935" height="529" alt="image" src="https://github.com/user-attachments/assets/3470744b-90c5-4ea4-9a3c-b34687266de2" />


