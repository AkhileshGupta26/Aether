# 🌌 Aether: Production-Ready Multi-Agent AI Platform

Aether is a high-performance AI development engine that architects, synthesizes, and builds full-stack applications using a distributed multi-agent pipeline.

## 🚀 Key Features
- **Parallel Synthesis:** Distributed generation of code batches using `asyncio.gather` for 4x faster builds.
- **Multi-Agent Pipeline:** Orchestrated flow through `Architect` → `Planner` → `Developer` → `Reviewer` → `Debugger`.
- **E2B Sandbox Integration:** Secure, ephemeral cloud sandboxes for real-time build validation and previews.
- **Production Credits System:** Persistent MongoDB-backed credit management and transaction history.
- **GitHub Sync:** One-click export of generated source code to private GitHub repositories.
- **Premium UX:** High-end dashboard with real-time agent status overlays, 3D starfields, and glassmorphic design.

## 🛠️ Tech Stack
- **Frontend:** Next.js 14, Framer Motion, Three.js, Lucide, TailwindCSS.
- **Backend:** FastAPI (Python), Motor (MongoDB), Pydantic v2.
- **Database:** MongoDB (Project storage), Supabase (Auth & Identity).
- **Inference:** Groq (Llama 3.1 70B), Gemini 1.5 Flash.

## 🚦 Getting Started

### 1. Environment Configuration
Create a `.env` in the `backend/` directory:
```env
SUPABASE_URL=your_supabase_url
SUPABASE_SERVICE_ROLE_KEY=your_key
SUPABASE_JWT_SECRET=your_secret
EMERGENT_LLM_KEY=your_groq_or_gemini_key
E2B_API_KEY=your_e2b_key
MONGO_URL=mongodb://localhost:27017
DB_NAME=aether
```

### 2. Backend Setup
```bash
cd aether/backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python main.py
```

### 3. Frontend Setup
```bash
cd aether/frontend
npm install
npm run dev
```

## 📈 Deployment
- **Frontend:** Deploy to Vercel or Netlify. Set `NEXT_PUBLIC_API_URL` to your backend endpoint.
- **Backend:** Deploy to Render, Fly.io, or Railway. Ensure MongoDB is accessible.
- **Database:** Use MongoDB Atlas for a managed production cluster.

## 🛡️ Security
Aether implements standard security headers, rate limiting, and request size validation to ensure production stability. All project routes are protected via Supabase JWT verification.

---
Built with ✨ by Aether AI
