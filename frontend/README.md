# BharatOne - React Frontend

![React](https://img.shields.io/badge/React-19-61DAFB)
![JavaScript](https://img.shields.io/badge/JavaScript-ES2022-F7DF1E)
![Vite](https://img.shields.io/badge/Vite-6-646CFF)
![Tailwind CSS](https://img.shields.io/badge/TailwindCSS-4-06B6D4)
![License](https://img.shields.io/badge/License-MIT-green)
![Status](https://img.shields.io/badge/Status-In_Development-orange)

## Project Overview

BharatOne is an open-source, AI-powered digital
super app portfolio project designed to combine
multiple digital services into a unified platform.

The frontend is developed using React, Vite,
Tailwind CSS and modern JavaScript technologies.

It is designed to communicate with a Python
Django REST Framework backend.

---

## Project Objectives

- Build a modular full-stack application.
- Develop responsive user interfaces.
- Integrate REST APIs.
- Implement JWT-based authentication.
- Manage global application state.
- Integrate artificial intelligence services.
- Follow professional development practices.
- Implement automated testing and deployment.

---

## Technology Stack

| Technology | Purpose |
|------------|---------|
| React | Frontend development |
| JavaScript | Programming language |
| Vite | Development and build tool |
| Tailwind CSS | UI styling |
| React Router | Client-side routing |
| Redux Toolkit | Global state management |
| TanStack Query | Server-state management |
| Axios | HTTP API requests |
| Lucide React | UI icons |
| React Hot Toast | Notifications |
| React Hook Form | Planned form management |
| Zod | Planned input validation |
| Recharts | Planned data visualization |
| ESLint | Code quality |
| Vitest | Automated testing |
| Prettier | Code formatting |

---

## Planned Digital Services

- Online Shopping
- Food Delivery
- Grocery Delivery
- Job Portal
- Digital Wallet Simulation
- Hotel Booking
- Healthcare Services
- AI Assistant
- User Dashboard
- Customer Support

These modules currently contain initial navigation
and placeholder pages. Business functionality
will be implemented in future development phases.

---

## Frontend Architecture

```text
React Frontend
      |
      v
React Router
      |
      v
Pages and Components
      |
      v
Redux Toolkit / TanStack Query
      |
      v
Axios API Service
      |
      v
Django REST Framework
      |
      v
PostgreSQL / Redis
```

---

## Project Structure

```text
frontend/
|
|-- package.json
|-- vite.config.js
|-- eslint.config.js
|-- index.html
|-- README.md
|
|-- src/
    |
    |-- main.jsx
    |-- App.jsx
    |-- index.css
    |
    |-- components/
    |   |-- Navbar.jsx
    |   |-- Footer.jsx
    |
    |-- pages/
    |   |-- Home.jsx
    |
    |-- services/
        |-- api.js
```

---

## Prerequisites

Before running the frontend, install:

- Node.js 22.12 or later
- npm
- Git
- Visual Studio Code (optional)

The Django backend must be configured separately
for API functionality.

---

## Installation

Clone the repository:

```bash
git clone https://github.com/JAMESAlladi/BharatOne-Python-FullStack.git
```

Navigate to the frontend directory:

```bash
cd BharatOne-Python-FullStack/frontend
```

Install dependencies:

```bash
npm install
```

Start the development server:

```bash
npm run dev
```

Open the application:

```text
http://localhost:5173
```

---

## Environment Variables

Create a local frontend environment file
if a custom API URL is required.

```text
frontend/.env.local
```

Example:

```env
VITE_API_BASE_URL=/api
```

The default Vite development proxy forwards API
requests to the Django backend.

Never store passwords, private API keys or
database credentials in VITE environment variables.

---

## Application Ports

| Service | Port |
|---------|------|
| React Development Server | 5173 |
| Django Backend | 8000 |
| PostgreSQL | 5432 |
| Redis | 6379 |
| Production Preview | 4173 |

---

## Application Routes

| Route | Description |
|-------|-------------|
| / | Homepage |
| /shopping | Online Shopping |
| /food | Food Delivery |
| /grocery | Grocery Delivery |
| /jobs | Job Portal |
| /wallet | Digital Wallet |
| /hotels | Hotel Booking |
| /healthcare | Healthcare |
| /ai-assistant | AI Assistant |
| /dashboard | Dashboard |
| /support | Customer Support |

Unknown routes display a custom 404 page.

---

## Backend API Integration

The frontend uses Axios to communicate
with the Django REST API.

### Initial API Endpoints

| Method | Endpoint |
|--------|----------|
| GET | /api/health/ |
| POST | /api/auth/token/ |
| POST | /api/auth/token/refresh/ |
| POST | /api/auth/token/verify/ |
| GET | /api/schema/ |
| GET | /api/docs/ |

### API Service Features

- Centralized Axios configuration
- JWT access token support
- Refresh token handling
- Request interceptors
- Response interceptors
- Centralized error handling
- Generic CRUD operations
- Backend health check support

---

## Authentication Architecture

```text
User Login
    |
    v
Django Authentication API
    |
    v
JWT Access and Refresh Tokens
    |
    v
Axios Request Interceptor
    |
    v
Protected Backend API
```

JWT tokens are currently stored in memory.

Persistent authentication, protected frontend
routes and server-side token revocation
will be implemented in future phases.

---

## Available Commands

### Start Development Server

```bash
npm run dev
```

### Check Code Quality

```bash
npm run lint
```

### Automatically Fix Supported Lint Issues

```bash
npm run lint -- --fix
```

### Run Automated Tests

```bash
npm run test
```

Test cases will be added in future phases.

### Create Production Build

```bash
npm run build
```

### Preview Production Build

```bash
npm run preview
```

---

## Design System

| Color | Hex Code |
|-------|----------|
| Primary | #4f46e5 |
| Secondary | #0f172a |
| Accent | #f97316 |
| Success | #16a34a |
| Warning | #f59e0b |
| Error | #dc2626 |
| Background | #f8fafc |

### UI Features

- Responsive navigation
- Mobile navigation menu
- Reusable service cards
- Global CSS variables
- Responsive layouts
- Loading animations
- Keyboard focus indicators
- Reduced-motion support
- Custom 404 page

---

## Development Guidelines

1. Write clean and readable code.
2. Use reusable React components.
3. Follow consistent naming conventions.
4. Keep API logic inside the services directory.
5. Never commit credentials or secret keys.
6. Validate user input.
7. Handle API errors appropriately.
8. Write automated tests.
9. Run lint checks before committing.
10. Document important application changes.

---

## Git Commit Conventions

```text
feat: add a new feature
fix: resolve a bug
docs: update documentation
refactor: improve existing code
test: add or update tests
style: improve code formatting
chore: update development configuration
```

---

## Development Roadmap

### Phase 1 - Frontend Foundation

- [x] Package configuration
- [x] Vite configuration
- [x] HTML entry point
- [x] React initialization
- [x] Application routing
- [x] Global CSS
- [x] Navigation component
- [x] Footer component
- [x] Homepage
- [x] Axios API service
- [x] ESLint configuration
- [x] Frontend documentation
- [ ] Dependency installation
- [ ] Lint verification
- [ ] Production build verification

### Phase 2 - Authentication

- [ ] Login page
- [ ] Registration page
- [ ] Protected routes
- [ ] User profile
- [ ] Password reset
- [ ] Authentication state management

### Phase 3 - E-commerce

- [ ] Product listing
- [ ] Product details
- [ ] Product search
- [ ] Shopping cart
- [ ] Wishlist
- [ ] Checkout
- [ ] Order history

### Phase 4 - Digital Services

- [ ] Food delivery
- [ ] Grocery delivery
- [ ] Job portal
- [ ] Hotel booking
- [ ] Healthcare services
- [ ] Digital wallet simulation

### Phase 5 - Artificial Intelligence

- [ ] AI chatbot
- [ ] Product recommendations
- [ ] Intelligent search
- [ ] AI-powered customer support

### Phase 6 - Testing and Deployment

- [ ] Unit testing
- [ ] Integration testing
- [ ] End-to-end testing
- [ ] Docker configuration
- [ ] GitHub Actions CI/CD
- [ ] Cloud deployment

---

## Developer

**James Alladi**

Python Full-Stack Development and
Artificial Intelligence Portfolio Project.

- GitHub: https://github.com/JAMESAlladi
- LinkedIn: https://www.linkedin.com/in/bhavaneshnidamanuri

---

## License

This project is intended to be distributed
under the MIT License.

Refer to the root LICENSE file for details.

---

## Project Status

Currently under active development.

BharatOne is an educational portfolio project,
not a commercial digital services provider.

---

**BharatOne - One India. One Platform.**
