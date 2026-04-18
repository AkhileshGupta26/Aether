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
        className={`w-full flex items-center gap-1.5 py-1 px-2 text-left text-xs rounded hover:bg-[color:var(--surface-2)] ${
          isActive
            ? 'bg-[color:var(--surface-2)] border-l-2 border-[color:var(--accent-2)]'
            : ''
        }`}
        style={{
          paddingLeft: `${depth * 12 + 8}px`,
          transitionProperty: 'background-color',
          transitionDuration: '150ms',
        }}
      >
        <FileIcon className="w-3.5 h-3.5 text-[color:var(--text-muted)] shrink-0" />
        <span className="text-[color:var(--text)] truncate">{node.name}</span>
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
          className="w-full flex items-center gap-1.5 py-1 px-2 text-left text-xs rounded hover:bg-[color:var(--surface-2)]"
          style={{
            paddingLeft: `${depth * 12 + 8}px`,
            transitionProperty: 'background-color',
            transitionDuration: '150ms',
          }}
        >
          {isOpen ? (
            <ChevronDown className="w-3.5 h-3.5 text-[color:var(--text-muted)] shrink-0" />
          ) : (
            <ChevronRight className="w-3.5 h-3.5 text-[color:var(--text-muted)] shrink-0" />
          )}
          <Folder className="w-3.5 h-3.5 text-[color:var(--text-muted)] shrink-0" />
          <span className="text-[color:var(--text)]">{node.name}</span>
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
      className="h-full overflow-auto py-2 bg-[color:var(--bg)] border-r border-[color:var(--border)]"
    >
      {Object.keys(files).length === 0 ? (
        <p className="px-3 py-2 text-xs text-[color:var(--text-muted)]">
          No files yet.
        </p>
      ) : (
        <NodeView node={root} depth={0} expanded={expanded} toggle={toggle} />
      )}
    </div>
  );
}
