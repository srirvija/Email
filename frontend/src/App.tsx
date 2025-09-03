import React, { useState, useMemo } from 'react';
import { 
  BrowserRouter as Router, 
  Routes, 
  Route, 
  Navigate 
} from 'react-router-dom';
import { 
  ThemeProvider, 
  createTheme, 
  CssBaseline 
} from '@mui/material';
import { useSelector } from 'react-redux';
import { RootState } from './store';

// Import pages
import LoginPage from './pages/LoginPage';
import RegisterPage from './pages/RegisterPage';
import DashboardPage from './pages/DashboardPage';
import EmailSenderPage from './pages/EmailSenderPage';
import EmailListenerPage from './pages/EmailListenerPage';
import FileReputationPage from './pages/FileReputationPage';
import SystemConfigPage from './pages/SystemConfigPage';

// Components
import PrivateRoute from './components/PrivateRoute';
import Navbar from './components/Navbar';

const App: React.FC = () => {
  // Theme management
  const [isDarkMode, setIsDarkMode] = useState(false);

  // Get authentication state
  const { isAuthenticated, user } = useSelector((state: RootState) => state.auth);

  // Create theme
  const theme = useMemo(() => 
    createTheme({
      palette: {
        mode: isDarkMode ? 'dark' : 'light',
        primary: {
          main: '#2196f3', // Material Blue
        },
        secondary: {
          main: '#e91e63', // Material Pink
        },
      },
      typography: {
        fontFamily: 'Inter, Arial, sans-serif',
      }
    }), 
    [isDarkMode]
  );

  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <Router>
        {isAuthenticated && <Navbar 
          isDarkMode={isDarkMode} 
          toggleDarkMode={() => setIsDarkMode(!isDarkMode)} 
        />}
        <Routes>
          {/* Public Routes */}
          <Route path="/login" element={
            isAuthenticated ? <Navigate to="/dashboard" /> : <LoginPage />
          } />
          <Route path="/register" element={
            isAuthenticated ? <Navigate to="/dashboard" /> : <RegisterPage />
          } />

          {/* Protected Routes */}
          <Route 
            path="/dashboard" 
            element={
              <PrivateRoute>
                <DashboardPage />
              </PrivateRoute>
            } 
          />
          <Route 
            path="/email/send" 
            element={
              <PrivateRoute requiredRole={['admin', 'analyst']}>
                <EmailSenderPage />
              </PrivateRoute>
            } 
          />
          <Route 
            path="/email/inbox" 
            element={
              <PrivateRoute requiredRole={['admin', 'analyst']}>
                <EmailListenerPage />
              </PrivateRoute>
            } 
          />
          <Route 
            path="/file-reputation" 
            element={
              <PrivateRoute>
                <FileReputationPage />
              </PrivateRoute>
            } 
          />
          <Route 
            path="/system-config" 
            element={
              <PrivateRoute requiredRole={['admin']}>
                <SystemConfigPage />
              </PrivateRoute>
            } 
          />

          {/* Redirect */}
          <Route 
            path="/" 
            element={
              isAuthenticated ? <Navigate to="/dashboard" /> : <Navigate to="/login" />
            } 
          />
        </Routes>
      </Router>
    </ThemeProvider>
  );
};

export default App;
