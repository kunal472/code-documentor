'use client';

import React, { useCallback, useMemo } from 'react';
import ReactFlow, {
    Background,
    Controls,
    MiniMap,
    useNodesState,
    useEdgesState,
    BackgroundVariant,
    Panel
} from 'reactflow';
import 'reactflow/dist/style.css';
import CustomNode from './CustomNode';
import { useGraphStore } from '@/store/graphStore';
import { Download, ZoomIn, ZoomOut, Maximize2 } from 'lucide-react';

const nodeTypes = {
    custom: CustomNode
};

export default function GraphCanvas() {
    const { getFilteredNodes, getFilteredEdges } = useGraphStore();

    const filteredNodes = getFilteredNodes();
    const filteredEdges = getFilteredEdges();

    const [nodes, setNodes, onNodesChange] = useNodesState(filteredNodes);
    const [edges, setEdges, onEdgesChange] = useEdgesState(filteredEdges);

    // Update nodes/edges when filters change
    React.useEffect(() => {
        setNodes(filteredNodes);
        setEdges(filteredEdges);
    }, [filteredNodes, filteredEdges, setNodes, setEdges]);

    const onDownloadImage = useCallback(() => {
        // Create a download link for PNG export
        const element = document.querySelector('.react-flow') as HTMLElement;
        if (!element) return;

        // Use html2canvas or similar library for production
        alert('PNG export feature - integrate html2canvas library for production');
    }, []);

    const nodeColor = useCallback((node: any) => {
        const colors = {
            python: '#3b82f6',
            javascript: '#eab308',
            typescript: '#2563eb',
            unknown: '#6b7280'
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
                <MiniMap
                    nodeColor={nodeColor}
                    nodeStrokeWidth={3}
                    zoomable
                    pannable
                />

                <Panel position="top-right" className="bg-white rounded-lg shadow-lg p-2 space-x-2">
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