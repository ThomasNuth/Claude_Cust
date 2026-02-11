# CLAUDE.md - AI Assistant Guide for Claude_Cust

## Repository Overview

**Repository**: `ThomasNuth/Claude_Cust`
**Status**: New project - initial setup phase

This repository is in its early stages. This file serves as the canonical reference for AI assistants working in this codebase.

## Project Structure

```
Claude_Cust/
├── CLAUDE.md          # This file - AI assistant guidelines
└── (project files to be added)
```

> **Note**: As the project grows, update this section to reflect the actual directory layout, source modules, and key files.

## Development Workflow

### Git Workflow

- **Default branch**: `main` (to be established)
- **Feature branches**: Use `claude/<description>` prefix for AI-assisted branches
- **Commits**: Write clear, descriptive commit messages summarizing *why* a change was made
- **Push**: Always use `git push -u origin <branch-name>`

### Getting Started

```bash
# Clone the repository
git clone <repo-url>
cd Claude_Cust

# (Add setup commands as the project evolves, e.g.:)
# npm install / pip install -r requirements.txt / etc.
```

## Conventions

### Code Style

- Follow consistent naming conventions established by the project's language/framework
- Keep functions small and focused
- Prefer clarity over cleverness

### File Organization

- Group related files by feature or module
- Keep configuration files at the project root
- Place tests adjacent to or mirroring the source structure

### Documentation

- Update this CLAUDE.md when adding significant new components, tools, or workflows
- Document public APIs and non-obvious logic inline
- Keep README.md as the user-facing project overview

## AI Assistant Guidelines

When working in this repository:

1. **Read before modifying** - Always read existing files before making changes
2. **Minimal changes** - Only change what is necessary to fulfill the request
3. **No over-engineering** - Avoid adding abstractions, utilities, or patterns beyond what is needed
4. **Security first** - Never introduce command injection, XSS, SQL injection, or other vulnerabilities
5. **Test changes** - Run existing tests after modifications; add tests for new functionality
6. **Update CLAUDE.md** - When adding new tooling, frameworks, or significant architectural components, update this file

## Build & Test

> **Placeholder** - Update this section when build tooling and test frameworks are configured.

```bash
# Build
# <build command>

# Test
# <test command>

# Lint
# <lint command>
```

## Dependencies

> **Placeholder** - Document key dependencies and their purposes as they are added.

## Environment & Configuration

> **Placeholder** - Document environment variables, config files, and secrets management as they are established.

## Deployment

> **Placeholder** - Document deployment targets, CI/CD pipelines, and release processes as they are configured.
