"""
Core Validator Module
Validates records using Great Expectations and handles notifications
"""
from app.gx.validator import validate_record as ge_validate_record
from app.gx.notifications import notify
from app.utils.logger import get_logger
from app.utils.config_loader import load_config
from typing import Dict, Any

logger = get_logger()
config = load_config()


def validate_record(data: Dict[str, Any], config_override: Dict[str, Any] = None) -> Dict[str, Any]:
    """
    Validate a single record using Great Expectations.
    
    Args:
        data: Dictionary representing a single record to validate
        config_override: Optional config override (uses default if not provided)
        
    Returns:
        Dictionary containing validation results
    """
    try:
        # Use provided config or default
        cfg = config_override if config_override else config
        
        # Validate using Great Expectations
        validation_results = ge_validate_record(data)
        
        # Extract suite name from config
        suite_name = cfg.get("gx", {}).get("suite_name", "lumino_asset_suite")
        
        logger.info(
            f"Validation complete for record (project_id: {data.get('project_id', 'unknown')}). "
            f"Success: {validation_results.get('success', False)}, "
            f"Failed expectations: {len(validation_results.get('failed_expectations', []))}"
        )
        
        # Send notifications if validation failed
        if not validation_results.get("success", False):
            try:
                notify(validation_results, cfg)
            except Exception as e:
                logger.error(f"Error sending notification: {str(e)}")
        
        return validation_results
        
    except Exception as e:
        logger.error(f"Error validating record: {str(e)}", exc_info=True)
        return {
            "success": False,
            "error": str(e),
            "failed_expectations": [],
            "passed_expectations": []
        }
