import React, { useState, FormEvent } from 'react';
import { 
  Container, 
  Typography, 
  TextField, 
  Button, 
  Paper, 
  Box,
  Chip,
  IconButton,
  Tooltip,
  Select,
  MenuItem,
  FormControl,
  InputLabel,
  Switch,
  FormControlLabel,
  Alert
} from '@mui/material';
import { 
  Add as AddIcon, 
  Delete as DeleteIcon, 
  CloudUpload as UploadIcon 
} from '@mui/icons-material';
import { useSelector } from 'react-redux';
import { RootState } from '../store';
import axios from 'axios';

interface Attachment {
  file: File;
  name: string;
}

const EmailSenderPage: React.FC = () => {
  const { user } = useSelector((state: RootState) => state.auth);

  // Form state
  const [sender, setSender] = useState('');
  const [recipients, setRecipients] = useState<string[]>([]);
  const [ccRecipients, setCcRecipients] = useState<string[]>([]);
  const [bccRecipients, setBccRecipients] = useState<string[]>([]);
  const [subject, setSubject] = useState('');
  const [body, setBody] = useState('');
  const [htmlBody, setHtmlBody] = useState('');
  const [useHtml, setUseHtml] = useState(false);
  const [attachments, setAttachments] = useState<Attachment[]>([]);
  const [smtpConfig, setSmtpConfig] = useState({
    host: 'localhost',
    port: 587,
    useTls: true,
    username: '',
    password: ''
  });

  // Validation and submission state
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Recipient management
  const addRecipient = (
    recipientList: string[], 
    setRecipientList: React.Dispatch<React.SetStateAction<string[]>>
  ) => {
    const newRecipient = prompt('Enter email address:');
    if (newRecipient && 
        /^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/.test(newRecipient) &&
        !recipientList.includes(newRecipient)) {
      setRecipientList([...recipientList, newRecipient]);
    }
  };

  const removeRecipient = (
    index: number, 
    recipientList: string[], 
    setRecipientList: React.Dispatch<React.SetStateAction<string[]>>
  ) => {
    const newList = [...recipientList];
    newList.splice(index, 1);
    setRecipientList(newList);
  };

  // File attachment handling
  const handleFileUpload = (event: React.ChangeEvent<HTMLInputElement>) => {
    const files = event.target.files;
    if (files) {
      const newAttachments: Attachment[] = Array.from(files).map(file => ({
        file,
        name: file.name
      }));
      
      // Validate file types and size
      const validAttachments = newAttachments.filter(attachment => {
        const maxSize = 50 * 1024 * 1024; // 50MB
        const allowedTypes = [
          '.pdf', '.docx', '.txt', '.jpg', '.png', 
          'application/pdf', 'application/msword', 
          'text/plain', 'image/jpeg', 'image/png'
        ];
        
        return (
          attachment.file.size <= maxSize && 
          allowedTypes.some(type => 
            attachment.file.type.includes(type) || 
            attachment.file.name.endsWith(type.replace('.', ''))
          )
        );
      });

      setAttachments(prevAttachments => [...prevAttachments, ...validAttachments]);
    }
  };

  const removeAttachment = (index: number) => {
    const newAttachments = [...attachments];
    newAttachments.splice(index, 1);
    setAttachments(newAttachments);
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setIsSubmitting(true);
    setError(null);
    setSuccess(null);

    try {
      // Prepare form data
      const formData = new FormData();
      formData.append('sender', sender);
      recipients.forEach(r => formData.append('recipients', r));
      ccRecipients.forEach(r => formData.append('cc', r));
      bccRecipients.forEach(r => formData.append('bcc', r));
      formData.append('subject', subject);
      
      // Append body based on HTML toggle
      if (useHtml) {
        formData.append('html_body', htmlBody);
      } else {
        formData.append('body', body);
      }

      // Append attachments
      attachments.forEach(attachment => {
        formData.append('attachments', attachment.file);
      });

      // Append SMTP configuration
      formData.append('smtp_host', smtpConfig.host);
      formData.append('smtp_port', smtpConfig.port.toString());
      formData.append('smtp_use_tls', smtpConfig.useTls.toString());
      if (smtpConfig.username) {
        formData.append('smtp_username', smtpConfig.username);
        formData.append('smtp_password', smtpConfig.password);
      }

      // Send email
      const response = await axios.post('/api/email/send', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });

      setSuccess('Email sent successfully!');
      
      // Reset form
      setSender('');
      setRecipients([]);
      setCcRecipients([]);
      setBccRecipients([]);
      setSubject('');
      setBody('');
      setHtmlBody('');
      setAttachments([]);
    } catch (err) {
      setError(err.response?.data?.message || 'Failed to send email');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <Container maxWidth="md" className="mt-8 animate-fade-in">
      <Paper elevation={6} className="p-6 rounded-xl">
        <Typography variant="h4" className="mb-6 text-primary-500">
          Send Email
        </Typography>

        {error && (
          <Alert severity="error" className="mb-4">
            {error}
          </Alert>
        )}

        {success && (
          <Alert severity="success" className="mb-4">
            {success}
          </Alert>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <TextField
            fullWidth
            label="Sender Email"
            variant="outlined"
            value={sender}
            onChange={(e) => setSender(e.target.value)}
            required
            type="email"
            placeholder="your-email@example.com"
          />

          {/* Recipients */}
          <Box className="flex space-x-2">
            <TextField
              fullWidth
              label="Recipients"
              variant="outlined"
              value={recipients.join(', ')}
              InputProps={{
                readOnly: true,
                endAdornment: (
                  <Tooltip title="Add Recipient">
                    <IconButton 
                      onClick={() => addRecipient(recipients, setRecipients)}
                    >
                      <AddIcon />
                    </IconButton>
                  </Tooltip>
                )
              }}
            />
          </Box>
          <Box className="flex flex-wrap gap-2 mb-2">
            {recipients.map((recipient, index) => (
              <Chip
                key={recipient}
                label={recipient}
                onDelete={() => removeRecipient(index, recipients, setRecipients)}
                color="primary"
                variant="outlined"
              />
            ))}
          </Box>

          {/* CC Recipients */}
          <Box className="flex space-x-2">
            <TextField
              fullWidth
              label="CC Recipients"
              variant="outlined"
              value={ccRecipients.join(', ')}
              InputProps={{
                readOnly: true,
                endAdornment: (
                  <Tooltip title="Add CC Recipient">
                    <IconButton 
                      onClick={() => addRecipient(ccRecipients, setCcRecipients)}
                    >
                      <AddIcon />
                    </IconButton>
                  </Tooltip>
                )
              }}
            />
          </Box>
          <Box className="flex flex-wrap gap-2 mb-2">
            {ccRecipients.map((recipient, index) => (
              <Chip
                key={recipient}
                label={recipient}
                onDelete={() => removeRecipient(index, ccRecipients, setCcRecipients)}
                color="secondary"
                variant="outlined"
              />
            ))}
          </Box>

          {/* BCC Recipients */}
          <Box className="flex space-x-2">
            <TextField
              fullWidth
              label="BCC Recipients"
              variant="outlined"
              value={bccRecipients.join(', ')}
              InputProps={{
                readOnly: true,
                endAdornment: (
                  <Tooltip title="Add BCC Recipient">
                    <IconButton 
                      onClick={() => addRecipient(bccRecipients, setBccRecipients)}
                    >
                      <AddIcon />
                    </IconButton>
                  </Tooltip>
                )
              }}
            />
          </Box>
          <Box className="flex flex-wrap gap-2 mb-2">
            {bccRecipients.map((recipient, index) => (
              <Chip
                key={recipient}
                label={recipient}
                onDelete={() => removeRecipient(index, bccRecipients, setBccRecipients)}
                color="secondary"
                variant="outlined"
              />
            ))}
          </Box>

          <TextField
            fullWidth
            label="Subject"
            variant="outlined"
            value={subject}
            onChange={(e) => setSubject(e.target.value)}
            required
          />

          {/* Body Toggle */}
          <FormControlLabel
            control={
              <Switch
                checked={useHtml}
                onChange={(e) => setUseHtml(e.target.checked)}
              />
            }
            label={useHtml ? "HTML Body" : "Plain Text Body"}
          />

          {useHtml ? (
            <TextField
              fullWidth
              label="HTML Body"
              variant="outlined"
              multiline
              rows={6}
              value={htmlBody}
              onChange={(e) => setHtmlBody(e.target.value)}
              placeholder="Enter HTML content"
            />
          ) : (
            <TextField
              fullWidth
              label="Plain Text Body"
              variant="outlined"
              multiline
              rows={6}
              value={body}
              onChange={(e) => setBody(e.target.value)}
              placeholder="Enter email body"
            />
          )}

          {/* Attachments */}
          <Box className="flex items-center space-x-2">
            <input
              accept=".pdf,.docx,.txt,.jpg,.png"
              style={{ display: 'none' }}
              id="attachment-upload"
              multiple
              type="file"
              onChange={handleFileUpload}
            />
            <label htmlFor="attachment-upload">
              <Button
                variant="contained"
                component="span"
                startIcon={<UploadIcon />}
              >
                Add Attachments
              </Button>
            </label>
            <Typography variant="body2" color="textSecondary">
              Max file size: 50MB, Allowed types: PDF, DOCX, TXT, JPG, PNG
            </Typography>
          </Box>

          {/* Attachment List */}
          <Box className="flex flex-wrap gap-2 mb-4">
            {attachments.map((attachment, index) => (
              <Chip
                key={attachment.name}
                label={attachment.name}
                onDelete={() => removeAttachment(index)}
                color="primary"
                variant="outlined"
              />
            ))}
          </Box>

          {/* SMTP Configuration */}
          <Box className="grid grid-cols-2 gap-4">
            <TextField
              fullWidth
              label="SMTP Host"
              variant="outlined"
              value={smtpConfig.host}
              onChange={(e) => setSmtpConfig({...smtpConfig, host: e.target.value})}
              required
            />
            <TextField
              fullWidth
              label="SMTP Port"
              variant="outlined"
              type="number"
              value={smtpConfig.port}
              onChange={(e) => setSmtpConfig({...smtpConfig, port: parseInt(e.target.value)})}
              required
            />
            <FormControlLabel
              control={
                <Switch
                  checked={smtpConfig.useTls}
                  onChange={(e) => setSmtpConfig({...smtpConfig, useTls: e.target.checked})}
                />
              }
              label="Use TLS"
            />
          </Box>

          {/* Optional SMTP Authentication */}
          <Box className="grid grid-cols-2 gap-4 mt-4">
            <TextField
              fullWidth
              label="SMTP Username (Optional)"
              variant="outlined"
              value={smtpConfig.username}
              onChange={(e) => setSmtpConfig({...smtpConfig, username: e.target.value})}
            />
            <TextField
              fullWidth
              label="SMTP Password (Optional)"
              variant="outlined"
              type="password"
              value={smtpConfig.password}
              onChange={(e) => setSmtpConfig({...smtpConfig, password: e.target.value})}
            />
          </Box>

          <Button
            type="submit"
            variant="contained"
            color="primary"
            fullWidth
            className="mt-4 py-3"
            disabled={isSubmitting}
          >
            {isSubmitting ? 'Sending...' : 'Send Email'}
          </Button>
        </form>
      </Paper>
    </Container>
  );
};

export default EmailSenderPage;
