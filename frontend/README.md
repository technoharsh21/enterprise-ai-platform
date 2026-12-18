# Northstar — Enterprise AI Knowledge Platform Frontend

A React + TypeScript frontend for the FastAPI backend described by the supplied OpenAPI specification.

## Requirements

- Node.js 20 or newer (Node 22 LTS recommended)
- npm
- Running FastAPI backend

## Setup

```bash
cp .env.example .env
```

Set `VITE_API_BASE_URL` in `.env` to your backend URL. For local development:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Install and start:

```bash
npm install
npm run dev
```

Open http://localhost:5173

Production build:

```bash
npm run build
npm run preview
```

## Included screens

- Login and registration
- Dashboard
- AI knowledge assistant (RAG)
- Document upload, extraction, chunking, embedding, content inspection and deletion
- Semantic and hybrid document search
- Knowledge item CRUD
- Tenant / organization management
- Team membership and role management
- Invoice management
- Payment request, approve, reject and simulated execution

## API integration

The frontend uses the endpoints in the supplied OpenAPI document. Authentication uses bearer access tokens and the refresh endpoint. Access tokens are renewed after a 401 response; refresh token rotation is handled by the API.

## Important backend configuration

1. Configure FastAPI CORS to allow the frontend origin, e.g. `http://localhost:5173`.
2. Set `VITE_API_BASE_URL` to the reachable backend address.
3. Keep the backend running while using the frontend.
4. The frontend's payment execution screen calls the simulated execution endpoint. It does not transfer real money.

## API coverage notes

The supplied OpenAPI specification does not expose an API to list user details for payment request IDs, so payment rows display user IDs. It also does not expose an endpoint to list individual document chunks from the UI; the available document processing endpoints are wired.
The API spec includes `/api/auth/me` but its response schema is unspecified. The frontend expects `{ id, email, is_active }`, matching the `UserResponse` schema in the same specification.
The supplied API spec does not declare tenant selection in request headers: tenant-scoped operations use `tenant_id` in the URL path, matching the API routes.

## Security note

For this development implementation, access and refresh tokens are stored in `sessionStorage`. This is convenient for a browser-based learning project, but before production deployment consider moving refresh-token handling to secure, HttpOnly, SameSite cookies and applying a full browser security review.
