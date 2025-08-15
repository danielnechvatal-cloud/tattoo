// src/context/ThemeContext.js - Context pro správu tématu
import React, { createContext, useContext } from 'react';

export const ThemeContext = createContext({
  theme: null,
  isDarkMode: false,
  toggleTheme: () => {},
});

export const useTheme = () => {
  const context = useContext(ThemeContext);
  if (!context) {
    throw new Error('useTheme must be used within a ThemeProvider');
  }
  return context;
};