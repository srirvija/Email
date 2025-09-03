import React, { useState, FormEvent } from 'react';
import { 
  Container, 
  Typography, 
  TextField, 
  Button, 
  Paper, 
  Link as MuiLink,
  Box,
  Alert,
  Select,
  MenuItem,
  FormControl,
  InputLabel
} from '@mui/material';
import { Link, useNavigate } from 'react-router-dom';
import { useDispatch, useSelector } from 'react-redux';
import { RootState, AppDispatch } from '../store';
import { registerUser, clearError } from '../store/slices/authSlice';

const RegisterPage: React.FC = () => {
  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [role, setRole] = useState<'viewer' | 'analyst' | 'admin'>('viewer');
  const [passwordError, setPasswordError] = useState('');

  const dispatch = useDispatch<AppDispatch>();
  const navigate = useNavigate();

  // Get auth state
  const { isLoading, error } = useSelector((state: RootState) => state.auth);

  const validatePassword = () => {
    // Password validation rules
    const passwordRegex = /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)[a-zA-Z\d]{8,}$/;
    
    if (password !== confirmPassword) {
      setPasswordError('Passwords do not match');
      return false;
    }

    if (!passwordRegex.test(password)) {
      setPasswordError('Password must be at least 8 characters, include uppercase, lowercase, and number');
      return false;
    }

    setPasswordError('');
    return true;
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();

    // Validate password before submission
    if (!validatePassword()) {
      return;
    }

    try {
      const result = await dispatch(registerUser({ 
        username, 
        email, 
        password,
        role 
      }));

      if (result.type === 'auth/registerUser/fulfilled') {
        navigate('/dashboard');
      }
    } catch (err) {
      console.error('Registration failed', err);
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
          Create Account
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
            helperText="3-20 characters, alphanumeric and underscore"
          />

          <TextField
            fullWidth
            label="Email"
            type="email"
            variant="outlined"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
            autoComplete="email"
          />

          <TextField
            fullWidth
            label="Password"
            type="password"
            variant="outlined"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            autoComplete="new-password"
            error={!!passwordError}
            helperText="At least 8 characters, include uppercase, lowercase, number"
          />

          <TextField
            fullWidth
            label="Confirm Password"
            type="password"
            variant="outlined"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            required
            autoComplete="new-password"
            error={!!passwordError}
            helperText={passwordError}
          />

          <FormControl fullWidth variant="outlined">
            <InputLabel>Role</InputLabel>
            <Select
              value={role}
              onChange={(e) => setRole(e.target.value as 'viewer' | 'analyst' | 'admin')}
              label="Role"
            >
              <MenuItem value="viewer">Viewer</MenuItem>
              <MenuItem value="analyst">Analyst</MenuItem>
              <MenuItem value="admin">Admin</MenuItem>
            </Select>
          </FormControl>

          <Button
            type="submit"
            fullWidth
            variant="contained"
            color="primary"
            disabled={isLoading}
            className="mt-4 py-3"
          >
            {isLoading ? 'Registering...' : 'Register'}
          </Button>
        </form>

        <Box className="mt-4 text-center">
          <Typography variant="body2">
            Already have an account? {' '}
            <MuiLink 
              component={Link} 
              to="/login" 
              color="primary"
            >
              Login
            </MuiLink>
          </Typography>
        </Box>
      </Paper>
    </Container>
  );
};

export default RegisterPage;
