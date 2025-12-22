import { create } from 'zustand';
import dagre from 'dagre';

// Types
export interface GraphNode {
    id: string;
    type: string;
    data: {
        label: string;
        language: string;
        path: string;
        imports: string[];
        elements_count: number;
    };
    position: { x: number; y: number };
}

export interface GraphEdge {
    id: string;
    source: string;
    target: string;
    animated: boolean;
}

export interface AnalysisMetadata {
    repository_url: string;
    total_files: number;
    languages: Record<string, number>;
    analysis_time_seconds: number;
}

export interface FileStatistic {
    path: string;
    count: number;
}

export interface DependencyAnalysis {
    most_imported: FileStatistic[];
    most_importing: FileStatistic[];
    isolated_files: string[];
    circular_dependencies: string[][];
}

export interface GraphData {
    nodes: GraphNode[];
    edges: GraphEdge[];
    metadata: AnalysisMetadata;
    statistics: DependencyAnalysis;
}

export interface StreamEvent {
    type: 'log' | 'parse_complete' | 'file_start' | 'file_complete' | 'error' | 'complete';
    data: any;
    timestamp: number;
}

interface GraphStore {
    // Graph state
    graphData: GraphData | null;
    loading: boolean;
    error: string | null;

    // Stream state
    streaming: boolean;
    streamEvents: StreamEvent[];
    documentedFiles: Map<string, string>;
    streamProgress: {
        current: number;
        total: number;
    };

    // Filter state
    searchQuery: string;
    languageFilter: string | null;

    // Actions
    setGraphData: (data: GraphData) => void;
    setLoading: (loading: boolean) => void;
    setError: (error: string | null) => void;

    // Stream actions
    startStreaming: () => void;
    stopStreaming: () => void;
    addStreamEvent: (event: StreamEvent) => void;
    addDocumentedFile: (path: string, documentation: string) => void;
    updateStreamProgress: (current: number, total: number) => void;
    clearStreamData: () => void;

    // Filter actions
    setSearchQuery: (query: string) => void;
    setLanguageFilter: (language: string | null) => void;

    // Computed
    getFilteredNodes: () => GraphNode[];
    getFilteredEdges: () => GraphEdge[];

    // Layout
    calculateLayout: (nodes: GraphNode[], edges: GraphEdge[]) => GraphNode[];
}

export const useGraphStore = create<GraphStore>((set, get) => ({
    // Initial state
    graphData: null,
    loading: false,
    error: null,

    streaming: false,
    streamEvents: [],
    documentedFiles: new Map(),
    streamProgress: { current: 0, total: 0 },

    searchQuery: '',
    languageFilter: null,

    // Actions
    setGraphData: (data) => {
        const layoutedNodes = get().calculateLayout(data.nodes, data.edges);
        set({
            graphData: { ...data, nodes: layoutedNodes },
            loading: false,
            error: null
        });
    },

    setLoading: (loading) => set({ loading }),
    setError: (error) => set({ error, loading: false }),

    // Stream actions
    startStreaming: () => set({
        streaming: true,
        streamEvents: [],
        documentedFiles: new Map(),
        streamProgress: { current: 0, total: 0 }
    }),

    stopStreaming: () => set({ streaming: false }),

    addStreamEvent: (event) => set((state) => ({
        streamEvents: [...state.streamEvents, event]
    })),

    addDocumentedFile: (path, documentation) => set((state) => {
        const newMap = new Map(state.documentedFiles);
        newMap.set(path, documentation);
        return { documentedFiles: newMap };
    }),

    updateStreamProgress: (current, total) => set({
        streamProgress: { current, total }
    }),

    clearStreamData: () => set({
        streamEvents: [],
        documentedFiles: new Map(),
        streamProgress: { current: 0, total: 0 }
    }),

    // Filter actions
    setSearchQuery: (query) => set({ searchQuery: query }),
    setLanguageFilter: (language) => set({ languageFilter: language }),

    // Computed
    getFilteredNodes: () => {
        const { graphData, searchQuery, languageFilter } = get();
        if (!graphData) return [];

        return graphData.nodes.filter(node => {
            const matchesSearch = !searchQuery ||
                node.data.label.toLowerCase().includes(searchQuery.toLowerCase()) ||
                node.data.path.toLowerCase().includes(searchQuery.toLowerCase());

            const matchesLanguage = !languageFilter ||
                node.data.language === languageFilter;

            return matchesSearch && matchesLanguage;
        });
    },

    getFilteredEdges: () => {
        const { graphData, getFilteredNodes } = get();
        if (!graphData) return [];

        const filteredNodeIds = new Set(getFilteredNodes().map(n => n.id));

        return graphData.edges.filter(edge =>
            filteredNodeIds.has(edge.source) && filteredNodeIds.has(edge.target)
        );
    },

    // Layout calculation using Dagre
    calculateLayout: (nodes, edges) => {
        const dagreGraph = new dagre.graphlib.Graph();
        dagreGraph.setDefaultEdgeLabel(() => ({}));

        const nodeWidth = 200;
        const nodeHeight = 80;

        dagreGraph.setGraph({
            rankdir: 'TB',
            nodesep: 100,
            ranksep: 150,
            marginx: 50,
            marginy: 50
        });

        // Add nodes
        nodes.forEach(node => {
            dagreGraph.setNode(node.id, { width: nodeWidth, height: nodeHeight });
        });

        // Add edges
        edges.forEach(edge => {
            dagreGraph.setEdge(edge.source, edge.target);
        });

        // Calculate layout
        dagre.layout(dagreGraph);

        // Update node positions
        return nodes.map(node => {
            const nodeWithPosition = dagreGraph.node(node.id);
            return {
                ...node,
                position: {
                    x: nodeWithPosition.x - nodeWidth / 2,
                    y: nodeWithPosition.y - nodeHeight / 2
                }
            };
        });
    }
}));