class Auth {
    static setToken(token) {
        localStorage.setItem('token', token);
    }

    static getToken() {
        return localStorage.getItem('token');
    }

    static removeToken() {
        localStorage.removeItem('token');
    }

    static isAuthenticated() {
        return !!this.getToken();
    }

    // Decode the JWT payload locally (no API call) for role/expiry checks.
    static getTokenPayload() {
        const token = this.getToken();
        if (!token) return null;
        try {
            const parts = token.split('.');
            if (parts.length !== 3) return null;
            const base64 = parts[1].replace(/-/g, '+').replace(/_/g, '/');
            const padded = base64 + '='.repeat((4 - (base64.length % 4)) % 4);
            return JSON.parse(atob(padded));
        } catch (error) {
            return null;
        }
    }

    static isTokenExpired() {
        const payload = this.getTokenPayload();
        if (!payload || !payload.exp) return false;
        return Date.now() >= payload.exp * 1000;
    }

    // Session stays alive until the user logs out (or the JWT itself expires).
    static hasValidSession() {
        return this.isAuthenticated() && !this.isTokenExpired();
    }

    static async getCurrentUser() {
        if (!this.isAuthenticated()) return null;
        try {
            return await ApiClient.get('/auth/me');
        } catch (error) {
            this.removeToken();
            return null;
        }
    }

    static async requireAuth(allowedRoles = []) {
        const user = await this.getCurrentUser();
        if (!user) {
            window.location.href = '/login.html';
            return null;
        }

        if (allowedRoles.length > 0 && !allowedRoles.includes(user.role) && user.role !== 'super_admin') {
            this.redirectByRole(user.role);
            return null;
        }
        
        return user;
    }

    static redirectByRole(role) {
        if (role === 'student') window.location.href = '/student/dashboard.html';
        else if (role === 'committee_admin') window.location.href = '/admin/dashboard.html';
        else if (role === 'super_admin') window.location.href = '/superadmin/dashboard.html';
        else window.location.href = '/index.html';
    }

    static logout() {
        this.removeToken();
        window.location.href = '/index.html';
    }
}
