import logging
import smtplib
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
from typing import List, Optional, Dict, Any
import os
from email_validator import validate_email, EmailNotValidError

class EmailSender:
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize EmailSender with SMTP configuration
        
        :param config: Dictionary containing SMTP configuration
        """
        self.smtp_host = config.get('SMTP_HOST', 'localhost')
        self.smtp_port = config.get('SMTP_PORT', 587)
        self.smtp_username = config.get('SMTP_USERNAME')
        self.smtp_password = config.get('SMTP_PASSWORD')
        self.use_tls = config.get('SMTP_USE_TLS', True)
        
        # Logging setup
        self.logger = logging.getLogger('email_sender')
        self.logger.setLevel(logging.INFO)
        
        # File handler for logging
        log_dir = '/var/log/smtp-checker'
        os.makedirs(log_dir, exist_ok=True)
        file_handler = logging.FileHandler(os.path.join(log_dir, 'email_send.log'))
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        ))
        self.logger.addHandler(file_handler)

    @staticmethod
    def validate_email_address(email: str) -> bool:
        """
        Validate email address format
        
        :param email: Email address to validate
        :return: Boolean indicating email validity
        """
        try:
            validate_email(email)
            return True
        except EmailNotValidError:
            return False

    def _validate_attachments(self, attachments: Optional[List[str]] = None) -> bool:
        """
        Validate file attachments
        
        :param attachments: List of file paths to attach
        :return: Boolean indicating attachment validity
        """
        if not attachments:
            return True
        
        max_attachment_size = int(os.getenv('MAX_ATTACHMENT_SIZE_MB', 50)) * 1024 * 1024  # 50MB default
        allowed_types = os.getenv('ALLOWED_FILE_TYPES', '.pdf,.docx,.txt,.jpg,.png').split(',')
        
        for attachment in attachments:
            # Check file size
            if os.path.getsize(attachment) > max_attachment_size:
                self.logger.warning(f"Attachment {attachment} exceeds max size")
                return False
            
            # Check file type
            file_ext = os.path.splitext(attachment)[1]
            if file_ext not in allowed_types:
                self.logger.warning(f"File type {file_ext} not allowed")
                return False
        
        return True

    def send_email(
        self, 
        sender: str, 
        recipients: List[str], 
        subject: str, 
        body: str, 
        cc: Optional[List[str]] = None, 
        bcc: Optional[List[str]] = None, 
        html_body: Optional[str] = None,
        attachments: Optional[List[str]] = None,
        headers: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Send an email with comprehensive validation and logging
        
        :return: Dictionary with send status and details
        """
        # Validate sender and recipients
        if not self.validate_email_address(sender):
            self.logger.error(f"Invalid sender email: {sender}")
            return {"status": "error", "message": "Invalid sender email"}
        
        invalid_recipients = [r for r in recipients if not self.validate_email_address(r)]
        if invalid_recipients:
            self.logger.error(f"Invalid recipient emails: {invalid_recipients}")
            return {"status": "error", "message": f"Invalid recipient emails: {invalid_recipients}"}
        
        # Validate attachments
        if attachments and not self._validate_attachments(attachments):
            return {"status": "error", "message": "Invalid attachments"}
        
        try:
            # Create message
            msg = MIMEMultipart()
            msg['From'] = sender
            msg['To'] = ', '.join(recipients)
            msg['Subject'] = subject
            
            # Add optional headers
            if headers:
                for key, value in headers.items():
                    msg[key] = value
            
            # Add CC and BCC
            if cc:
                msg['Cc'] = ', '.join(cc)
                recipients.extend(cc)
            if bcc:
                msg['Bcc'] = ', '.join(bcc)
                recipients.extend(bcc)
            
            # Add body
            if html_body:
                msg.attach(MIMEText(html_body, 'html'))
            else:
                msg.attach(MIMEText(body, 'plain'))
            
            # Add attachments
            if attachments:
                for attachment in attachments:
                    with open(attachment, 'rb') as file:
                        part = MIMEApplication(file.read(), Name=os.path.basename(attachment))
                        part['Content-Disposition'] = f'attachment; filename="{os.path.basename(attachment)}"'
                        msg.attach(part)
            
            # Create secure connection
            context = ssl.create_default_context()
            
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                if self.use_tls:
                    server.starttls(context=context)
                
                if self.smtp_username and self.smtp_password:
                    server.login(self.smtp_username, self.smtp_password)
                
                server.sendmail(sender, recipients, msg.as_string())
            
            self.logger.info(f"Email sent successfully to {recipients}")
            return {
                "status": "success", 
                "message": "Email sent successfully",
                "recipients": recipients
            }
        
        except Exception as e:
            self.logger.error(f"Email sending failed: {str(e)}")
            return {"status": "error", "message": str(e)}

# Example usage and configuration loading
def load_email_config():
    """
    Load email configuration from environment variables
    """
    return {
        'SMTP_HOST': os.getenv('SMTP_HOST', 'localhost'),
        'SMTP_PORT': int(os.getenv('SMTP_PORT', 587)),
        'SMTP_USERNAME': os.getenv('SMTP_USERNAME'),
        'SMTP_PASSWORD': os.getenv('SMTP_PASSWORD'),
        'SMTP_USE_TLS': os.getenv('SMTP_USE_TLS', 'true').lower() == 'true'
    }
