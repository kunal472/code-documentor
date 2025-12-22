import React from 'react';
import { Handle, Position } from 'reactflow';
import { FileCode, FileJson, FileType } from 'lucide-react';

const languageColors = {
    python: 'bg-blue-500',
    javascript: 'bg-yellow-500',
    typescript: 'bg-blue-600',
    unknown: 'bg-gray-500'
};

const languageIcons = {
    python: FileCode,
    javascript: FileJson,
    typescript: FileType,
    unknown: FileCode
};

interface CustomNodeProps {
    data: {
        label: string;
        language: string;
        path: string;
        imports: string[];
        elements_count: number;
    };
}

export default function CustomNode({ data }: CustomNodeProps) {
    const color = languageColors[data.language as keyof typeof languageColors] || languageColors.unknown;
    const Icon = languageIcons[data.language as keyof typeof languageIcons] || languageIcons.unknown;

    return (
        <div className="relative bg-white rounded-lg shadow-lg border-2 border-gray-200 hover:border-primary-500 transition-all duration-200 min-w-[200px]">
            <Handle type="target" position={Position.Top} className="w-3 h-3" />

            <div className={`${color} text-white px-3 py-2 rounded-t-md flex items-center gap-2`}>
                <Icon size={16} />
                <span className="font-semibold text-sm truncate">{data.label}</span>
            </div>

            <div className="px-3 py-2 space-y-1">
                <div className="flex items-center justify-between text-xs text-gray-600">
                    <span className="font-medium">{data.language}</span>
                    <span className="bg-gray-100 px-2 py-0.5 rounded">
            {data.elements_count} items
          </span>
                </div>

                {data.imports.length > 0 && (
                    <div className="text-xs text-gray-500">
                        Imports: {data.imports.slice(0, 2).join(', ')}
                        {data.imports.length > 2 && ` +${data.imports.length - 2}`}
                    </div>
                )}
            </div>

            <Handle type="source" position={Position.Bottom} className="w-3 h-3" />
        </div>
    );
}