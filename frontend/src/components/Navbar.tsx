import React from 'react';
import { 
  AppBar, 
  Toolbar, 
  Typography, 
  Button, 
  IconButton,
  Tooltip,
  Box
} from '@mui/material';
import { 
  Brightness4 as DarkModeIcon, 
  Brightness7 as LightModeIcon,
  ExitToApp as LogoutIcon,
  Dashboard as DashboardIcon,
  Email as EmailIcon,
  Security as SecurityIcon,
  CloudUpload as FileReputationIcon
} from '@mui/icons-material';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { useDispatch, useSelector } from 'react-redux';
import { RootState, AppDispatch } from '../store';
import { logout } from '../store/slices/authSlice';

interface NavbarProps {
  isDarkMode: boolean;
  toggleDarkMode: () => void;
}

const Navbar: React.FC<NavbarProps> = ({ isDarkMode, toggleDarkMode }) => {
  const dispatch = useDispatch<AppDispatch>();
  const navigate = useNavigate();
  const location = useLocation();

  const { user } = useSelector((state: RootState) => state.auth);

  const handleLogout = () => {
    dispatch(logout());
    navigate('/login');
  };

  const navItems = [
    { 
      label: 'Dashboard', 
      icon: <DashboardIcon />, 
      path: '/dashboard',
      roles: ['admin', 'analyst', 'viewer']
    },
    { 
      label: 'Send Email', 
      icon: <EmailIcon />, 
      path: '/email/send',
      roles: ['admin', 'analyst']
    },
    { 
      label: 'Email Inbox', 
      icon: <EmailIcon />, 
      path: '/email/inbox',
      roles: ['admin', 'analyst']
    },
    { 
      label: 'File Reputation', 
      icon: <FileReputationIcon />, 
      path: '/file-reputation',
      roles: ['admin', 'analyst', 'viewer']
    },
    { 
      label: 'System Config', 
      icon: <SecurityIcon />, 
      path: '/system-config',
      roles: ['admin']
    }
  ];

  return (
    <AppBar position="static" color="primary">
      <Toolbar className="flex justify-between items-center">
        <Box className="flex items-center">
          <Typography 
            variant="h6" 
            component={Link} 
            to="/dashboard" 
            className="text-white no-underline mr-4"
          >
            SMTP Checker
          </Typography>

          <Box className="space-x-2">
            {navItems
              .filter(item => user && item.roles.includes(user.role))
              .map((item) => (
                <Tooltip key={item.path} title={item.label}>
                  <IconButton
                    color={location.pathname === item.path ? 'secondary' : 'inherit'}
                    component={Link}
                    to={item.path}
                  >
                    {item.icon}
                  </IconButton>
                </Tooltip>
              ))
            }
          </Box>
        </Box>

        <Box className="flex items-center space-x-2">
          {user && (
            <Typography variant="body2" className="text-white mr-2">
              {user.username} ({user.role})
            </Typography>
          )}

          <Tooltip title={isDarkMode ? 'Light Mode' : 'Dark Mode'}>
            <IconButton color="inherit" onClick={toggleDarkMode}>
              {isDarkMode ? <LightModeIcon /> : <DarkModeIcon />}
            </IconButton>
          </Tooltip>

          <Tooltip title="Logout">
            <IconButton color="inherit" onClick={handleLogout}>
              <LogoutIcon />
            </IconButton>
          </Tooltip>
        </Box>
      </Toolbar>
    </AppBar>
  );
};

export default Navbar;
