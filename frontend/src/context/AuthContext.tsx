import React, { createContext, useContext, useState } from 'react';
import { AuthMode, VillagePreset } from '../api/types';
import { loginOfficer } from '../api/client';
import { mockStore, VILLAGE_PRESETS } from '../api/mockData';

interface AuthContextValue {
  mode: AuthMode;
  token: string | null;
  officerName: string | null;
  selectedVillage: VillagePreset;
  setSelectedVillage: (v: VillagePreset) => void;
  loginLive: (username: string, password: string) => Promise<void>;
  enterDemoMode: () => void;
  logout: () => void;
  isDemo: boolean;
  isAuthenticated: boolean;
  backdropMode: 'field' | 'radar';
  toggleBackdropMode: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

const TOKEN_KEY = 'krishinetra_officer_token';
const USER_KEY = 'krishinetra_officer_user';

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [token, setToken] = useState<string | null>(() => sessionStorage.getItem(TOKEN_KEY));
  const [officerName, setOfficerName] = useState<string | null>(() => sessionStorage.getItem(USER_KEY));
  const [mode, setMode] = useState<AuthMode>(() =>
    sessionStorage.getItem(TOKEN_KEY) ? 'live' : 'unauthenticated'
  );
  const [selectedVillage, setSelectedVillage] = useState<VillagePreset>(VILLAGE_PRESETS[0]);
  const [backdropMode, setBackdropMode] = useState<'field' | 'radar'>('field');

  const toggleBackdropMode = () =>
    setBackdropMode((prev) => (prev === 'field' ? 'radar' : 'field'));

  const loginLive = async (username: string, password: string) => {
    const accessToken = await loginOfficer(username.trim(), password);
    sessionStorage.setItem(TOKEN_KEY, accessToken);
    sessionStorage.setItem(USER_KEY, username.trim());
    setToken(accessToken);
    setOfficerName(username.trim());
    setMode('live');
  };

  const enterDemoMode = () => {
    sessionStorage.removeItem(TOKEN_KEY);
    sessionStorage.removeItem(USER_KEY);
    setToken(null);
    setOfficerName('Demo Officer');
    setMode('demo');
  };

  const logout = () => {
    sessionStorage.removeItem(TOKEN_KEY);
    sessionStorage.removeItem(USER_KEY);
    mockStore.resetDemo();
    setToken(null);
    setOfficerName(null);
    setMode('unauthenticated');
  };

  return (
    <AuthContext.Provider
      value={{
        mode,
        token,
        officerName,
        selectedVillage,
        setSelectedVillage,
        loginLive,
        enterDemoMode,
        logout,
        isDemo: mode === 'demo',
        isAuthenticated: mode === 'live' || mode === 'demo',
        backdropMode,
        toggleBackdropMode,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
