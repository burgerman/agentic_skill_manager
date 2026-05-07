# 🧩 Agentic Skill Manager (ASM)
**The universal package manager for AI Agent Harnesses.**

## 📖 Context: The "Harness Engineering" Bottleneck
As the AI industry shifts from basic prompting to building deterministic systems wrapped around probabilistic models (**Harness Engineering**), developers face a massive bottleneck: everyone is building agent harnesses in silos. 

If Harness Engineering is the discipline (like Microservices), the Agentic Skill Manager (ASM) is the package ecosystem (like NPM). 
Currently, developers practicing Harness Engineering are building their tools, skills, and verification loops in complete silos. They are manually writing custom YAML files, custom markdown instructions, and bespoke Python scripts for every single agent they deploy. 
What values the ASM can bring to this are to directly solve the bottleneck of Harness Engineering: 
- **Standardization**: Instead of a developer writing a custom web-scraping skill for the specific harness, they just run an equivalent of "npm install sql_executor" from the skill manager. 

- **Discovery**: When an orchestrator is building its runtime harness, it can dynamically query the ASM to find the exact constraints or tools needed for the task at hand. 

- **Reliability**: Harness Engineering is all about reliability. By pulling open-source, community-tested skills from a unified manager, developers can trust that the components of their harness actually work.

ASM solves this by providing a unified platform to package, discover, and inject reusable agentic skills. It allows developers to stop reinventing the wheel and focus on the core reasoning of their AI systems, knowing that the skills they import have built-in guardrails and predictable I/O schemas.

## 🛡️ Production-Grade Features

ASM is designed for **Harness Engineering**, providing more than just tool discovery:

- **Stateful Management**: Skills can implement the `StatefulSkill` protocol (using `initialize` and `shutdown` hooks) to manage persistent resources like database connection pools or authenticated API sessions.
- **Strict Safety Guardrails**: Built-in Pydantic v2 validation ensures that parameters are sanitized *before* execution. For example, the `SQLExecutor` uses field validators to block destructive SQL (DELETE, DROP, etc.) at the schema level.
- **Dynamic Import & Verification**: Acting as the "NPM for Skills", ASM allows an orchestrator to dynamically download the package and strictly verifies that all pip dependencies are present in the local environment *before* attempting to load the python code, preventing catastrophic runtime `ImportError`s.
- **Complex Schema Validation**: Leverage the full power of Pydantic for multi-stage input validation and output structured data.

---

## 📂 Project Structure
```text
agentic-skill-manager/
├── asm/
│   ├── __init__.py      # Package exports
│   ├── model.py         # Pydantic v2 models & SkillCards
│   ├── core.py          # Base AgenticSkillManager & Semantic Discovery
│   ├── client.py        # Async ASMClient (Dynamic Import & Adapters)
│   ├── exceptions.py    # Custom error hierarchy
│   └── server/
│       ├── __init__.py
│       ├── config.py    # Server settings
│       └── main.py      # FastAPI application & registry endpoints
├── skills/
│   ├── __init__.py
│   └── sql_executor.py  # Production-grade example skill
├── tests/               # Comprehensive pytest suite
├── pyproject.toml       # uv dependency management
└── README.md
```

---

## 🚀 Quick Start

### 1. Prerequisites
- Python 3.10+
- [uv](https://github.com/astral-sh/uv) installed

### 2. Installation
```bash
# Clone the repository and sync dependencies
uv venv
uv pip install -e ".[dev]"
```

### 3. Run the ASM Server
```bash
./.venv/bin/python -m uvicorn asm.server.main:app --reload
```

---

## 🛠 Usage

### Registering and Discovering Skills

Developers can register their skills to the hub, and AI Agents can dynamically discover and import them.

```python
import asyncio
from asm import ASMClient

async def example():
    client = ASMClient("http://localhost:8000")
    
    # 1. Semantic Discovery
    # The agent asks the hub for a 'database' skill
    cards = await client.discover_skills("database")
    print(f"Found best match: {cards[0].name}")
    
    # 2. Dynamic Import (The "NPM for Skills" feature)
    # Automatically downloads the package, installs dependencies, and instantiates the skill locally.
    sql_skill_instance = await client.import_skill_by_query("database", auto_install=True)
    
    # 3. Local Execution within the Orchestrator's Harness
    await sql_skill_instance.initialize()
    result = await sql_skill_instance.execute({"query": "SELECT * FROM users"})
    print(f"Execution Result: {result}")

if __name__ == "__main__":
    asyncio.run(example())
```
ss
    await sql_skill_instance.initialize()
    result = await sql_skill_instance.execute({"query": "SELECT * FROM users"})
    print(f"Execution Result: {result}")

if __name__ == "__main__":
    asyncio.run(example())
```
