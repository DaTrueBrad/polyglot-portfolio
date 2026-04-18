# Polyglot Portfolio

A monorepo containing my professional portfolio and various independent projects. This architecture allows for a unified showcase while maintaining the independence of each project.

## 🏗️ Architecture

This repository is structured as a **Monorepo**:

- **`/host-app`**: The main portfolio website, built with Nuxt 3. It serves as the central hub and orchestrator for displaying all projects.
- **`/projects`**: A collection of standalone applications and tools.
  - **`design-system`**: A Vue 3 based design system using Custom Elements (Web Components) to be shared across projects.
  - **`ml-pipeline`**: (In Progress) A machine learning pipeline demonstration.
- **`/scripts`**: Utility scripts for automating tasks like project discovery and metadata generation.

## 🚀 Getting Started

### Prerequisites
- Node.js (Latest LTS recommended)
- npm or yarn

### Installation
Clone the repository and install dependencies for the parts you want to work on:

```bash
# For the main portfolio
cd host-app
npm install

# For the design system
cd projects/design-system
npm install
```

## 🛠️ Key Features
- **Centralized Hosting**: The host app dynamically pulls project data.
- **Web Components**: Shared UI logic via Custom Elements in the design system.
- **Independent Deploys**: Projects can be deployed to their own domains while sharing a single codebase.

## 📜 Project Management
Projects are defined by a `project.json` file within their respective directories. A global script in `/scripts` aggregates these definitions for the host application.
