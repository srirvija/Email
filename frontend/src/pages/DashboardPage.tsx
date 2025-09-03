import React, { useState, useEffect } from 'react';
import { 
  Container, 
  Typography, 
  Grid, 
  Paper, 
  Box,
  Card,
  CardContent,
  CardHeader,
  Divider,
  List,
  ListItem,
  ListItemIcon,
  ListItemText
} from '@mui/material';
import { 
  Email as EmailIcon, 
  CloudUpload as FileIcon, 
  Security as SecurityIcon,
  Dashboard as DashboardIcon,
  Warning as WarningIcon,
  CheckCircle as SuccessIcon
} from '@mui/icons-material';
import { useSelector } from 'react-redux';
import { RootState } from '../store';
import axios from 'axios';

interface SystemStats {
  total_emails_processed: number;
  total_files_checked: number;
  malicious_files_detected: number;
  recent_emails: Array<{
    sender: string;
    subject: string;
    received_at: string;
  }>;
  recent_file_reputation_checks: Array<{
    filename: string;
    verdict: 'clean' | 'suspicious' | 'malicious';
    checked_at: string;
  }>;
}

const DashboardPage: React.FC = () => {
  const { user } = useSelector((state: RootState) => state.auth);
  const [systemStats, setSystemStats] = useState<SystemStats | null>(null);

  useEffect(() => {
    const fetchSystemStats = async () => {
      try {
        const response = await axios.get('/api/dashboard/stats');
        setSystemStats(response.data);
      } catch (error) {
        console.error('Failed to fetch system stats', error);
      }
    };

    fetchSystemStats();
  }, []);

  const getVerdictIcon = (verdict: string) => {
    switch (verdict) {
      case 'malicious': return <WarningIcon color="error" />;
      case 'suspicious': return <WarningIcon color="warning" />;
      default: return <SuccessIcon color="success" />;
    }
  };

  return (
    <Container maxWidth="xl" className="mt-8 animate-fade-in">
      <Typography variant="h4" className="mb-6 text-primary-500">
        Dashboard
      </Typography>

      <Grid container spacing={4}>
        {/* System Overview */}
        <Grid item xs={12} md={4}>
          <Paper elevation={6} className="p-6 rounded-xl h-full">
            <Typography variant="h6" className="mb-4">
              System Overview
            </Typography>
            <Box className="space-y-4">
              <Card variant="outlined">
                <CardContent className="flex items-center">
                  <EmailIcon className="mr-4 text-primary-500" />
                  <Box>
                    <Typography variant="subtitle1">
                      Emails Processed
                    </Typography>
                    <Typography variant="h5">
                      {systemStats?.total_emails_processed || 0}
                    </Typography>
                  </Box>
                </CardContent>
              </Card>

              <Card variant="outlined">
                <CardContent className="flex items-center">
                  <FileIcon className="mr-4 text-primary-500" />
                  <Box>
                    <Typography variant="subtitle1">
                      Files Checked
                    </Typography>
                    <Typography variant="h5">
                      {systemStats?.total_files_checked || 0}
                    </Typography>
                  </Box>
                </CardContent>
              </Card>

              <Card variant="outlined">
                <CardContent className="flex items-center">
                  <SecurityIcon className="mr-4 text-primary-500" />
                  <Box>
                    <Typography variant="subtitle1">
                      Malicious Files
                    </Typography>
                    <Typography variant="h5" color="error">
                      {systemStats?.malicious_files_detected || 0}
                    </Typography>
                  </Box>
                </CardContent>
              </Card>
            </Box>
          </Paper>
        </Grid>

        {/* Recent Emails */}
        <Grid item xs={12} md={4}>
          <Paper elevation={6} className="p-6 rounded-xl h-full">
            <Typography variant="h6" className="mb-4">
              Recent Emails
            </Typography>
            <List>
              {systemStats?.recent_emails.map((email, index) => (
                <React.Fragment key={index}>
                  <ListItem>
                    <ListItemIcon>
                      <EmailIcon />
                    </ListItemIcon>
                    <ListItemText
                      primary={email.subject}
                      secondary={`From: ${email.sender} | ${new Date(email.received_at).toLocaleString()}`}
                    />
                  </ListItem>
                  {index < (systemStats.recent_emails.length - 1) && <Divider />}
                </React.Fragment>
              ))}
            </List>
          </Paper>
        </Grid>

        {/* File Reputation Checks */}
        <Grid item xs={12} md={4}>
          <Paper elevation={6} className="p-6 rounded-xl h-full">
            <Typography variant="h6" className="mb-4">
              Recent File Checks
            </Typography>
            <List>
              {systemStats?.recent_file_reputation_checks.map((file, index) => (
                <React.Fragment key={index}>
                  <ListItem>
                    <ListItemIcon>
                      {getVerdictIcon(file.verdict)}
                    </ListItemIcon>
                    <ListItemText
                      primary={file.filename}
                      secondary={`Verdict: ${file.verdict} | ${new Date(file.checked_at).toLocaleString()}`}
                    />
                  </ListItem>
                  {index < (systemStats.recent_file_reputation_checks.length - 1) && <Divider />}
                </React.Fragment>
              ))}
            </List>
          </Paper>
        </Grid>
      </Grid>
    </Container>
  );
};

export default DashboardPage;
