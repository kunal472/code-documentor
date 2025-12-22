'use client';

import React, { useEffect, useRef } from 'react';
import { useGraphStore } from '@/store/graphStore';
import { apiClient } from '@/services/api';
import ReactMarkdown from 'react-markdown';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { vscDarkPlus } from 'react-syntax-highlighter/dist/cjs/styles/prism';
import { Play, Square, FileText, AlertCircle, CheckCircle } from 'lucide-react';

interface StreamPanelProps {
    repoUrl: string;
}

export default function StreamPanel({ repoUrl }: StreamPanelProps) {
    const {
        streaming,
        streamEvents,
        documentedFiles,
        streamProgress,
        startStreaming,
        stopStreaming,
        addStreamEvent,
        addDocumentedFile,
        updateStreamProgress,
        clearStreamData
    } = useGraphStore();

    const eventSourceRef = useRef<EventSource | null>(null);
    const eventsEndRef = useRef<HTMLDivElement>(null);

    const scrollToBottom = () => {
        eventsEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    };

    useEffect(() => {
        scrollToBottom();
    }, [streamEvents]);

    const handleStartStream = () => {
        if (!repoUrl) {
            alert('Please enter a repository URL first');
            return;
        }

        clearStreamData();
        startStreaming();

        const eventSource = apiClient.createDocumentationStream(repoUrl);
        eventSourceRef.current = eventSource;

        eventSource.addEventListener('log', (e) => {
            const data = JSON.parse(e.data);
            addStreamEvent({
                type: 'log',
                data,
                timestamp: Date.now()
            });
        });

        eventSource.addEventListener('parse_complete', (e) => {
            const data = JSON.parse(e.data);
            updateStreamProgress(0, data.total_files);
            addStreamEvent({
                type: 'parse_complete',
                data,
                timestamp: Date.now()
            });
        });

        eventSource.addEventListener('file_start', (e) => {
            const data = JSON.parse(e.data);
            addStreamEvent({
                type: 'file_start',
                data,
                timestamp: Date.now()
            });
        });

        eventSource.addEventListener('file_complete', (e) => {
            const data = JSON.parse(e.data);
            addDocumentedFile(data.file_path, data.documentation);
            updateStreamProgress(data.file_number, data.total_files);
            addStreamEvent({
                type: 'file_complete',
                data,
                timestamp: Date.now()
            });
        });

        eventSource.addEventListener('error', (e: any) => {
            if (e.data) {
                const data = JSON.parse(e.data);
                addStreamEvent({
                    type: 'error',
                    data,
                    timestamp: Date.now()
                });
            }
        });

        eventSource.addEventListener('complete', (e) => {
            const data = JSON.parse(e.data);
            addStreamEvent({
                type: 'complete',
                data,
                timestamp: Date.now()
            });
            stopStreaming();
            eventSource.close();
        });

        eventSource.onerror = () => {
            console.error('EventSource error');
            stopStreaming();
            eventSource.close();
        };
    };

    const handleStopStream = () => {
        if (eventSourceRef.current) {
            eventSourceRef.current.close();
            eventSourceRef.current = null;
        }
        stopStreaming();
    };

    const getEventIcon = (type: string) => {
        switch (type) {
            case 'log':
                return <FileText className="text-blue-500" size={16} />;
            case 'error':
                return <AlertCircle className="text-red-500" size={16} />;
            case 'complete':
                return <CheckCircle className="text-green-500" size={16} />;
            default:
                return <FileText className="text-gray-500" size={16} />;
        }
    };

    const getEventColor = (type: string) => {
        switch (type) {
            case 'log':
                return 'bg-blue-50 border-blue-200';
            case 'parse_complete':
                return 'bg-purple-50 border-purple-200';
            case 'file_start':
                return 'bg-yellow-50 border-yellow-200';
            case 'file_complete':
                return 'bg-green-50 border-green-200';
            case 'error':
                return 'bg-red-50 border-red-200';
            case 'complete':
                return 'bg-emerald-50 border-emerald-200';
            default:
                return 'bg-gray-50 border-gray-200';
        }
    };

    return (
        <div className="h-full flex flex-col bg-white rounded-lg shadow-lg">
            {/* Header */}
            <div className="flex items-center justify-between p-4 border-b border-gray-200">
                <div>
                    <h2 className="text-lg font-semibold text-gray-900">
                        Documentation Stream
                    </h2>
                    {streaming && (
                        <div className="mt-1">
                            <div className="flex items-center gap-2 text-sm text-gray-600">
                                <span>Progress: {streamProgress.current} / {streamProgress.total}</span>
                                <div className="w-32 bg-gray-200 rounded-full h-2">
                                    <div
                                        className="bg-primary-500 h-2 rounded-full transition-all duration-300"
                                        style={{
                                            width: `${(streamProgress.current / streamProgress.total) * 100}%`
                                        }}
                                    />
                                </div>
                            </div>
                        </div>
                    )}
                </div>

                <div className="flex gap-2">
                    {!streaming ? (
                        <button
                            onClick={handleStartStream}
                            className="flex items-center gap-2 px-4 py-2 bg-primary-500 text-white rounded-lg hover:bg-primary-600 transition-colors"
                        >
                            <Play size={16} />
                            Start Stream
                        </button>
                    ) : (
                        <button
                            onClick={handleStopStream}
                            className="flex items-center gap-2 px-4 py-2 bg-red-500 text-white rounded-lg hover:bg-red-600 transition-colors"
                        >
                            <Square size={16} />
                            Stop
                        </button>
                    )}
                </div>
            </div>

            {/* Events List */}
            <div className="flex-1 overflow-y-auto p-4 space-y-2">
                {streamEvents.length === 0 ? (
                    <div className="text-center text-gray-500 py-8">
                        Click &#34;Start Stream&#34; to begin documentation generation
                    </div>
                ) : (
                    streamEvents.map((event, index) => (
                        <div
                            key={index}
                            className={`p-3 rounded-lg border ${getEventColor(event.type)} transition-all duration-200`}
                        >
                            <div className="flex items-start gap-2">
                                {getEventIcon(event.type)}
                                <div className="flex-1 text-sm">
                                    {event.type === 'log' && (
                                        <p className="text-gray-700">{event.data.message}</p>
                                    )}

                                    {event.type === 'parse_complete' && (
                                        <div>
                                            <p className="font-semibold text-purple-900">
                                                Repository Parsed
                                            </p>
                                            <p className="text-gray-600">
                                                Found {event.data.total_files} files
                                            </p>
                                        </div>
                                    )}

                                    {event.type === 'file_start' && (
                                        <p className="text-gray-700">
                                            Processing: <span className="font-mono text-xs">{event.data.file_path}</span>
                                        </p>
                                    )}

                                    {event.type === 'file_complete' && (
                                        <div>
                                            <p className="font-semibold text-green-900 mb-2">
                                                {event.data.file_path}
                                            </p>
                                            <div className="prose prose-sm max-w-none bg-white p-2 rounded border border-gray-200">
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
                                                    {event.data.documentation.substring(0, 300) + '...'}
                                                </ReactMarkdown>
                                            </div>
                                        </div>
                                    )}

                                    {event.type === 'error' && (
                                        <p className="text-red-700">
                                            Error: {event.data.error}
                                            {event.data.file_path && ` (${event.data.file_path})`}
                                        </p>
                                    )}

                                    {event.type === 'complete' && (
                                        <div>
                                            <p className="font-semibold text-emerald-900">
                                                ✓ Documentation Complete!
                                            </p>
                                            <p className="text-gray-600">
                                                Documented {event.data.total_files_documented} files in {event.data.total_time_seconds}s
                                            </p>
                                        </div>
                                    )}
                                </div>
                            </div>
                        </div>
                    ))
                )}
                <div ref={eventsEndRef} />
            </div>
        </div>
    );
}