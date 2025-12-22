"""
Dependency Graph Service
Constructs dependency graphs and detects circular dependencies.
"""
from typing import List, Dict, Set, Tuple
from collections import defaultdict, Counter
import logging

from app.models.schemas import (
    FileNode, GraphNode, GraphEdge, NodeData, NodePosition,
    DependencyAnalysis, FileStatistic
)

logger = logging.getLogger(__name__)


class GraphService:
    """Service for building and analyzing dependency graphs."""

    def build_graph(self, files: List[FileNode]) -> Tuple[List[GraphNode], List[GraphEdge]]:
        """
        Build React Flow compatible graph from file nodes.

        Args:
            files: List of parsed file nodes

        Returns:
            Tuple of (nodes, edges)
        """
        nodes = []
        edges = []
        edge_id_counter = 0

        # Create path to node mapping
        path_to_node = {file.path: file for file in files}

        # Build nodes
        for file in files:
            node = GraphNode(
                id=file.path,
                type="custom",
                data=NodeData(
                    label=self._get_file_label(file.path),
                    language=file.language,
                    path=file.path,
                    imports=file.imports,
                    elements_count=len(file.elements)
                ),
                position=NodePosition(x=0, y=0)  # Calculated client-side
            )
            nodes.append(node)

        # Build edges based on imports
        for file in files:
            source_path = file.path

            for imported in file.imports:
                # Try to match import to actual file
                target_path = self._resolve_import(imported, file.path, path_to_node)

                if target_path and target_path in path_to_node:
                    edge = GraphEdge(
                        id=f"e{edge_id_counter}",
                        source=source_path,
                        target=target_path,
                        animated=False
                    )
                    edges.append(edge)
                    edge_id_counter += 1

        logger.info(f"Built graph: {len(nodes)} nodes, {len(edges)} edges")
        return nodes, edges

    def _get_file_label(self, path: str) -> str:
        """Extract filename for display label."""
        return path.split('/')[-1]

    def _resolve_import(self, import_name: str, source_path: str, path_map: Dict[str, FileNode]) -> str:
        """
        Resolve import statement to actual file path.

        Args:
            import_name: Import string (e.g., 'utils', './helper')
            source_path: Path of importing file
            path_map: Mapping of paths to file nodes

        Returns:
            Resolved file path or empty string
        """
        # Handle relative imports
        if import_name.startswith('.'):
            source_dir = '/'.join(source_path.split('/')[:-1])
            # Simple resolution - in production, use proper path resolution
            potential_paths = [
                f"{source_dir}/{import_name.lstrip('./')}.py",
                f"{source_dir}/{import_name.lstrip('./')}.js",
                f"{source_dir}/{import_name.lstrip('./')}.ts",
            ]
            for path in potential_paths:
                if path in path_map:
                    return path

        # Handle absolute imports - match by module name
        else:
            for path in path_map:
                if import_name in path or path.endswith(f"/{import_name}.py"):
                    return path

        return ""

    def analyze_dependencies(self, files: List[FileNode]) -> DependencyAnalysis:
        """
        Analyze dependency statistics.

        Args:
            files: List of parsed file nodes

        Returns:
            DependencyAnalysis with statistics
        """
        # Build adjacency lists
        imports_count = Counter()  # How many times each file is imported
        importing_count = Counter()  # How many imports each file has
        graph = defaultdict(set)  # Adjacency list for circular detection

        path_to_node = {file.path: file for file in files}

        for file in files:
            importing_count[file.path] = len(file.imports)

            for imported in file.imports:
                target = self._resolve_import(imported, file.path, path_to_node)
                if target:
                    imports_count[target] += 1
                    graph[file.path].add(target)

        # Find isolated files
        isolated = [
            file.path for file in files
            if importing_count[file.path] == 0 and imports_count[file.path] == 0
        ]

        # Detect circular dependencies
        circular = self._detect_cycles(graph)

        return DependencyAnalysis(
            most_imported=[
                FileStatistic(path=path, count=count)
                for path, count in imports_count.most_common(10)
            ],
            most_importing=[
                FileStatistic(path=path, count=count)
                for path, count in importing_count.most_common(10)
            ],
            isolated_files=isolated,
            circular_dependencies=circular
        )

    def _detect_cycles(self, graph: Dict[str, Set[str]]) -> List[List[str]]:
        """
        Detect circular dependencies using DFS.

        Args:
            graph: Adjacency list representation

        Returns:
            List of circular dependency chains
        """
        cycles = []
        visited = set()
        rec_stack = set()
        path = []

        def dfs(node: str) -> bool:
            """DFS helper to detect cycles."""
            visited.add(node)
            rec_stack.add(node)
            path.append(node)

            for neighbor in graph.get(node, set()):
                if neighbor not in visited:
                    if dfs(neighbor):
                        return True
                elif neighbor in rec_stack:
                    # Found cycle - extract cycle path
                    cycle_start = path.index(neighbor)
                    cycle = path[cycle_start:] + [neighbor]
                    cycles.append(cycle)
                    return True

            path.pop()
            rec_stack.remove(node)
            return False

        # Check all nodes
        for node in graph:
            if node not in visited:
                dfs(node)

        logger.info(f"Detected {len(cycles)} circular dependencies")
        return cycles[:10]  # Return max 10 cycles


# Singleton instance
_graph_service: GraphService = None


def get_graph_service() -> GraphService:
    """Get or create graph service singleton."""
    global _graph_service
    if _graph_service is None:
        _graph_service = GraphService()
    return _graph_service