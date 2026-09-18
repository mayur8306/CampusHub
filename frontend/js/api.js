// Determine API Base URL dynamically for local dev vs production deployment
const isLocalhost = Boolean(
    typeof window !== 'undefined' && (
        window.location.hostname === 'localhost' ||
        window.location.hostname === '127.0.0.1' ||
        window.location.hostname === '' ||
        window.location.protocol === 'file:'
    )
);

const API_BASE_URL = (typeof window !== 'undefined' && window.CAMPUSHUB_API_URL) ||
    (typeof localStorage !== 'undefined' && localStorage.getItem('campushub_api_url')) ||
    (isLocalhost
        ? 'http://127.0.0.1:8080/api'
        : 'https://campushub-api.onrender.com/api');

class ApiClient {
    static baseUrl = API_BASE_URL;

    static async request(endpoint, method = 'GET', body = null) {
        const headers = {
            'Content-Type': 'application/json'
        };

        const token = localStorage.getItem('token');
        if (token) {
            headers['Authorization'] = `Bearer ${token}`;
        }

        const config = {
            method,
            headers
        };

        if (body) {
            config.body = JSON.stringify(body);
        }

        try {
            const response = await fetch(`${API_BASE_URL}${endpoint}`, config);
            
            if (response.status === 401) {
                // Unauthorized - clear token and redirect if not already on login
                localStorage.removeItem('token');
                if (!window.location.pathname.endsWith('login.html')) {
                    window.location.href = '/login.html';
                }
            }

            const data = await response.json().catch(() => null);
            
            if (!response.ok) {
                throw {
                    status: response.status,
                    message: data?.detail || 'An error occurred',
                    data
                };
            }
            
            return data;
        } catch (error) {
            if (error.status) throw error;
            throw { status: 500, message: 'Network error or server unavailable' };
        }
    }

    static get(endpoint) { return this.request(endpoint, 'GET'); }
    static post(endpoint, body) { return this.request(endpoint, 'POST', body); }
    static put(endpoint, body) { return this.request(endpoint, 'PUT', body); }
    static patch(endpoint, body) { return this.request(endpoint, 'PATCH', body); }
    static delete(endpoint) { return this.request(endpoint, 'DELETE'); }

    static async upload(endpoint, formData) {
        const token = localStorage.getItem('token');
        const headers = {};
        if (token) {
            headers['Authorization'] = `Bearer ${token}`;
        }

        try {
            const response = await fetch(`${API_BASE_URL}${endpoint}`, {
                method: 'POST',
                headers,
                body: formData
            });

            if (response.status === 401) {
                localStorage.removeItem('token');
                if (!window.location.pathname.endsWith('login.html')) {
                    window.location.href = '/login.html';
                }
            }

            const data = await response.json().catch(() => null);

            if (!response.ok) {
                throw {
                    status: response.status,
                    message: data?.detail || 'Upload failed',
                    data
                };
            }

            return data;
        } catch (error) {
            if (error.status) throw error;
            throw { status: 500, message: 'Network error or server unavailable' };
        }
    }
}
