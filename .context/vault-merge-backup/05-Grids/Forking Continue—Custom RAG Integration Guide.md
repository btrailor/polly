---
title: Forking Continue—Custom RAG Integration Guide
created: 2025-12-01
updated: 2026-01-04
domain: grids, sigils
stage: knowledge
tags:
  - llm
  - code
  - rag
  - infrastructure
  - self-hosted
  - reference
aliases:
  - Forking Continue
  - Custom RAG Integration
---
## Building Your Own AI Coding Assistant (No Subscription)

This guide walks you through forking Continue, integrating your filesystem RAG system, and customizing it for your polymathic workflow.

**Goal**: Create a personalized AI coding assistant that:
- Queries your entire knowledge base (Obsidian + code + docs)
- Works with local models (Ollama)
- Falls back to cloud when needed
- Costs $0/month forever
- You own and control completely

**Timeline**: 4-8 weeks part-time (10-20 hours/week)

---

## Table of Contents

1. [Why Fork Continue](#why-fork-continue)
2. [Prerequisites](#prerequisites)
3. [Phase 1: Fork and Setup](#phase-1-fork-and-setup)
4. [Phase 2: Understand Codebase](#phase-2-understand-codebase)
5. [Phase 3: Add RAG Integration](#phase-3-add-rag-integration)
6. [Phase 4: Enhanced Codebase Indexing](#phase-4-enhanced-codebase-indexing)
7. [Phase 5: Custom UI/UX](#phase-5-custom-uiux)
8. [Phase 6: Build and Deploy](#phase-6-build-and-deploy)
9. [Phase 7: Maintenance](#phase-7-maintenance)
10. [Advanced Features](#advanced-features)

---

## Why Fork Continue

### What Continue Already Has

✅ **Working VS Code extension**
- Chat sidebar
- Inline editing (Cmd+I)
- Tab completion
- Context providers

✅ **Multi-model support**
- Ollama (local)
- OpenAI, Anthropic (cloud)
- Custom APIs

✅ **Open source** (Apache 2.0 license)
- ~60k lines TypeScript/React
- Active community
- Well-documented

✅ **Extension marketplace**
- Can publish your fork
- Auto-updates

### What You'll Add

🔧 **Your RAG system integration**
- Filesystem-wide search
- Obsidian vault queries
- Document context

🔧 **Better codebase indexing**
- Tree-sitter parsing
- Semantic chunking
- Vector search

🔧 **Custom features**
- Domain-specific prompts
- Polymathic workflows
- Your preferred UX

### Why Not Build From Scratch

**Continue gives you**:
- 60k lines of working code
- VS Code integration (complex)
- UI components
- Model abstractions
- Community support

**Building from scratch requires**:
- 6-12 months
- Deep VS Code API knowledge
- Everything from UI to LSP

**Forking is 10x faster.**

---

## Prerequisites

### Skills Needed

**Required**:
- Basic TypeScript (you'll learn as you go)
- Python (for RAG backend)
- Git basics
- Command line comfort

**Helpful but not required**:
- React (for UI customization)
- VS Code extension API
- Node.js/npm

### Software Requirements

```bash
# Install Node.js (v18+)
brew install node

# Install pnpm (Continue uses this instead of npm)
npm install -g pnpm

# Install VS Code
brew install --cask visual-studio-code

# Your existing setup
# - Ollama (should already be running)
# - Your RAG server (from earlier guides)
```

### Time Commitment

**Realistic timeline**:
- Week 1: Setup and exploration (10 hours)
- Week 2: RAG integration (15 hours)
- Week 3: Testing and refinement (10 hours)
- Week 4: Custom features (10 hours)

**Total**: 45-60 hours over 4-6 weeks

---

## Phase 1: Fork and Setup

### Step 1.1: Fork Repository

```bash
# 1. Go to GitHub
open https://github.com/continuedev/continue

# 2. Click "Fork" button (top right)
#    - Owner: YOUR_GITHUB_USERNAME
#    - Repository name: continue (or "polymathic-continue")
#    - Description: "Custom fork with RAG integration"
#    - Create fork

# 3. Clone YOUR fork
cd ~/Code
git clone https://github.com/YOUR_USERNAME/continue.git
cd continue

# 4. Add upstream remote (to pull updates later)
git remote add upstream https://github.com/continuedev/continue.git

# 5. Verify remotes
git remote -v
# Should show:
# origin    https://github.com/YOUR_USERNAME/continue.git (your fork)
# upstream  https://github.com/continuedev/continue.git (original)
```

### Step 1.2: Install Dependencies

```bash
# Continue uses pnpm (not npm)
cd ~/Code/continue

# Install all dependencies
pnpm install

# This will take 5-10 minutes
# Downloads ~500MB of node_modules
```

### Step 1.3: Build Extension

```bash
# Build the extension
pnpm run build

# This compiles TypeScript → JavaScript
# Output: extensions/vscode/out/
```

### Step 1.4: Test in VS Code

```bash
# Open project in VS Code
code .

# In VS Code:
# 1. Press F5 (or Run → Start Debugging)
# 2. New VS Code window opens (Extension Development Host)
# 3. Continue icon appears in sidebar
# 4. Test: Open Continue, ask a question

# If it works, you're ready to customize!
```

**Troubleshooting**:

```bash
# If build fails
pnpm run clean
pnpm install
pnpm run build

# If extension doesn't load
# Check: extensions/vscode/out/extension.js exists

# View logs
# Cmd+Shift+P → "Developer: Show Logs" → "Extension Host"
```

---

## Phase 2: Understand Codebase

Before modifying, understand the structure.

### Directory Structure

```
continue/
├── core/                    # Core logic (TypeScript)
│   ├── context/            # Context providers
│   ├── llm/               # LLM integrations
│   ├── autocomplete/      # Tab completion
│   └── indexing/          # Codebase indexing (basic)
│
├── extensions/
│   └── vscode/            # VS Code extension
│       ├── src/
│       │   ├── extension.ts    # Entry point
│       │   ├── commands/       # Command handlers
│       │   └── webviews/       # Chat UI (React)
│       └── package.json        # Extension manifest
│
├── gui/                   # Chat UI (React)
│   └── src/
│       ├── components/    # UI components
│       ├── redux/        # State management
│       └── hooks/        # React hooks
│
└── docs/                 # Documentation
```

### Key Files to Know

**Entry point**:
```typescript
// extensions/vscode/src/extension.ts
// This is where VS Code loads the extension
// Registers commands, activates features
```

**Chat interface**:
```typescript
// gui/src/components/mainInput/ContinueInputBox.tsx
// Where user types queries
// Sends to LLM, displays responses
```

**Context providers**:
```typescript
// core/context/providers/
// How Continue gathers context for queries
// You'll add your RAG provider here
```

**LLM integrations**:
```typescript
// core/llm/llms/
// Ollama, OpenAI, Anthropic implementations
// Already works, you might not need to touch
```

### How Continue Works (Flow)

```
1. User types in chat
   ↓
2. ContinueInputBox.tsx (React)
   ↓
3. Gathers context via context providers
   ↓
4. Sends to LLM (via core/llm/)
   ↓
5. Streams response back to UI
   ↓
6. Displays in chat window
```

**You'll inject your RAG system at step 3.**

---

## Phase 3: Add RAG Integration

This is the core customization: integrate your filesystem RAG.

### Step 3.1: Create RAG Context Provider

Context providers tell Continue what context to include with queries.

**Create new file**:

```typescript
// core/context/providers/RagContextProvider.ts

import { ContextItem, ContextProviderDescription, ContextProviderExtras } from "../index.js";
import { BaseContextProvider } from "./BaseContextProvider.js";
import axios from "axios";

class RagContextProvider extends BaseContextProvider {
  static description: ContextProviderDescription = {
    title: "rag",
    displayTitle: "RAG (Knowledge Base)",
    description: "Search your entire knowledge base (Obsidian, code, docs)",
    type: "query",
  };

  private ragServerUrl: string;

  constructor(options: any) {
    super(options);
    // Read RAG server URL from config
    this.ragServerUrl = options.ragServerUrl || "http://localhost:8000";
  }

  async getContextItems(
    query: string,
    extras: ContextProviderExtras
  ): Promise<ContextItem[]> {
    try {
      // Query your RAG server
      const response = await axios.post(
        `${this.ragServerUrl}/v1/chat/completions`,
        {
          model: "llama3.1:7b",
          messages: [
            {
              role: "user",
              content: query
            }
          ],
          max_tokens: 1000
        },
        { timeout: 10000 }
      );

      const ragResponse = response.data.choices[0].message.content;

      // Parse response to extract sources
      const sources = this.extractSources(ragResponse);

      // Return as context items
      return [
        {
          name: "Knowledge Base",
          description: "Context from your Obsidian vault and filesystem",
          content: ragResponse,
          // Optional: Add metadata about sources
          metadata: {
            sources: sources
          }
        }
      ];

    } catch (error) {
      console.error("RAG query failed:", error);
      
      // Return empty if RAG fails (graceful degradation)
      return [];
    }
  }

  private extractSources(text: string): string[] {
    // Extract file references from RAG response
    // Assumes format: **From filename.md**
    const regex = /\*\*From ([^\*]+)\*\*/g;
    const sources: string[] = [];
    let match;

    while ((match = regex.exec(text)) !== null) {
      sources.push(match[1]);
    }

    return sources;
  }
}

export default RagContextProvider;
```

### Step 3.2: Register Context Provider

**Edit**:
```typescript
// core/context/providers/index.ts

// Add import at top
import RagContextProvider from "./RagContextProvider.js";

// Add to providers list
export const Providers = [
  // ... existing providers
  RagContextProvider,
];
```

### Step 3.3: Configure in Settings

**Edit**:
```typescript
// extensions/vscode/config.schema.json
// (or wherever config schema is defined)

// Add RAG server configuration
{
  "ragServerUrl": {
    "type": "string",
    "default": "http://localhost:8000",
    "description": "URL of your RAG server"
  }
}
```

**User config** (~/.continue/config.json):
```json
{
  "contextProviders": [
    {
      "name": "rag",
      "params": {
        "ragServerUrl": "http://localhost:8000"
      }
    }
  ],
  "models": [
    {
      "title": "Llama with RAG",
      "provider": "ollama",
      "model": "llama3.1:7b",
      "apiBase": "http://localhost:11434"
    }
  ]
}
```

### Step 3.4: Use RAG in Chat

**Automatic inclusion**:

Modify chat logic to automatically include RAG context:

```typescript
// gui/src/redux/slices/stateSlice.ts
// (or wherever chat messages are processed)

async function submitChat(message: string) {
  // Get RAG context
  const ragProvider = getContextProvider("rag");
  const ragContext = await ragProvider.getContextItems(message);

  // Add to context
  const fullContext = [
    ...ragContext,
    ...otherContext
  ];

  // Send to LLM with context
  await sendToLLM(message, fullContext);
}
```

**Manual trigger** (via @rag):

User types: `@rag What are my notes about norns?`

```typescript
// Handle @-mentions
if (message.includes("@rag")) {
  const query = message.replace("@rag", "").trim();
  const ragResults = await ragProvider.getContextItems(query);
  // Display results
}
```

### Step 3.5: Test RAG Integration

```bash
# 1. Start your RAG server
cd ~/universal-rag
source venv/bin/activate
python server.py

# 2. Rebuild Continue
cd ~/Code/continue
pnpm run build

# 3. Test in VS Code
# Press F5 → New window
# Open Continue chat
# Type: @rag What patterns do I use for audio?
# Should return context from your vault
```

**Expected result**:
```
User: @rag What patterns do I use for audio?

Continue: [Queries RAG server]

Response: According to your notes in Signals domain:

You emphasize instruments over tracks, real-time exploration, 
and constraint-based composition. Your norns scripts typically 
use the following pattern:

[Shows code pattern from your notes]

Sources: norns-patterns.md, audio-philosophy.md
```

---

## Phase 4: Enhanced Codebase Indexing

Continue has basic codebase indexing. You can enhance it with your approach.

### Step 4.1: Add Tree-sitter Parsing

Continue uses embeddings for codebase search, but you can improve semantic chunking.

**Install tree-sitter**:

```bash
cd ~/Code/continue
pnpm add tree-sitter
pnpm add tree-sitter-python
pnpm add tree-sitter-javascript
pnpm add tree-sitter-typescript
pnpm add tree-sitter-lua
```

**Create enhanced indexer**:

```typescript
// core/indexing/EnhancedCodebaseIndexer.ts

import Parser from "tree-sitter";
import Python from "tree-sitter-python";
import JavaScript from "tree-sitter-javascript";
import TypeScript from "tree-sitter-typescript";
import Lua from "tree-sitter-lua";

export class EnhancedCodebaseIndexer {
  private parsers: Map<string, Parser>;

  constructor() {
    this.parsers = new Map();
    
    // Initialize parsers for each language
    const pythonParser = new Parser();
    pythonParser.setLanguage(Python);
    this.parsers.set("python", pythonParser);

    const jsParser = new Parser();
    jsParser.setLanguage(JavaScript);
    this.parsers.set("javascript", jsParser);

    const tsParser = new Parser();
    tsParser.setLanguage(TypeScript.typescript);
    this.parsers.set("typescript", tsParser);

    const luaParser = new Parser();
    luaParser.setLanguage(Lua);
    this.parsers.set("lua", luaParser);
  }

  parseFile(code: string, language: string): any {
    const parser = this.parsers.get(language);
    if (!parser) return null;

    return parser.parse(code);
  }

  extractFunctions(tree: any, code: string): Array<{
    name: string;
    code: string;
    startLine: number;
    endLine: number;
  }> {
    const functions: any[] = [];

    function walk(node: any) {
      // Look for function definitions
      if (
        node.type === "function_definition" ||  // Python
        node.type === "function_declaration" ||  // JS/TS
        node.type === "arrow_function" ||        // JS/TS
        node.type === "function_statement"       // Lua
      ) {
        const startLine = node.startPosition.row;
        const endLine = node.endPosition.row;
        const functionCode = code.slice(node.startIndex, node.endIndex);

        // Extract function name
        const nameNode = node.childForFieldName("name");
        const name = nameNode 
          ? code.slice(nameNode.startIndex, nameNode.endIndex)
          : "anonymous";

        functions.push({
          name,
          code: functionCode,
          startLine,
          endLine
        });
      }

      // Recurse into children
      for (let i = 0; i < node.childCount; i++) {
        walk(node.child(i));
      }
    }

    walk(tree.rootNode);
    return functions;
  }

  chunkCodeSmartly(code: string, language: string): Array<{
    content: string;
    metadata: any;
  }> {
    const tree = this.parseFile(code, language);
    if (!tree) {
      // Fallback to simple chunking
      return this.simpleChunk(code);
    }

    const functions = this.extractFunctions(tree, code);
    
    return functions.map(fn => ({
      content: fn.code,
      metadata: {
        type: "function",
        name: fn.name,
        startLine: fn.startLine,
        endLine: fn.endLine
      }
    }));
  }

  simpleChunk(code: string, chunkSize: number = 800): any[] {
    // Fallback: split by blank lines
    const chunks: any[] = [];
    const lines = code.split('\n');
    let currentChunk = '';

    for (const line of lines) {
      currentChunk += line + '\n';

      if (currentChunk.length > chunkSize && line.trim() === '') {
        chunks.push({
          content: currentChunk.trim(),
          metadata: { type: "block" }
        });
        currentChunk = '';
      }
    }

    if (currentChunk.trim()) {
      chunks.push({
        content: currentChunk.trim(),
        metadata: { type: "block" }
      });
    }

    return chunks;
  }
}
```

### Step 4.2: Integrate Enhanced Indexer

**Replace or extend Continue's indexing**:

```typescript
// core/indexing/CodebaseIndexer.ts

import { EnhancedCodebaseIndexer } from "./EnhancedCodebaseIndexer";

export class CodebaseIndexer {
  private enhancedIndexer: EnhancedCodebaseIndexer;

  constructor() {
    this.enhancedIndexer = new EnhancedCodebaseIndexer();
  }

  async indexFile(filepath: string, content: string) {
    // Detect language
    const language = this.detectLanguage(filepath);
    
    // Use enhanced chunking
    const chunks = this.enhancedIndexer.chunkCodeSmartly(content, language);
    
    // Generate embeddings (Continue's existing logic)
    for (const chunk of chunks) {
      const embedding = await this.generateEmbedding(chunk.content);
      
      // Store in vector DB
      await this.storeChunk({
        filepath,
        content: chunk.content,
        embedding,
        metadata: chunk.metadata
      });
    }
  }

  detectLanguage(filepath: string): string {
    const ext = filepath.split('.').pop()?.toLowerCase();
    const languageMap: Record<string, string> = {
      'py': 'python',
      'js': 'javascript',
      'ts': 'typescript',
      'tsx': 'typescript',
      'lua': 'lua'
    };
    return languageMap[ext || ''] || 'text';
  }

  // ... rest of Continue's existing code
}
```

---

## Phase 5: Custom UI/UX

Make the interface yours.

### Step 5.1: Custom System Prompts

**Add polymathic system prompt**:

```typescript
// gui/src/redux/slices/stateSlice.ts

const POLYMATHIC_SYSTEM_PROMPT = `You are Brett's AI coding assistant working across five domains:

**Sigils** (code/infrastructure): Docker, NAS, Python, JS, Rust, automation
**Signals** (audio programming): SuperCollider, norns, Max/MSP, MIDI, synthesis
**Scrolls** (writing/pedagogy): Documentation, essays, popular education
**Sights** (visual work): Design, UI/UX
**Glyphs** (systems thinking): Mental models, frameworks, patterns

Approach:
- Continuation over completion (infinite games)
- Instruments over tracks (generative systems)
- Constraint as meaning-creation
- Reference patterns from Brett's knowledge base

When answering:
1. Identify relevant domain(s)
2. Draw on documented patterns
3. Connect across domains when useful
4. Cite sources from knowledge base`;

// Use in chat initialization
function initializeChat() {
  return {
    systemPrompt: POLYMATHIC_SYSTEM_PROMPT,
    // ... other config
  };
}
```

### Step 5.2: Custom Slash Commands

Add `/rag` command for explicit RAG queries:

```typescript
// core/commands/slash/index.ts

export const ragCommand: SlashCommand = {
  name: "rag",
  description: "Search knowledge base",
  run: async (input: string) => {
    const ragProvider = getContextProvider("rag");
    const results = await ragProvider.getContextItems(input);
    
    return {
      content: results[0].content,
      sources: results[0].metadata?.sources || []
    };
  }
};

// Register command
SlashCommandRegistry.register(ragCommand);
```

**Usage**:
```
User: /rag norns patterns
→ Searches knowledge base
→ Returns relevant notes
```

### Step 5.3: Custom Themes

**Add dark theme optimized for your workflow**:

```css
/* gui/src/styles/polymathic-theme.css */

:root {
  /* Polymathic color scheme */
  --sigils-color: #61afef;    /* Blue - code */
  --signals-color: #c678dd;   /* Purple - audio */
  --scrolls-color: #98c379;   /* Green - writing */
  --sights-color: #e5c07b;    /* Yellow - visual */
  --glyphs-color: #e06c75;    /* Red - systems */
  
  /* UI colors */
  --background: #1e1e1e;
  --foreground: #abb2bf;
  --accent: var(--signals-color);
}

.continue-chat-panel {
  background: var(--background);
  color: var(--foreground);
}

.message.user {
  background: rgba(97, 175, 239, 0.1);
  border-left: 3px solid var(--sigils-color);
}

.message.assistant {
  background: rgba(198, 120, 221, 0.1);
  border-left: 3px solid var(--signals-color);
}

.context-item.rag {
  border-left: 3px solid var(--scrolls-color);
}
```

### Step 5.4: Keyboard Shortcuts

**Add custom keybindings**:

```json
// extensions/vscode/package.json

{
  "contributes": {
    "keybindings": [
      {
        "command": "continue.ragQuery",
        "key": "cmd+shift+r",
        "mac": "cmd+shift+r",
        "when": "editorTextFocus"
      },
      {
        "command": "continue.searchKnowledgeBase",
        "key": "cmd+k cmd+r",
        "mac": "cmd+k cmd+r"
      }
    ]
  }
}
```

---

## Phase 6: Build and Deploy

### Step 6.1: Build for Production

```bash
cd ~/Code/continue

# Clean build
pnpm run clean
pnpm install
pnpm run build

# Package extension
cd extensions/vscode
pnpm run package

# This creates: continue-X.Y.Z.vsix
```

### Step 6.2: Install Your Custom Extension

**Option A: Install locally**

```bash
# Install .vsix file
code --install-extension continue-X.Y.Z.vsix

# Verify it's installed
code --list-extensions | grep continue
```

**Option B: Development install**

```bash
# Symlink your dev version
cd ~/.vscode/extensions
ln -s ~/Code/continue/extensions/vscode polymathic-continue

# Restart VS Code
# Your development version will load
```

### Step 6.3: Configure for Use

**~/.continue/config.json**:

```json
{
  "models": [
    {
      "title": "Llama Local",
      "provider": "ollama",
      "model": "llama3.1:7b",
      "apiBase": "http://localhost:11434"
    },
    {
      "title": "Claude Sonnet",
      "provider": "anthropic",
      "model": "claude-sonnet-4-20250514",
      "apiKey": "your-key"
    }
  ],
  "contextProviders": [
    {
      "name": "rag",
      "params": {
        "ragServerUrl": "http://localhost:8000"
      }
    },
    {
      "name": "code",
      "params": {}
    },
    {
      "name": "docs",
      "params": {}
    }
  ],
  "embeddingsProvider": {
    "provider": "ollama",
    "model": "nomic-embed-text",
    "apiBase": "http://localhost:11434"
  },
  "systemMessage": "You are Brett's polymathic AI assistant...",
  "slashCommands": [
    {
      "name": "rag",
      "description": "Search knowledge base"
    }
  ]
}
```

### Step 6.4: Test Everything

**Test checklist**:

```bash
# 1. RAG queries work
# Open VS Code
# Open Continue sidebar
# Type: @rag What are my audio patterns?
# Verify: Returns content from vault

# 2. Inline editing works
# Select code
# Cmd+I
# Type: "add error handling"
# Verify: Shows diff, can accept/reject

# 3. Tab completion works
# Start typing code
# Verify: Suggestions appear

# 4. Slash commands work
# Type: /rag norns
# Verify: Searches knowledge base

# 5. Model switching works
# Switch between Ollama and Claude
# Verify: Both work

# 6. Context gathering works
# Ask: "Explain this function"
# Verify: Uses visible code as context
```

---

## Phase 7: Maintenance

### Keep Fork Updated

```bash
# Pull updates from upstream Continue
cd ~/Code/continue

# Fetch upstream changes
git fetch upstream

# Merge into your main branch
git checkout main
git merge upstream/main

# Resolve conflicts if any
# Your custom code might conflict with updates

# Rebuild
pnpm install
pnpm run build

# Test everything still works
```

**Strategy**: 
- Pull upstream monthly
- Keep custom code in separate files when possible
- Document all changes in CUSTOM_CHANGES.md

### Version Your Fork

```bash
# Tag your releases
git tag -a v1.0.0-polymathic -m "Initial custom release"
git push origin v1.0.0-polymathic

# Semantic versioning
# v1.0.0-polymathic: First stable release
# v1.1.0-polymathic: New feature (RAG integration)
# v1.1.1-polymathic: Bug fix
```

### Backup Configuration

```bash
# Backup your config
cp ~/.continue/config.json ~/Backups/continue-config.json

# Version control
cd ~/.continue
git init
git add config.json
git commit -m "Polymathic config"
git remote add origin YOUR_PRIVATE_REPO
git push -u origin main
```

---

## Advanced Features

### Feature 1: Domain-Specific Context

Automatically include domain context based on file type:

```typescript
// core/context/providers/DomainContextProvider.ts

class DomainContextProvider extends BaseContextProvider {
  async getContextItems(
    query: string,
    extras: ContextProviderExtras
  ): Promise<ContextItem[]> {
    const activeFile = extras.ide.getActiveFile();
    const domain = this.detectDomain(activeFile);
    
    // Query RAG for domain-specific context
    const domainContext = await this.queryDomainRAG(domain, query);
    
    return domainContext;
  }

  detectDomain(filepath: string): string {
    if (filepath.includes("norns") || filepath.endsWith(".lua")) {
      return "signals";
    } else if (filepath.endsWith(".md")) {
      return "scrolls";
    } else if (filepath.includes("docker") || filepath.includes("infra")) {
      return "sigils";
    }
    // ... etc
    
    return "general";
  }

  async queryDomainRAG(domain: string, query: string): Promise<ContextItem[]> {
    // Query RAG with domain filter
    const response = await axios.post(
      `${this.ragServerUrl}/v1/chat/completions`,
      {
        messages: [{ role: "user", content: query }],
        source_filter: [domain]  // Only search this domain
      }
    );
    
    return [{
      name: `${domain} context`,
      content: response.data.choices[0].message.content
    }];
  }
}
```

### Feature 2: Graph-Aware RAG

Follow [[wiki-style links]] in Obsidian notes:

```typescript
// core/context/providers/GraphRagProvider.ts

class GraphRagProvider extends BaseContextProvider {
  async getContextItems(query: string): Promise<ContextItem[]> {
    // Query initial note
    const initialResults = await this.queryRAG(query);
    
    // Extract [[links]] from results
    const links = this.extractLinks(initialResults);
    
    // Fetch linked notes
    const linkedContext = await Promise.all(
      links.map(link => this.fetchNote(link))
    );
    
    // Combine and return
    return [
      ...initialResults,
      ...linkedContext
    ];
  }

  extractLinks(text: string): string[] {
    const regex = /\[\[([^\]]+)\]\]/g;
    const links: string[] = [];
    let match;
    
    while ((match = regex.exec(text)) !== null) {
      links.push(match[1]);
    }
    
    return links;
  }

  async fetchNote(noteName: string): Promise<ContextItem> {
    // Query RAG for specific note
    const response = await axios.post(
      `${this.ragServerUrl}/v1/chat/completions`,
      {
        messages: [{
          role: "user",
          content: `Return content of note: ${noteName}`
        }]
      }
    );
    
    return {
      name: noteName,
      content: response.data.choices[0].message.content
    };
  }
}
```

### Feature 3: Conversation Memory

Remember context across sessions:

```typescript
// core/memory/ConversationMemory.ts

class ConversationMemory {
  private memoryFile = path.join(os.homedir(), ".continue", "memory.json");
  
  async remember(topic: string, insight: string) {
    const memory = await this.loadMemory();
    
    memory[topic] = {
      insight,
      timestamp: Date.now(),
      context: this.getCurrentContext()
    };
    
    await this.saveMemory(memory);
  }

  async recall(topic: string): Promise<string | null> {
    const memory = await this.loadMemory();
    return memory[topic]?.insight || null;
  }

  async loadMemory(): Promise<Record<string, any>> {
    try {
      const data = await fs.promises.readFile(this.memoryFile, 'utf-8');
      return JSON.parse(data);
    } catch {
      return {};
    }
  }

  async saveMemory(memory: Record<string, any>) {
    await fs.promises.writeFile(
      this.memoryFile,
      JSON.stringify(memory, null, 2)
    );
  }
}
```

**Usage**:
```typescript
// In chat handler
if (message.includes("/remember")) {
  const [topic, ...insight] = message.replace("/remember", "").trim().split(":");
  await conversationMemory.remember(topic.trim(), insight.join(":").trim());
}

if (message.includes("/recall")) {
  const topic = message.replace("/recall", "").trim();
  const memory = await conversationMemory.recall(topic);
  // Show memory in chat
}
```

---

## Troubleshooting

### Build Fails

```bash
# Clear everything
pnpm run clean
rm -rf node_modules
rm -rf extensions/vscode/node_modules
rm -rf gui/node_modules

# Fresh install
pnpm install

# Rebuild
pnpm run build
```

### Extension Doesn't Load

```bash
# Check logs
# Cmd+Shift+P → "Developer: Show Logs" → "Extension Host"

# Common issues:
# 1. Missing dependencies
pnpm install

# 2. TypeScript errors
pnpm run type-check

# 3. Build didn't complete
pnpm run build
ls -la extensions/vscode/out/extension.js
```

### RAG Integration Not Working

```bash
# Test RAG server directly
curl http://localhost:8000/health

# Check Continue can reach it
# In VS Code console (Cmd+Shift+P → "Developer: Toggle Developer Tools")
fetch('http://localhost:8000/health')
  .then(r => r.json())
  .then(console.log)

# Check config
cat ~/.continue/config.json | jq '.contextProviders'
```

### Merge Conflicts with Upstream

```bash
# When pulling upstream updates causes conflicts

# View conflicts
git status

# For each conflicted file:
# 1. Open in editor
# 2. Resolve conflicts (keep your custom code)
# 3. Stage resolved file
git add path/to/file

# Continue merge
git commit

# Rebuild and test
pnpm run build
```

---

## Publishing (Optional)

If you want to share your fork:

### Option 1: VS Code Marketplace

```bash
# Install vsce (VS Code packaging tool)
npm install -g vsce

# Login to marketplace
vsce login YOUR_PUBLISHER_NAME

# Package and publish
cd extensions/vscode
vsce package
vsce publish

# Your extension is now public
# Others can install: ext install YOUR_PUBLISHER.continue-polymathic
```

### Option 2: GitHub Releases

```bash
# Create release
cd ~/Code/continue
pnpm run package

# Tag release
git tag -a v1.0.0-polymathic -m "Initial release"
git push origin v1.0.0-polymathic

# Upload .vsix to GitHub release
# Others can download and install manually
```

### Option 3: Private Distribution

```bash
# Just share .vsix file
cd extensions/vscode
pnpm run package

# Send continue-X.Y.Z.vsix to colleagues
# They install: code --install-extension continue-X.Y.Z.vsix
```

---

## Cost Summary

### Initial Setup (Week 1)
- Time: 10 hours
- Cost: $0 (just your time)

### Development (Weeks 2-4)
- Time: 40-50 hours
- Cost: $0 (learning + building)

### Ongoing Maintenance
- Time: 2-3 hours/month
- Cost: $0

### Total Cost
**$0/month forever** vs Cursor's $20/month = $240/year

**Break-even**: After ~15 months of use (if valuing time at $100/hr)
**But**: You own it, control it, customize it infinitely

---

## Comparison: Your Fork vs Cursor

| Feature | Your Continue Fork | Cursor |
|---------|-------------------|--------|
| **RAG over vault** | ✅ Custom integrated | ❌ |
| **Codebase indexing** | ✅ Enhanced with tree-sitter | ✅ |
| **Inline editing** | ✅ (built-in) | ✅ |
| **Chat interface** | ✅ (built-in) | ✅ |
| **Multi-model** | ✅ Ollama + cloud | ⚠️ Cloud only |
| **Cost** | $0 forever | $20/month |
| **Customization** | ✅ Unlimited | ❌ Limited |
| **Open source** | ✅ You own it | ❌ Closed |
| **Auto-updates** | ⚠️ Manual merge | ✅ Automatic |
| **Polish** | ⚠️ DIY | ✅ Professional |

**Your fork gets you 85-90% of Cursor's features with $0 cost and full control.**

---

## Next Steps

### Week 1: Setup
- [ ] Fork Continue
- [ ] Build locally
- [ ] Test in VS Code

### Week 2: RAG Integration
- [ ] Create RAG context provider
- [ ] Test @rag queries
- [ ] Add slash commands

### Week 3: Enhancement
- [ ] Enhance codebase indexing
- [ ] Custom system prompts
- [ ] Domain-specific context

### Week 4: Polish
- [ ] Custom UI/UX
- [ ] Keyboard shortcuts
- [ ] Documentation

### Ongoing
- [ ] Pull upstream updates monthly
- [ ] Add features as needed
- [ ] Share with community

---

## Conclusion

Forking Continue gives you:

✅ **Ownership**: No subscription, no lock-in
✅ **Customization**: Exactly what you want
✅ **Integration**: Your entire knowledge base
✅ **Learning**: Deep understanding of tools
✅ **Community**: Can contribute back

**Time investment**: 40-60 hours over 4-6 weeks
**Ongoing cost**: $0/month forever
**Result**: Professional AI coding assistant, fully yours

This aligns perfectly with your values: autonomous infrastructure, slipping away from platform power, infinite games (continuation over completion).

Ready to start? Begin with Phase 1 this week.

---

## Related

- [[Self Hosted LLM]] — the infrastructure this RAG system runs on
- [[UGREEN NAS Home Server]] — hardware hosting Ollama and ChromaDB
- [[Custom LLMs]] — domain-specific model strategy
- [[Development Knowledge]] — codebase patterns for the fork

*Domain: [[00_Grids Hub]]*
