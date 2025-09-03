import React, { useState, FormEvent } from 'react';
import { 
  Container, 
  Typography, 
  TextField, 
  Button, 
  Paper, 
  Link as MuiLink,
  Box,
  Alert
} from '@mui/material';
import { Link, useNavigate } from 'react-router-dom';
import { useDispatch, useSelector } from 'react-redux';
import { RootState, AppDispatch } from '../store';
import { loginUser, clearError } from '../store/slices/authSlice';

const LoginPage: React.FC = () => {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const dispatch = useDispatch<AppDispatch>();
  const navigate = useNavigate();

  // Get auth state
  const { isLoading, error } = useSelector((state: RootState) => state.auth);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();

    try {
      const result = await dispatch(loginUser({ username, password }));

      if (result.type === 'auth/loginUser/fulfilled') {
        navigate('/dashboard');
      }
    } catch (err) {
      console.error('Login failed', err);
    }
  };

  const handleClearError = () => {
    dispatch(clearError());
  };

  return (
    <Container 
      maxWidth="xs" 
      className="flex items-center justify-center min-h-screen animate-fade-in"
    >
      <Paper 
        elevation={6} 
        className="p-6 w-full rounded-xl shadow-large"
      >
        <Typography 
          variant="h4" 
          align="center" 
          className="mb-6 font-bold text-primary-500"
        >
          SMTP Checker
        </Typography>

        {error && (
          <Alert 
            severity="error" 
            onClose={handleClearError} 
            className="mb-4"
          >
            {error}
          </Alert>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <TextField
            fullWidth
            label="Username"
            variant="outlined"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            required
            autoComplete="username"
          />

          <TextField
            fullWidth
            label="Password"
            type="password"
            variant="outlined"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            autoComplete="current-password"
          />

          <Button
            type="submit"
            fullWidth
            variant="contained"
            color="primary"
            disabled={isLoading}
            className="mt-4 py-3"
          >
            {isLoading ? 'Logging in...' : 'Login'}
          </Button>
        </form>

        <Box className="mt-4 text-center">
          <Typography variant="body2">
            Don't have an account? {' '}
            <MuiLink 
              component={Link} 
              to="/register" 
              color="primary"
            >
              Register
            </MuiLink>
          </Typography>
        </Box>
      </Paper>
    </Container>
  );
};

export default LoginPage;
