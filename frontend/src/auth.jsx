import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { api } from './api.js';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try { return sessionStorage.getItem('token') ? JSON.parse(sessionStorage.getItem('user') || 'null') : null; } catch { return null; }
  });
  useEffect(() => {
    const expireSession = () => setUser(null);
    window.addEventListener('dairyflow:session-expired', expireSession);
    return () => window.removeEventListener('dairyflow:session-expired', expireSession);
  }, []);
  const login = useCallback(async (email, password, portal) => {
    const result = await api.post('/auth/login', { email, password, portal });
    const role = result?.user?.role;
    if (!['ADMIN', 'CUSTOMER', 'DELIVERY'].includes(role) || result.role !== role || role !== portal) {
      throw new Error('The server could not verify this account role. Check that the correct portal is selected and that the deployed frontend and backend versions match.');
    }
    sessionStorage.setItem('token', result.access_token);
    sessionStorage.setItem('user', JSON.stringify(result.user));
    setUser(result.user);
    return result;
  }, []);
  const signup = useCallback(async (payload) => {
    const result = await api.post('/auth/signup', payload);
    const role = result?.user?.role;
    if (!['ADMIN', 'CUSTOMER'].includes(role)) {
      throw new Error('The server could not verify this account role.');
    }
    sessionStorage.setItem('token', result.access_token);
    sessionStorage.setItem('user', JSON.stringify(result.user));
    setUser(result.user);
    return result;
  }, []);
  const logout = useCallback(async () => {
    try { if (sessionStorage.getItem('token')) await api.post('/auth/logout', {}); } catch {
      // Always clear local credentials; the server-side token has a bounded expiry.
    } finally {
      sessionStorage.removeItem('token');
      sessionStorage.removeItem('user');
      sessionStorage.removeItem('milkroute-cart');
      sessionStorage.removeItem('milkroute-cart-order-key');
      setUser(null);
    }
  }, []);
  const value = useMemo(() => ({ user, login, signup, logout }), [user, login, signup, logout]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const value = useContext(AuthContext);
  if (!value) throw new Error('useAuth must be used within AuthProvider');
  return value;
}
