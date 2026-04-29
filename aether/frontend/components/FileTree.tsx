'use client';

import { useMemo, useState } from 'react';
import { ChevronDown, ChevronRight, File as FileIcon, Folder } from 'lucide-react';
import { useWorkspace } from '@/lib/workspace-store';

interface TreeNode {
  name: string;
  path: string;
  children: Map<string, TreeNode>;
  isFile: boolean;
}

function buildTree(paths: string[]): TreeNode {
  const root: TreeNode = { name: '', path: '', children: new Map(), isFile: false };
  for (const p of paths) {
    const parts = p.split('/');
    let node = root;
    parts.forEach((part, i) => {
      const isLast = i === parts.length - 1;
      let child = node.children.get(part);
      if (!child) {
        child = {
          name: part,
          path: parts.slice(0, i + 1).join('/'),
          children: new Map(),
          isFile: isLast,
        };
        node.children.set(part, child);
      }
      node = child;
    });
  }
  return root;
}

function NodeView({
  node,
  depth,
  expanded,
  toggle,
}: {
  node: TreeNode;
  depth: number;
  expanded: Set<string>;
  toggle: (p: string) => void;
}) {
  const activeFile = useWorkspace((s) => s.activeFile);
  const setActiveFile = useWorkspace((s) => s.setActiveFile);
  const testIdPath = node.path.replace(/\//g, '-');

  if (node.isFile) {
    const isActive = activeFile === node.path;
    return (
      <button
        data-testid={`file-tree-item-${testIdPath}`}
        onClick={() => setActiveFile(node.path)}
        className={`w-full flex items-center gap-2 py-1.5 px-3 text-left text-sm rounded-lg transition-all ${
          isActive
            ? 'bg-indigo-500/10 text-indigo-300 font-medium'
            : 'text-zinc-400 hover:text-zinc-200 hover:bg-white/[0.04]'
        }`}
        style={{
          paddingLeft: `${depth * 12 + 12}px`,
        }}
      >
        <FileIcon className={`w-4 h-4 shrink-0 ${isActive ? 'text-indigo-400' : 'text-zinc-500'}`} />
        <span className="truncate">{node.name}</span>
      </button>
    );
  }

  const isOpen = expanded.has(node.path);
  const children = Array.from(node.children.values()).sort((a, b) => {
    if (a.isFile !== b.isFile) return a.isFile ? 1 : -1;
    return a.name.localeCompare(b.name);
  });

  return (
    <>
      {node.path ? (
        <button
          data-testid={`file-tree-item-${testIdPath}`}
          onClick={() => toggle(node.path)}
          className="w-full flex items-center gap-1.5 py-1.5 px-2 text-left text-sm rounded-lg text-zinc-300 hover:text-white hover:bg-white/[0.04] transition-all"
          style={{
            paddingLeft: `${depth * 12 + 8}px`,
          }}
        >
          {isOpen ? (
            <ChevronDown className="w-4 h-4 text-zinc-500 shrink-0" />
          ) : (
            <ChevronRight className="w-4 h-4 text-zinc-500 shrink-0" />
          )}
          <Folder className="w-4 h-4 text-indigo-400 shrink-0 opacity-80" />
          <span className="truncate font-medium">{node.name}</span>
        </button>
      ) : null}
      {(isOpen || !node.path) &&
        children.map((c) => (
          <NodeView
            key={c.path}
            node={c}
            depth={node.path ? depth + 1 : 0}
            expanded={expanded}
            toggle={toggle}
          />
        ))}
    </>
  );
}

export function FileTree() {
  const files = useWorkspace((s) => s.files);
  const [expanded, setExpanded] = useState<Set<string>>(new Set());

  const root = useMemo(() => buildTree(Object.keys(files)), [files]);

  const toggle = (p: string) => {
    setExpanded((prev) => {
      const next = new Set(prev);
      if (next.has(p)) next.delete(p);
      else next.add(p);
      return next;
    });
  };

  return (
    <div
      data-testid="file-tree"
      className="h-full overflow-auto py-4 px-2 bg-transparent border-r border-white/[0.04]"
    >
      {Object.keys(files).length === 0 ? (
        <div className="h-full flex flex-col items-center justify-center space-y-3 opacity-50">
          <Folder className="w-8 h-8 text-zinc-500" />
          <p className="text-xs text-zinc-500 font-medium tracking-wide uppercase">No files generated</p>
        </div>
      ) : (
        <NodeView node={root} depth={0} expanded={expanded} toggle={toggle} />
      )}
    </div>
  );
}
