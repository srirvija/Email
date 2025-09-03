# Contributing to SMTP Checker

## 🤝 How to Contribute

We welcome contributions to SMTP Checker! This document provides guidelines for contributing to the project.

### 📋 Prerequisites

1. Python 3.9+
2. Node.js 16+
3. Git
4. Basic understanding of Python, Flask, and React

### 🚀 Getting Started

1. Fork the repository
2. Clone your fork
```bash
git clone https://github.com/your-username/smtp-checker.git
cd smtp-checker
```

3. Create a virtual environment
```bash
python3 -m venv venv
source venv/bin/activate
```

4. Install dependencies
```bash
# Backend
cd backend
pip install -r requirements.txt
pip install -r requirements-dev.txt

# Frontend
cd ../frontend
npm install
```

### 🌿 Branch Strategy

- `main`: Stable production code
- `develop`: Integration branch for features
- Feature branches: `feature/your-feature-name`
- Bugfix branches: `bugfix/issue-description`

### 🔧 Development Workflow

1. Create a new branch
```bash
git checkout -b feature/your-feature-name
```

2. Make your changes
   - Follow PEP 8 for Python
   - Use ESLint for JavaScript/React
   - Write tests for new functionality

3. Commit your changes
```bash
git add .
git commit -m "feat: Describe your feature/fix"
```

4. Push to your fork
```bash
git push origin feature/your-feature-name
```

5. Open a Pull Request against `develop`

### 🧪 Testing

#### Backend Tests
```bash
# Run unit tests
pytest tests/

# Run coverage
coverage run -m pytest
coverage report
```

#### Frontend Tests
```bash
npm test
```

### 🔍 Code Review Process

1. All contributions are reviewed by maintainers
2. CI checks must pass
   - Unit Tests
   - Code Coverage
   - Linting
3. At least one maintainer must approve the PR

### 🐛 Reporting Bugs

1. Check existing issues first
2. Use the bug report template
3. Provide:
   - Steps to reproduce
   - Expected vs. actual result
   - Environment details
   - Logs/screenshots if applicable

### ✨ Feature Requests

1. Check existing issues
2. Use feature request template
3. Describe:
   - Proposed functionality
   - Use cases
   - Potential implementation approach

### 🔒 Security Vulnerabilities

DO NOT open an issue for security vulnerabilities.
- Email: security@smtp-checker.com
- Encrypt communication if possible

### 📝 Code of Conduct

1. Be respectful
2. Collaborate constructively
3. No harassment or discrimination
4. Assume good intentions

### 🏷️ Commit Message Convention

- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation changes
- `style:` Formatting, missing semicolons
- `refactor:` Code restructuring
- `test:` Adding/modifying tests
- `chore:` Maintenance tasks

### 📦 Dependency Management

- Use `pip-compile` for Python dependencies
- Use `npm audit` for frontend dependencies
- Keep dependencies updated
- Avoid unnecessary dependencies

### 🌐 Internationalization

- Use `gettext` for translations
- Provide context for translators
- Maintain translation files

### 💡 Best Practices

- Write clear, concise code
- Add type hints
- Document complex logic
- Keep functions small and focused
- Handle edge cases
- Use meaningful variable names

### 🤖 Continuous Integration

- GitHub Actions runs:
  - Unit tests
  - Integration tests
  - Code coverage
  - Linting
  - Security scans

### 📄 License

By contributing, you agree to license your contributions under the project's MIT License.

### 🙏 Acknowledgements

Thank you for helping improve SMTP Checker!
