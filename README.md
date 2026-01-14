# Velox-AI 🚀

[![PyPI version](https://badge.fury.io/py/velox-ai.svg)](https://badge.fury.io/py/velox-ai)
[![Python Version](https://img.shields.io/pypi/pyversions/velox-ai.svg)](https://pypi.org/project/velox-ai/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**Accelerating AI-Native Development.**

Velox-AI helps Senior Engineers create AI-optimized project scaffolds in seconds. Unlike standard cookie-cutters, it enforces **enterprise-grade governance** by auto-injecting a comprehensive `.cursorrules` file into every new project.

## 🌟 Why Velox?

- **Instant Scaffolding**: Create production-ready architectures (Clean Architecture, Domain-Driven) with `velox-ai create`.
- **AI Governance Protocol**: Every project comes with a pre-configured "Constitution" for AI coding agents.
- **Enterprise Standards**: Includes generic templates for APIs, CLIs, and Microservices.

## 📦 Installation

### From Source

```bash
git clone https://github.com/Fatma-Nur-Azman/Velox-AI.git
cd Velox-AI
pip install -e ".[dev]"
```

## ⚡ Quick Start

### Initialize a Logic Layer
```bash
# Create a new AI-native Python CLI tool
velox-ai --type cli my-intelligence-engine
```

### Initialize a Service Layer
```bash
# Create a scalable API service
velox-ai --type api user-behavior-analyser
```

## 🏗️ Architecture

Velox works on a **"Governance-First"** principle. It doesn't just create files; it creates a *working environment* where human and AI developers can collaborate without friction.

```
my-new-project/
├── .cursorrules           <-- The "Brain" (AI Instructions)
├── src/                   <-- The "Body" (Clean Code)
├── tests/                 <-- The "Conscience" (Pytest)
└── Dockerfile             <-- The "Container" (Deployment)
```

## 📜 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
