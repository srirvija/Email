import React, { useState, useCallback } from 'react';
import { 
  Container, 
  Typography, 
  Paper, 
  Button, 
  Box,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Chip,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Alert
} from '@mui/material';
import { 
  CloudUpload as UploadIcon, 
  Visibility as ViewIcon,
  PictureAsPdf as PdfIcon,
  Image as ImageIcon,
  Description as DocIcon,
  InsertDriveFile as FileIcon
} from '@mui/icons-material';
import { useDropzone } from 'react-dropzone';
import axios from 'axios';

interface FileReputationResult {
  filename: string;
  file_hash: string;
  file_size: number;
  checked_at: string;
  overall_verdict: 'clean' | 'suspicious' | 'malicious';
  results: {
    virustotal?: any;
    cisco_talos?: any;
    metadefender?: any;
    kaspersky_tip?: any;
  };
}

const FileReputationPage: React.FC = () => {
  const [files, setFiles] = useState<File[]>([]);
  const [reputationResults, setReputationResults] = useState<FileReputationResult[]>([]);
  const [selectedResult, setSelectedResult] = useState<FileReputationResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const onDrop = useCallback((acceptedFiles: File[]) => {
    const validFiles = acceptedFiles.filter(file => {
      const maxSize = 100 * 1024 * 1024; // 100MB
      const allowedTypes = [
        '.pdf', '.docx', '.txt', '.jpg', '.png', 
        'application/pdf', 'application/msword', 
        'text/plain', 'image/jpeg', 'image/png'
      ];
      
      return (
        file.size <= maxSize && 
        allowedTypes.some(type => 
          file.type.includes(type) || 
          file.name.endsWith(type.replace('.', ''))
        )
      );
    });

    setFiles(prevFiles => [...prevFiles, ...validFiles]);
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    multiple: true,
    accept: {
      'application/pdf': ['.pdf'],
      'application/msword': ['.docx'],
      'text/plain': ['.txt'],
      'image/jpeg': ['.jpg', '.jpeg'],
      'image/png': ['.png']
    }
  });

  const checkFileReputation = async () => {
    if (files.length === 0) {
      setError('Please upload files to check');
      return;
    }

    setError(null);
    const formData = new FormData();
    files.forEach(file => {
      formData.append('files', file);
    });

    try {
      const response = await axios.post('/api/file-reputation/check', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });

      setReputationResults(response.data);
      setFiles([]); // Clear files after successful upload
    } catch (err) {
      setError(err.response?.data?.message || 'Failed to check file reputation');
    }
  };

  const getFileIcon = (filename: string) => {
    const ext = filename.split('.').pop()?.toLowerCase();
    switch (ext) {
      case 'pdf': return <PdfIcon />;
      case 'jpg':
      case 'jpeg':
      case 'png': return <ImageIcon />;
      case 'docx': return <DocIcon />;
      default: return <FileIcon />;
    }
  };

  const getVerdictColor = (verdict: string) => {
    switch (verdict) {
      case 'malicious': return 'error';
      case 'suspicious': return 'warning';
      default: return 'success';
    }
  };

  return (
    <Container maxWidth="xl" className="mt-8 animate-fade-in">
      <Paper elevation={6} className="p-6 rounded-xl">
        <Typography variant="h4" className="mb-6 text-primary-500">
          File Reputation Check
        </Typography>

        {error && (
          <Alert severity="error" className="mb-4">
            {error}
          </Alert>
        )}

        {/* File Upload Dropzone */}
        <Paper 
          variant="outlined" 
          {...getRootProps()} 
          className={`p-8 text-center border-2 border-dashed mb-6 cursor-pointer transition-all ${
            isDragActive ? 'border-primary-500 bg-primary-50' : 'border-gray-300'
          }`}
        >
          <input {...getInputProps()} />
          <UploadIcon className="text-6xl text-primary-500 mb-4" />
          <Typography variant="h6">
            {isDragActive 
              ? 'Drop files here' 
              : 'Drag and drop files or click to select'}
          </Typography>
          <Typography variant="body2" color="textSecondary">
            Max file size: 100MB. Supported types: PDF, DOCX, TXT, JPG, PNG
          </Typography>
        </Paper>

        {/* Selected Files */}
        {files.length > 0 && (
          <Box className="mb-6">
            <Typography variant="subtitle1" className="mb-2">
              Selected Files:
            </Typography>
            <Box className="flex flex-wrap gap-2">
              {files.map((file, index) => (
                <Chip
                  key={index}
                  icon={getFileIcon(file.name)}
                  label={`${file.name} (${(file.size / 1024).toFixed(2)} KB)`}
                  onDelete={() => {
                    const newFiles = [...files];
                    newFiles.splice(index, 1);
                    setFiles(newFiles);
                  }}
                  color="primary"
                  variant="outlined"
                />
              ))}
            </Box>
            <Button 
              variant="contained" 
              color="primary" 
              className="mt-4"
              onClick={checkFileReputation}
            >
              Check Reputation
            </Button>
          </Box>
        )}

        {/* Reputation Results */}
        {reputationResults.length > 0 && (
          <TableContainer>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell>Filename</TableCell>
                  <TableCell>File Hash</TableCell>
                  <TableCell>File Size</TableCell>
                  <TableCell>Checked At</TableCell>
                  <TableCell>Overall Verdict</TableCell>
                  <TableCell>Actions</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {reputationResults.map((result) => (
                  <TableRow key={result.file_hash}>
                    <TableCell>{result.filename}</TableCell>
                    <TableCell>{result.file_hash}</TableCell>
                    <TableCell>{(result.file_size / 1024).toFixed(2)} KB</TableCell>
                    <TableCell>{new Date(result.checked_at).toLocaleString()}</TableCell>
                    <TableCell>
                      <Chip
                        label={result.overall_verdict}
                        color={getVerdictColor(result.overall_verdict)}
                        variant="outlined"
                      />
                    </TableCell>
                    <TableCell>
                      <Button
                        size="small"
                        variant="outlined"
                        startIcon={<ViewIcon />}
                        onClick={() => setSelectedResult(result)}
                      >
                        Details
                      </Button>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        )}
      </Paper>

      {/* Reputation Details Dialog */}
      <Dialog 
        open={!!selectedResult} 
        onClose={() => setSelectedResult(null)}
        maxWidth="md"
        fullWidth
      >
        {selectedResult && (
          <>
            <DialogTitle>File Reputation Details</DialogTitle>
            <DialogContent>
              <Box className="space-y-4">
                <Typography variant="subtitle1">
                  <strong>Filename:</strong> {selectedResult.filename}
                </Typography>
                <Typography variant="subtitle1">
                  <strong>File Hash:</strong> {selectedResult.file_hash}
                </Typography>
                <Typography variant="subtitle1">
                  <strong>File Size:</strong> {(selectedResult.file_size / 1024).toFixed(2)} KB
                </Typography>
                <Typography variant="subtitle1">
                  <strong>Checked At:</strong> {new Date(selectedResult.checked_at).toLocaleString()}
                </Typography>
                <Typography variant="subtitle1">
                  <strong>Overall Verdict:</strong> 
                  <Chip
                    label={selectedResult.overall_verdict}
                    color={getVerdictColor(selectedResult.overall_verdict)}
                    variant="outlined"
                    className="ml-2"
                  />
                </Typography>

                {/* Detailed Reputation Results */}
                <Box>
                  <Typography variant="h6" className="mb-2">Reputation Service Results</Typography>
                  {Object.entries(selectedResult.results).map(([service, result]) => (
                    <Paper key={service} variant="outlined" className="p-4 mb-4">
                      <Typography variant="subtitle1" className="capitalize">
                        {service.replace('_', ' ')}
                      </Typography>
                      <Typography variant="body2">
                        <strong>Verdict:</strong> {result.verdict}
                      </Typography>
                      <Typography variant="body2">
                        <strong>Details:</strong> {JSON.stringify(result.details, null, 2)}
                      </Typography>
                    </Paper>
                  ))}
                </Box>
              </Box>
            </DialogContent>
            <DialogActions>
              <Button onClick={() => setSelectedResult(null)}>Close</Button>
            </DialogActions>
          </>
        )}
      </Dialog>
    </Container>
  );
};

export default FileReputationPage;
