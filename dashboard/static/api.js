// API client for dashboard
const API_BASE = window.location.origin;

class DashboardAPI {
    async getStats() {
        const response = await fetch(`${API_BASE}/v1/stats`);
        return await response.json();
    }
    
    async getProviders() {
        const response = await fetch(`${API_BASE}/v1/providers`);
        return await response.json();
    }
    
    async getPerformance(complexityLevel = null) {
        const url = complexityLevel 
            ? `${API_BASE}/v1/performance?complexity_level=${complexityLevel}`
            : `${API_BASE}/v1/performance`;
        const response = await fetch(url);
        return await response.json();
    }
    
    async getForecast(userId = null, daysAhead = 30) {
        const url = userId
            ? `${API_BASE}/v1/forecast?user_id=${userId}&days_ahead=${daysAhead}`
            : `${API_BASE}/v1/forecast?days_ahead=${daysAhead}`;
        const response = await fetch(url);
        return await response.json();
    }
    
    async getAnomalies(days = 7) {
        const response = await fetch(`${API_BASE}/v1/anomalies?days=${days}`);
        return await response.json();
    }
    
    async getShadowStats() {
        const response = await fetch(`${API_BASE}/v1/shadow/stats`);
        return await response.json();
    }
}

const api = new DashboardAPI();

