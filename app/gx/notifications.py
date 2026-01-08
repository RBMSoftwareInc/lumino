"""
Notification Module for Great Expectations Validation Results
Sends notifications via Slack, Email, etc. when validations fail
"""
from app.utils.logger import get_logger
from app.utils.config_loader import load_config
from typing import Dict, Any, List
import json

logger = get_logger()
config = load_config()


def format_validation_summary(results: Dict[str, Any]) -> str:
    """Format validation results into a human-readable summary"""
    success = results.get("success", False)
    failed_count = len(results.get("failed_expectations", []))
    passed_count = len(results.get("passed_expectations", []))
    total = failed_count + passed_count
    
    summary = f"Validation {'✅ PASSED' if success else '❌ FAILED'}\n"
    summary += f"Total Expectations: {total}\n"
    summary += f"Passed: {passed_count}\n"
    summary += f"Failed: {failed_count}\n\n"
    
    if failed_count > 0:
        summary += "Failed Expectations:\n"
        for exp in results.get("failed_expectations", [])[:5]:  # Show first 5
            exp_type = exp.get("expectation_type", "unknown")
            kwargs = exp.get("kwargs", {})
            column = kwargs.get("column", "unknown")
            summary += f"  - {exp_type} on column '{column}'\n"
    
    return summary


def send_slack_notification(message: str, webhook_url: str = None):
    """Send notification to Slack"""
    try:
        from slack_sdk import WebClient
        from slack_sdk.webhook import WebhookClient
        
        # Use webhook if provided, otherwise use client
        if webhook_url:
            webhook = WebhookClient(webhook_url)
            response = webhook.send(text=message)
            logger.info("Slack notification sent via webhook")
            return response
        else:
            # Would need SLACK_BOT_TOKEN for this
            logger.warning("Slack webhook URL not configured")
            return None
    except ImportError:
        logger.warning("slack_sdk not installed, skipping Slack notification")
    except Exception as e:
        logger.error(f"Error sending Slack notification: {str(e)}")


def send_email_notification(subject: str, message: str, recipients: List[str], 
                           smtp_config: Dict[str, Any] = None):
    """Send notification via email"""
    try:
        import smtplib
        from email.mime.text import MIMEText
        from email.mime.multipart import MIMEMultipart
        
        if not smtp_config:
            logger.warning("SMTP configuration not provided")
            return
        
        msg = MIMEMultipart()
        msg['From'] = smtp_config.get("from_email", "lumino@example.com")
        msg['To'] = ", ".join(recipients)
        msg['Subject'] = subject
        
        msg.attach(MIMEText(message, 'plain'))
        
        server = smtplib.SMTP(smtp_config.get("host", "localhost"), 
                            smtp_config.get("port", 587))
        server.starttls()
        if smtp_config.get("username") and smtp_config.get("password"):
            server.login(smtp_config["username"], smtp_config["password"])
        server.send_message(msg)
        server.quit()
        
        logger.info(f"Email notification sent to {recipients}")
    except Exception as e:
        logger.error(f"Error sending email notification: {str(e)}")


def notify(results: Dict[str, Any], config_override: Dict[str, Any] = None):
    """
    Send notifications based on validation results
    
    Args:
        results: Validation results dictionary from GE
        config_override: Optional config override
    """
    cfg = config_override if config_override else config
    gx_config = cfg.get("gx", {})
    notify_config = gx_config.get("notify", {})
    
    # Only notify on failures (can be changed)
    if results.get("success", False) and not notify_config.get("notify_on_success", False):
        return
    
    message = format_validation_summary(results)
    subject = "Lumino Validation " + ("Passed" if results.get("success") else "Failed")
    
    # Slack notification
    if notify_config.get("slack", False):
        slack_webhook = notify_config.get("slack_webhook_url")
        if slack_webhook:
            send_slack_notification(message, slack_webhook)
        else:
            logger.info("Slack notification configured but webhook URL not provided")
    
    # Email notification
    if notify_config.get("email", False):
        email_config = notify_config.get("email_config", {})
        recipients = notify_config.get("email_recipients", [])
        if recipients:
            send_email_notification(subject, message, recipients, email_config)
        else:
            logger.info("Email notification configured but recipients not provided")
    
    # Log notification
    logger.info(f"Validation notification processed. Success: {results.get('success')}")
