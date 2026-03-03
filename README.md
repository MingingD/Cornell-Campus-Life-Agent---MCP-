Cornell Campus AI Agent - An MCP-Powered Intelligent Assistant for Real Cornell Life
-----------------------------------------------------------------------------
🚀 Overview

The Cornell Campus AI Agent is a modular, MCP-based AI system that turns fragmented campus services into a unified, intelligent assistant.

Instead of manually checking dining menus, gym capacity, library hours, campus events, or sunrise/sunset times across multiple websites, students can simply ask:

“Is Helen Newman crowded right now?” \
“What’s open for dinner near me?” \
“When does Olin close today?” \
“I have an exam tomorrow morning. What should I eat tonight?” 

The agent handles retrieval, reasoning, and response through structured tool calls via MCP servers.

This project demonstrates how LLMs become truly useful when connected to real systems.

-----------------------------------------------------------------------------
What Problem Does This Solve?
1. Campus Information Is Fragmented

    Cornell services live in isolated systems:
    
    Dining APIs
    
    Gym occupancy dashboards
    
    Library websites
    
    Weather/sunrise data
    
    Event pages
    
    Students waste time navigating multiple interfaces.

2. LLMs Alone Aren’t Enough

    A vanilla chatbot hallucinates or gives outdated information.
    Without structured tool access, it cannot reliably answer real-time campus queries.

3. Real AI Requires Tooling

    This project bridges that gap by connecting LLM reasoning with live, structured data via MCP servers.

-----------------------------------------------------------------------------
Key Idea: LLM + MCP + Real APIs

The architecture transforms the AI from a text generator into a decision-making campus assistant.

System Flow

User Query
→ LLM interprets intent
→ Calls appropriate MCP server
→ Structured API response
→ LLM synthesizes answer
→ User receives accurate, grounded output
