"use client";

import React, { useCallback } from "react";
import ReactFlow, {
  Background,
  Controls,
  MiniMap,
  useNodesState,
  useEdgesState,
  BackgroundVariant,
  Panel,
} from "reactflow";
import "reactflow/dist/style.css";
import CustomNode from "./CustomNode";
import { useGraphStore } from "@/store/graphStore";
import { Download } from "lucide-react";

const nodeTypes = {
  custom: CustomNode,
};

export default function GraphCanvas() {
  // 1. Get the raw filtered arrays out of the store
  const { getFilteredNodes, getFilteredEdges } = useGraphStore();
  const filteredNodes = getFilteredNodes();
  const filteredEdges = getFilteredEdges();

  // 2. Initialize your local ReactFlow wrapper states
  const [nodes, setNodes, onNodesChange] = useNodesState(filteredNodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(filteredEdges);

  // 3. Sync them only when the stringified array data structurally shifts,
  // rather than checking raw object references which fluctuate every render pass.
  const nodesSignature = JSON.stringify(filteredNodes.map((n) => n.id));
  const edgesSignature = JSON.stringify(filteredEdges.map((e) => e.id));

  React.useEffect(() => {
    setNodes(filteredNodes);
  }, [nodesSignature, setNodes]);

  React.useEffect(() => {
    setEdges(filteredEdges);
  }, [edgesSignature, setEdges]);

  const onDownloadImage = useCallback(() => {
    const element = document.querySelector(".react-flow") as HTMLElement;
    if (!element) return;
    alert("PNG export feature - integrate html2canvas library for production");
  }, []);

  const nodeColor = useCallback((node: any) => {
    const colors = {
      python: "#3b82f6",
      javascript: "#eab308",
      typescript: "#2563eb",
      unknown: "#6b7280",
    };
    return colors[node.data.language as keyof typeof colors] || colors.unknown;
  }, []);

  return (
    <div className="w-full h-full bg-gray-50 rounded-lg overflow-hidden border border-gray-200">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        nodeTypes={nodeTypes}
        fitView
        attributionPosition="bottom-left"
      >
        <Background variant={BackgroundVariant.Dots} gap={16} size={1} />
        <Controls />
        <MiniMap nodeColor={nodeColor} nodeStrokeWidth={3} zoomable pannable />

        <Panel
          position="top-right"
          className="bg-white rounded-lg shadow-lg p-2 space-x-2"
        >
          <button
            onClick={onDownloadImage}
            className="p-2 hover:bg-gray-100 rounded transition-colors"
            title="Download PNG"
          >
            <Download size={20} />
          </button>
        </Panel>
      </ReactFlow>
    </div>
  );
}
