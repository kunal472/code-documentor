"use client";

import React, { useState } from "react";
import { useGraphStore } from "@/store/graphStore";
import { apiClient } from "@/services/api";
import GraphCanvas from "../components/GraphCanvas";
import StreamPanel from "../components/StreamPanel";
import ReadmePanel from "../components/ReadmePanel";
import {
  Search,
  Filter,
  BarChart3,
  GitBranch,
  FileCode,
  Loader2,
  FileText,
} from "lucide-react";


export default function Home() {
  const [repoUrl, setRepoUrl] = useState("https://github.com/psf/requests");
  const [activeTab, setActiveTab] = useState<"graph" | "stream" | "stats" | "readme">(
    "graph",
  );

  const {
    graphData,
    loading,
    error,
    setGraphData,
    setLoading,
    setError,
    searchQuery,
    setSearchQuery,
    languageFilter,
    setLanguageFilter,
    getFilteredNodes,
  } = useGraphStore();

  const handleAnalyze = async () => {
    if (!repoUrl) {
      alert("Please enter a repository URL");
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const data = await apiClient.analyzeGraph(repoUrl);
      setGraphData(data);
      setActiveTab("graph");
    } catch (err: any) {
      setError(err.message || "Failed to analyze repository");
    }
  };

  const languages = graphData ? Object.keys(graphData.metadata.languages) : [];

  const filteredNodeCount = getFilteredNodes().length;
  const totalNodeCount = graphData?.nodes.length || 0;

  return (
    <div className="min-h-screen bg-gradient-to-br from-primary-50 via-white to-secondary-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-primary-500 rounded-lg">
                <FileCode className="text-white" size={24} />
              </div>
              <div>
                <h1 className="text-2xl font-bold text-gray-900">
                  AI Code Documentation Generator
                </h1>
                <p className="text-sm text-gray-600">
                  Analyze repositories and generate documentation with AI
                </p>
              </div>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-6 py-6">
        {/* Input Section */}
        <div className="bg-white rounded-lg shadow-lg p-6 mb-6">
          <div className="flex gap-4">
            <div className="flex-1">
              <label className="block text-sm font-medium text-gray-700 mb-2">
                GitHub Repository URL
              </label>
              <input
                type="text"
                value={repoUrl}
                onChange={(e) => setRepoUrl(e.target.value)}
                placeholder="https://github.com/username/repository"
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                onKeyPress={(e) => e.key === "Enter" && handleAnalyze()}
              />
            </div>
            <div className="flex items-end">
              <button
                onClick={handleAnalyze}
                disabled={loading}
                className="px-6 py-2 bg-primary-500 text-white rounded-lg hover:bg-primary-600 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors flex items-center gap-2"
              >
                {loading ? (
                  <>
                    <Loader2 className="animate-spin" size={20} />
                    Analyzing...
                  </>
                ) : (
                  <>
                    <GitBranch size={20} />
                    Analyze
                  </>
                )}
              </button>
            </div>
          </div>

          {error && (
            <div className="mt-4 p-4 bg-red-50 border border-red-200 rounded-lg text-red-700">
              {error}
            </div>
          )}
        </div>

        {/* Tabs */}
        <div className="bg-white rounded-lg shadow-lg mb-6">
          <div className="border-b border-gray-200">
            <nav className="flex gap-2 px-6">
              <button
                onClick={() => setActiveTab("graph")}
                className={`px-4 py-3 font-medium transition-colors flex items-center gap-2 ${
                  activeTab === "graph"
                    ? "text-primary-600 border-b-2 border-primary-600"
                    : "text-gray-600 hover:text-gray-900"
                }`}
              >
                <GitBranch size={18} />
                Dependency Graph
              </button>
              <button
                onClick={() => setActiveTab("stream")}
                className={`px-4 py-3 font-medium transition-colors flex items-center gap-2 ${
                  activeTab === "stream"
                    ? "text-primary-600 border-b-2 border-primary-600"
                    : "text-gray-600 hover:text-gray-900"
                }`}
              >
                <FileCode size={18} />
                Generate Docs
              </button>
              <button
                onClick={() => setActiveTab("stats")}
                className={`px-4 py-3 font-medium transition-colors flex items-center gap-2 ${
                  activeTab === "stats"
                    ? "text-primary-600 border-b-2 border-primary-600"
                    : "text-gray-600 hover:text-gray-900"
                }`}
              >
                <BarChart3 size={18} />
                Statistics
              </button>
              <button
                onClick={() => setActiveTab("readme")}
                className={`px-4 py-3 font-medium transition-colors flex items-center gap-2 ${
                  activeTab === "readme"
                    ? "text-primary-600 border-b-2 border-primary-600"
                    : "text-gray-600 hover:text-gray-900"
                }`}
              >
                <FileText size={18} />
                Generate README
              </button>
            </nav>
          </div>

          {/* Tab Content */}
          <div className="p-6">
            {activeTab === "graph" && (
              <div>
                {graphData ? (
                  <>
                    {/* Filters */}
                    <div className="mb-4 flex gap-4">
                      <div className="flex-1">
                        <div className="relative">
                          <Search
                            className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400"
                            size={20}
                          />
                          <input
                            type="text"
                            value={searchQuery}
                            onChange={(e) => setSearchQuery(e.target.value)}
                            placeholder="Search files..."
                            className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                          />
                        </div>
                      </div>
                      <div className="w-48">
                        <select
                          value={languageFilter || ""}
                          onChange={(e) =>
                            setLanguageFilter(e.target.value || null)
                          }
                          className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                        >
                          <option value="">All Languages</option>
                          {languages.map((lang) => (
                            <option key={lang} value={lang}>
                              {lang}
                            </option>
                          ))}
                        </select>
                      </div>
                      <div className="flex items-center gap-2 px-4 py-2 bg-gray-100 rounded-lg">
                        <Filter size={18} className="text-gray-600" />
                        <span className="text-sm font-medium text-gray-700">
                          {filteredNodeCount} / {totalNodeCount} files
                        </span>
                      </div>
                    </div>

                    {/* Graph */}
                    <div className="h-[600px]">
                      <GraphCanvas />
                    </div>
                  </>
                ) : (
                  <div className="text-center py-20 text-gray-500">
                    Enter a repository URL and click &#34;Analyze&#34; to
                    visualize the dependency graph
                  </div>
                )}
              </div>
            )}

            {activeTab === "stream" && (
              <div className="h-[600px]">
                <StreamPanel repoUrl={repoUrl} />
              </div>
            )}

            {activeTab === "readme" && (
              <div className="h-[600px]">
                <ReadmePanel repoUrl={repoUrl} />
              </div>
            )}

            {activeTab === "stats" && (
              <div>
                {graphData ? (
                  <div className="grid grid-cols-2 gap-6">
                    {/* Most Imported */}
                    <div className="bg-gradient-to-br from-blue-50 to-blue-100 rounded-lg p-6">
                      <h3 className="text-lg font-semibold text-gray-900 mb-4">
                        Most Imported Files
                      </h3>
                      <div className="space-y-2">
                        {graphData.statistics.most_imported
                          .slice(0, 5)
                          .map((stat, idx) => (
                            <div
                              key={idx}
                              className="flex items-center justify-between bg-white rounded p-3"
                            >
                              <span className="text-sm font-mono truncate flex-1">
                                {stat.path}
                              </span>
                              <span className="ml-2 px-2 py-1 bg-blue-500 text-white rounded text-xs font-semibold">
                                {stat.count}
                              </span>
                            </div>
                          ))}
                      </div>
                    </div>

                    {/* Most Importing */}
                    <div className="bg-gradient-to-br from-purple-50 to-purple-100 rounded-lg p-6">
                      <h3 className="text-lg font-semibold text-gray-900 mb-4">
                        Most Importing Files
                      </h3>
                      <div className="space-y-2">
                        {graphData.statistics.most_importing
                          .slice(0, 5)
                          .map((stat, idx) => (
                            <div
                              key={idx}
                              className="flex items-center justify-between bg-white rounded p-3"
                            >
                              <span className="text-sm font-mono truncate flex-1">
                                {stat.path}
                              </span>
                              <span className="ml-2 px-2 py-1 bg-purple-500 text-white rounded text-xs font-semibold">
                                {stat.count}
                              </span>
                            </div>
                          ))}
                      </div>
                    </div>

                    {/* Circular Dependencies */}
                    {graphData.statistics.circular_dependencies.length > 0 && (
                      <div className="col-span-2 bg-gradient-to-br from-red-50 to-red-100 rounded-lg p-6">
                        <h3 className="text-lg font-semibold text-gray-900 mb-4">
                          ⚠️ Circular Dependencies Detected
                        </h3>
                        <div className="space-y-3">
                          {graphData.statistics.circular_dependencies.map(
                            (cycle, idx) => (
                              <div key={idx} className="bg-white rounded p-3">
                                <div className="flex items-center gap-2 flex-wrap text-sm font-mono">
                                  {cycle.map((file, fileIdx) => (
                                    <React.Fragment key={fileIdx}>
                                      <span className="text-red-700">
                                        {file}
                                      </span>
                                      {fileIdx < cycle.length - 1 && (
                                        <span className="text-gray-400">→</span>
                                      )}
                                    </React.Fragment>
                                  ))}
                                </div>
                              </div>
                            ),
                          )}
                        </div>
                      </div>
                    )}

                    {/* Metadata */}
                    <div className="col-span-2 bg-gradient-to-br from-gray-50 to-gray-100 rounded-lg p-6">
                      <h3 className="text-lg font-semibold text-gray-900 mb-4">
                        Repository Metadata
                      </h3>
                      <div className="grid grid-cols-3 gap-4">
                        <div className="bg-white rounded p-4 text-center">
                          <div className="text-3xl font-bold text-primary-600">
                            {graphData.metadata.total_files}
                          </div>
                          <div className="text-sm text-gray-600 mt-1">
                            Total Files
                          </div>
                        </div>
                        <div className="bg-white rounded p-4 text-center">
                          <div className="text-3xl font-bold text-secondary-600">
                            {Object.keys(graphData.metadata.languages).length}
                          </div>
                          <div className="text-sm text-gray-600 mt-1">
                            Languages
                          </div>
                        </div>
                        <div className="bg-white rounded p-4 text-center">
                          <div className="text-3xl font-bold text-green-600">
                            {graphData.metadata.analysis_time_seconds}s
                          </div>
                          <div className="text-sm text-gray-600 mt-1">
                            Analysis Time
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                ) : (
                  <div className="text-center py-20 text-gray-500">
                    Analyze a repository to view statistics
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
