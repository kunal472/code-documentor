'use client';

import React, { useState } from 'react';
import { apiClient } from '@/services/api';
import ReactMarkdown from 'react-markdown';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { vscDarkPlus } from 'react-syntax-highlighter/dist/cjs/styles/prism';
import { FileText, Loader2, Copy, Check, Download, AlertCircle } from 'lucide-react';

interface ReadmePanelProps {
    repoUrl: string;
}

export default function ReadmePanel({ repoUrl }: ReadmePanelProps) {
    const [summary, setSummary] = useState('');
    const [generating, setGenerating] = useState(false);
    const [readmeContent, setReadmeContent] = useState('');
    const [error, setError] = useState<string | null>(null);
    const [copied, setCopied] = useState(false);

    const handleGenerate = async () => {
        if (!repoUrl) {
            alert('Please enter a repository URL first');
            return;
        }

        setGenerating(true);
        setError(null);
        setCopied(false);

        try {
            const response = await apiClient.generateReadme(repoUrl, summary || undefined);
            setReadmeContent(response.content);
        } catch (err: any) {
            setError(err.message || 'Failed to generate README');
        } finally {
            setGenerating(false);
        }
    };

    const handleCopy = async () => {
        if (!readmeContent) return;
        try {
            await navigator.clipboard.writeText(readmeContent);
            setCopied(true);
            setTimeout(() => setCopied(false), 2000);
        } catch (err) {
            console.error('Failed to copy text: ', err);
        }
    };

    const handleDownload = () => {
        if (!readmeContent) return;
        const element = document.createElement('a');
        const file = new Blob([readmeContent], { type: 'text/plain' });
        element.href = URL.createObjectURL(file);
        element.download = 'README.md';
        document.body.appendChild(element);
        element.click();
        document.body.removeChild(element);
    };

    return (
        <div className="h-full flex flex-col bg-white rounded-lg shadow-lg">
            {/* Header */}
            <div className="p-4 border-b border-gray-200">
                <h2 className="text-lg font-semibold text-gray-900">
                    Generate README.md
                </h2>
                <p className="text-sm text-gray-600">
                    Generate a professional, structured README.md using AI analysis of your repository.
                </p>
            </div>

            {/* Content area split: controls on left or top, preview on right or bottom */}
            <div className="flex-1 flex flex-col lg:flex-row min-h-0 overflow-hidden">
                {/* Inputs and Controls */}
                <div className="w-full lg:w-80 p-4 border-b lg:border-b-0 lg:border-r border-gray-200 flex flex-col gap-4 bg-gray-50 overflow-y-auto">
                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-2">
                            Optional Summary & Guidelines
                        </label>
                        <textarea
                            value={summary}
                            onChange={(e) => setSummary(e.target.value)}
                            placeholder="Add project background, specific setup instructions, or details you want to emphasize in the README..."
                            className="w-full h-32 px-3 py-2 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent bg-white"
                        />
                    </div>

                    <button
                        onClick={handleGenerate}
                        disabled={generating || !repoUrl}
                        className="w-full py-2 bg-primary-500 text-white rounded-lg hover:bg-primary-600 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors flex items-center justify-center gap-2 font-medium"
                    >
                        {generating ? (
                            <>
                                <Loader2 className="animate-spin" size={18} />
                                Generating...
                            </>
                        ) : (
                            <>
                                <FileText size={18} />
                                Generate README
                            </>
                        )}
                    </button>

                    {error && (
                        <div className="p-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm flex items-start gap-2">
                            <AlertCircle className="shrink-0 mt-0.5" size={16} />
                            <span>{error}</span>
                        </div>
                    )}
                </div>

                {/* Markdown Preview Area */}
                <div className="flex-1 flex flex-col min-h-0 bg-white">
                    {readmeContent ? (
                        <>
                            {/* Toolbar */}
                            <div className="flex items-center justify-between px-4 py-2 border-b border-gray-200 bg-gray-50">
                                <span className="text-sm font-medium text-gray-700">README.md Preview</span>
                                <div className="flex gap-2">
                                    <button
                                        onClick={handleCopy}
                                        className="p-1.5 text-gray-600 hover:text-primary-600 hover:bg-gray-100 rounded transition-colors flex items-center gap-1.5 text-xs font-medium"
                                        title="Copy to Clipboard"
                                    >
                                        {copied ? (
                                            <>
                                                <Check className="text-green-600" size={14} />
                                                Copied
                                            </>
                                        ) : (
                                            <>
                                                <Copy size={14} />
                                                Copy
                                            </>
                                        )}
                                    </button>
                                    <button
                                        onClick={handleDownload}
                                        className="p-1.5 text-gray-600 hover:text-primary-600 hover:bg-gray-100 rounded transition-colors flex items-center gap-1.5 text-xs font-medium"
                                        title="Download README.md"
                                    >
                                        <Download size={14} />
                                        Download
                                    </button>
                                </div>
                            </div>
                            {/* Document Render */}
                            <div className="flex-1 overflow-y-auto p-6 prose max-w-none">
                                <ReactMarkdown
                                    components={{
                                        code({ node, inline, className, children, ...props }) {
                                            const match = /language-(\w+)/.exec(className || '');
                                            return !inline && match ? (
                                                <SyntaxHighlighter
                                                    style={vscDarkPlus}
                                                    language={match[1]}
                                                    PreTag="div"
                                                    {...props}
                                                >
                                                    {String(children).replace(/\n$/, '')}
                                                </SyntaxHighlighter>
                                            ) : (
                                                <code className={className} {...props}>
                                                    {children}
                                                </code>
                                            );
                                        }
                                    }}
                                >
                                    {readmeContent}
                                </ReactMarkdown>
                            </div>
                        </>
                    ) : (
                        <div className="flex-1 flex flex-col items-center justify-center text-gray-500 p-8">
                            <FileText size={48} className="text-gray-300 mb-2" />
                            <p className="text-center">
                                Click &#34;Generate README&#34; on the left to start compiling your documentation.
                            </p>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}
