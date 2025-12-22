const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

export interface ApiError {
    error: string;
    message: string;
    path: string;
}

class ApiClient {
    private baseUrl: string;

    constructor(baseUrl: string) {
        this.baseUrl = baseUrl;
    }

    private async handleResponse<T>(response: Response): Promise<T> {
        if (!response.ok) {
            const error: ApiError = await response.json();
            throw new Error(error.message || 'API request failed');
        }
        return response.json();
    }

    async analyzeGraph(repoUrl: string) {
        const response = await fetch(`${this.baseUrl}/analyze/graph`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ url: repoUrl })
        });

        return this.handleResponse(response);
    }

    async analyzeDependencies(repoUrl: string) {
        const response = await fetch(`${this.baseUrl}/analyze/dependencies`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ url: repoUrl })
        });

        return this.handleResponse(response);
    }

    async generateReadme(repoUrl: string, summary?: string) {
        const response = await fetch(`${this.baseUrl}/generate/readme`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ url: repoUrl, summary })
        });

        return this.handleResponse(response);
    }

    async generateUnitTest(repoUrl: string, filePath: string) {
        const response = await fetch(`${this.baseUrl}/generate/unit-test`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ url: repoUrl, file_path: filePath })
        });

        return this.handleResponse(response);
    }

    createDocumentationStream(repoUrl: string): EventSource {
        const encodedUrl = encodeURIComponent(repoUrl);
        return new EventSource(`${this.baseUrl}/generate/documentation/stream?url=${encodedUrl}`);
    }

    async healthCheck() {
        const response = await fetch(`${this.baseUrl}/health`);
        return this.handleResponse(response);
    }
}

export const apiClient = new ApiClient(API_BASE_URL);