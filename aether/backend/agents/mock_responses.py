import asyncio
import json

TODO_SPEC = {
  "app_name": "MockTodo",
  "description": "A fully functional Todo list with local storage.",
  "pages": [
    {
      "name": "Home",
      "route": "/",
      "components": ["TodoApp"],
      "data_requirements": ["todos"]
    }
  ],
  "api_routes": [],
  "data_models": [
    {
      "name": "Todo",
      "fields": [
        {"name": "id", "type": "string"},
        {"name": "text", "type": "string"},
        {"name": "completed", "type": "boolean"}
      ]
    }
  ],
  "tech_decisions": ["Next.js 15", "Tailwind CSS", "LocalStorage"],
  "file_structure": ["app/page.tsx", "components/TodoApp.tsx", "package.json"]
}

TODO_CODE = """===FILE: package.json===
{
  "name": "mock-todo",
  "version": "0.1.0",
  "private": true,
  "scripts": {
    "dev": "next dev",
    "build": "next build",
    "start": "next start"
  },
  "dependencies": {
    "react": "^19.0.0",
    "react-dom": "^19.0.0",
    "next": "15.1.3",
    "lucide-react": "^0.469.0",
    "clsx": "^2.1.1",
    "tailwind-merge": "^2.5.5"
  },
  "devDependencies": {
    "typescript": "^5",
    "@types/node": "^20",
    "@types/react": "^19",
    "@types/react-dom": "^19",
    "postcss": "^8",
    "tailwindcss": "^3.4.1",
    "eslint": "^9",
    "eslint-config-next": "15.1.3"
  }
}
===END===
===FILE: app/page.tsx===
import TodoApp from '@/components/TodoApp';

export default function Home() {
  return (
    <main className="min-h-screen bg-black text-white p-8">
      <TodoApp />
    </main>
  );
}
===END===
===FILE: components/TodoApp.tsx===
'use client';
import { useState, useEffect } from 'react';
import { Plus, Trash2, CheckCircle, Circle } from 'lucide-react';

export default function TodoApp() {
  const [todos, setTodos] = useState<{id: string, text: string, completed: boolean}[]>([]);
  const [input, setInput] = useState('');

  useEffect(() => {
    const saved = localStorage.getItem('todos');
    if (saved) setTodos(JSON.parse(saved));
  }, []);

  useEffect(() => {
    localStorage.setItem('todos', JSON.stringify(todos));
  }, [todos]);

  const addTodo = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim()) return;
    setTodos([...todos, { id: Date.now().toString(), text: input, completed: false }]);
    setInput('');
  };

  const toggleTodo = (id: string) => {
    setTodos(todos.map(t => t.id === id ? { ...t, completed: !t.completed } : t));
  };

  const deleteTodo = (id: string) => {
    setTodos(todos.filter(t => t.id !== id));
  };

  return (
    <div className="max-w-md mx-auto space-y-8">
      <h1 className="text-4xl font-bold tracking-tight text-white">Tasks</h1>
      <form onSubmit={addTodo} className="flex gap-2">
        <input 
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="What needs to be done?"
          className="flex-1 bg-zinc-900 border border-zinc-800 rounded-lg px-4 h-12 outline-none focus:border-white transition-colors"
        />
        <button type="submit" className="w-12 h-12 bg-white text-black rounded-lg flex items-center justify-center hover:bg-zinc-200">
          <Plus className="w-6 h-6" />
        </button>
      </form>
      <div className="space-y-2">
        {todos.map(todo => (
          <div key={todo.id} className="flex items-center justify-between p-4 bg-zinc-900 border border-zinc-800 rounded-xl group">
            <div className="flex items-center gap-3">
              <button onClick={() => toggleTodo(todo.id)} className="text-zinc-500 hover:text-white transition-colors">
                {todo.completed ? <CheckCircle className="w-5 h-5 text-emerald-500" /> : <Circle className="w-5 h-5" />}
              </button>
              <span className={todo.completed ? 'line-through text-zinc-600' : 'text-zinc-200'}>{todo.text}</span>
            </div>
            <button onClick={() => deleteTodo(todo.id)} className="opacity-0 group-hover:opacity-100 p-2 text-zinc-600 hover:text-rose-500 transition-all">
              <Trash2 className="w-4 h-4" />
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
===END===
"""

async def get_mock_response(system: str, user: str) -> str:
    # Simulate thinking delay
    await asyncio.sleep(2)
    
    if "Lead Architect" in system:
        return json.dumps(TODO_SPEC)
    
    if "Developer agent" in system:
        return TODO_CODE
    
    return "Mock response for Aether."
