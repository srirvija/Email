import React, { useState, useEffect } from 'react';
import { 
  Container, 
  Typography, 
  Paper, 
  Table, 
  TableBody, 
  TableCell, 
  TableContainer, 
  TableHead, 
  TableRow,
  Button,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  Box,
  Chip,
  Select,
  MenuItem,
  FormControl,
  InputLabel,
  Switch,
  FormControlLabel
} from '@mui/material';
import { 
  Visibility as ViewIcon, 
  CloudDownload as DownloadIcon,
  FilterList as FilterIcon
} from '@mui/icons-material';
import axios from 'axios';
import { useSelector } from 'react-redux';
import { RootState } from '../store';

interface EmailRecord {
  id: string;
  sender: string;
  recipients: string;
  subject: string;
  body: string;
  received_at: string;
  ip_address: string;
  attachments?: string;
}

interface FilterConfig {
  sender?: string;
  subject?: string;
  dateFrom?: string;
  dateTo?: string;
}

const EmailListenerPage: React.FC = () => {
  const { user } = useSelector((state: RootState) => state.auth);
  const [emails, setEmails] = useState<EmailRecord[]>([]);
  const [selectedEmail, setSelectedEmail] = useState<EmailRecord | null>(null);
  const [filterDialogOpen, setFilterDialogOpen] = useState(false);
  const [filterConfig, setFilterConfig] = useState<FilterConfig>({});
  const [sinkholeConfig, setSinkholeConfig] = useState({
    enabled: true,
    blockUnknownSenders: false,
    maxEmailRetention: 30
  });

  // Fetch emails
  const fetchEmails = async () => {
    try {
      const response = await axios.get('/api/email/inbox', { 
        params: filterConfig 
      });
      setEmails(response.data);
    } catch (error) {
      console.error('Failed to fetch emails', error);
    }
  };

  useEffect(() => {
    fetchEmails();
  }, [filterConfig]);

  // View email details
  const handleViewEmail = (email: EmailRecord) => {
    setSelectedEmail(email);
  };

  // Download email
  const handleDownloadEmail = async (email: EmailRecord) => {
    try {
      const response = await axios.get(`/api/email/download/${email.id}`, {
        responseType: 'blob'
      });
      const blob = new Blob([response.data], { type: 'message/rfc822' });
      const link = document.createElement('a');
      link.href = window.URL.createObjectURL(blob);
      link.download = `email_${email.id}.eml`;
      link.click();
    } catch (error) {
      console.error('Failed to download email', error);
    }
  };

  // Update sinkhole configuration
  const updateSinkholeConfig = async () => {
    try {
      await axios.post('/api/email/sinkhole/config', sinkholeConfig);
    } catch (error) {
      console.error('Failed to update sinkhole config', error);
    }
  };

  return (
    <Container maxWidth="xl" className="mt-8 animate-fade-in">
      <Paper elevation={6} className="p-6 rounded-xl">
        <Box className="flex justify-between items-center mb-6">
          <Typography variant="h4" className="text-primary-500">
            Email Inbox & Sinkhole
          </Typography>
          <Button 
            variant="outlined" 
            startIcon={<FilterIcon />} 
            onClick={() => setFilterDialogOpen(true)}
          >
            Filter Emails
          </Button>
        </Box>

        {/* Sinkhole Configuration */}
        <Paper variant="outlined" className="p-4 mb-6">
          <Typography variant="h6" className="mb-4">Sinkhole Configuration</Typography>
          <Box className="grid grid-cols-3 gap-4">
            <FormControlLabel
              control={
                <Switch
                  checked={sinkholeConfig.enabled}
                  onChange={(e) => {
                    setSinkholeConfig({...sinkholeConfig, enabled: e.target.checked});
                    updateSinkholeConfig();
                  }}
                />
              }
              label="Sinkhole Enabled"
            />
            <FormControlLabel
              control={
                <Switch
                  checked={sinkholeConfig.blockUnknownSenders}
                  onChange={(e) => {
                    setSinkholeConfig({...sinkholeConfig, blockUnknownSenders: e.target.checked});
                    updateSinkholeConfig();
                  }}
                />
              }
              label="Block Unknown Senders"
            />
            <TextField
              label="Max Email Retention (Days)"
              type="number"
              value={sinkholeConfig.maxEmailRetention}
              onChange={(e) => {
                setSinkholeConfig({...sinkholeConfig, maxEmailRetention: parseInt(e.target.value)});
                updateSinkholeConfig();
              }}
              variant="outlined"
            />
          </Box>
        </Paper>

        {/* Email List */}
        <TableContainer>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>Sender</TableCell>
                <TableCell>Recipients</TableCell>
                <TableCell>Subject</TableCell>
                <TableCell>Received At</TableCell>
                <TableCell>IP Address</TableCell>
                <TableCell>Actions</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {emails.map((email) => (
                <TableRow key={email.id}>
                  <TableCell>{email.sender}</TableCell>
                  <TableCell>{email.recipients}</TableCell>
                  <TableCell>{email.subject}</TableCell>
                  <TableCell>{new Date(email.received_at).toLocaleString()}</TableCell>
                  <TableCell>{email.ip_address}</TableCell>
                  <TableCell>
                    <Box className="space-x-2">
                      <Button 
                        size="small" 
                        variant="outlined" 
                        startIcon={<ViewIcon />}
                        onClick={() => handleViewEmail(email)}
                      >
                        View
                      </Button>
                      <Button 
                        size="small" 
                        variant="outlined" 
                        startIcon={<DownloadIcon />}
                        onClick={() => handleDownloadEmail(email)}
                      >
                        Download
                      </Button>
                    </Box>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      </Paper>

      {/* Email Details Dialog */}
      <Dialog 
        open={!!selectedEmail} 
        onClose={() => setSelectedEmail(null)}
        maxWidth="md"
        fullWidth
      >
        {selectedEmail && (
          <>
            <DialogTitle>Email Details</DialogTitle>
            <DialogContent>
              <Box className="space-y-4">
                <Typography variant="subtitle1">
                  <strong>From:</strong> {selectedEmail.sender}
                </Typography>
                <Typography variant="subtitle1">
                  <strong>To:</strong> {selectedEmail.recipients}
                </Typography>
                <Typography variant="subtitle1">
                  <strong>Subject:</strong> {selectedEmail.subject}
                </Typography>
                <Typography variant="subtitle1">
                  <strong>Received At:</strong> {new Date(selectedEmail.received_at).toLocaleString()}
                </Typography>
                <Typography variant="subtitle1">
                  <strong>IP Address:</strong> {selectedEmail.ip_address}
                </Typography>
                {selectedEmail.attachments && (
                  <Box>
                    <Typography variant="subtitle1">
                      <strong>Attachments:</strong>
                    </Typography>
                    <Box className="flex flex-wrap gap-2">
                      {selectedEmail.attachments.split(',').map((attachment) => (
                        <Chip 
                          key={attachment} 
                          label={attachment} 
                          variant="outlined" 
                          color="primary" 
                        />
                      ))}
                    </Box>
                  </Box>
                )}
                <Typography variant="body1" className="mt-4">
                  <strong>Body:</strong>
                  <pre className="bg-gray-100 p-4 rounded-md overflow-x-auto">
                    {selectedEmail.body}
                  </pre>
                </Typography>
              </Box>
            </DialogContent>
            <DialogActions>
              <Button onClick={() => setSelectedEmail(null)}>Close</Button>
            </DialogActions>
          </>
        )}
      </Dialog>

      {/* Filter Dialog */}
      <Dialog 
        open={filterDialogOpen} 
        onClose={() => setFilterDialogOpen(false)}
        maxWidth="sm"
        fullWidth
      >
        <DialogTitle>Filter Emails</DialogTitle>
        <DialogContent>
          <Box className="space-y-4">
            <TextField
              fullWidth
              label="Sender"
              variant="outlined"
              value={filterConfig.sender || ''}
              onChange={(e) => setFilterConfig({...filterConfig, sender: e.target.value})}
            />
            <TextField
              fullWidth
              label="Subject"
              variant="outlined"
              value={filterConfig.subject || ''}
              onChange={(e) => setFilterConfig({...filterConfig, subject: e.target.value})}
            />
            <TextField
              fullWidth
              label="From Date"
              type="date"
              variant="outlined"
              InputLabelProps={{ shrink: true }}
              value={filterConfig.dateFrom || ''}
              onChange={(e) => setFilterConfig({...filterConfig, dateFrom: e.target.value})}
            />
            <TextField
              fullWidth
              label="To Date"
              type="date"
              variant="outlined"
              InputLabelProps={{ shrink: true }}
              value={filterConfig.dateTo || ''}
              onChange={(e) => setFilterConfig({...filterConfig, dateTo: e.target.value})}
            />
          </Box>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setFilterDialogOpen(false)}>Cancel</Button>
          <Button 
            variant="contained" 
            color="primary" 
            onClick={() => {
              fetchEmails();
              setFilterDialogOpen(false);
            }}
          >
            Apply Filters
          </Button>
        </DialogActions>
      </Dialog>
    </Container>
  );
};

export default EmailListenerPage;
