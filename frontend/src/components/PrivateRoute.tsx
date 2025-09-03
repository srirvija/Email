import React from 'react';
import { Navigate } from 'react-router-dom';
import { useSelector } from 'react-redux';
import { RootState } from '../store';
import { 
  Container, 
  Typography, 
  Box 
} from '@mui/material';

interface PrivateRouteProps {
  children: React.ReactNode;
  requiredRole?: ('admin' | 'analyst' | 'viewer')[];
}

const PrivateRoute: React.FC<PrivateRouteProps> = ({ 
  children, 
  requiredRole = ['admin', 'analyst', 'viewer'] 
}) => {
  const { isAuthenticated, user } = useSelector((state: RootState) => state.auth);

  // Check if user is authenticated
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  // Check user role
  if (user && !requiredRole.includes(user.role)) {
    return (
      <Container maxWidth="sm" className="mt-12 text-center">
        <Box className="bg-red-100 p-6 rounded-xl shadow-medium">
          <Typography variant="h5" color="error" className="mb-4">
            Access Denied
          </Typography>
          <Typography variant="body1" className="mb-4">
            You do not have permission to access this page.
          </Typography>
          <Typography variant="body2" color="textSecondary">
            Your current role: {user.role}
            <br />
            Required role: {requiredRole.join(' or ')}
          </Typography>
        </Box>
      </Container>
    );
  }

  // Render children if authenticated and role is allowed
  return <>{children}</>;
};

export default PrivateRoute;
