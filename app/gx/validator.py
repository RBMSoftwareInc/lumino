"""
Great Expectations Validator Module
Properly implements GE v3 API for data validation
"""
import great_expectations as gx
from great_expectations.core import ExpectationSuite
from great_expectations.core.batch import RuntimeBatchRequest
import pandas as pd
from pathlib import Path
from typing import Dict, List, Any, Optional
from app.utils.logger import get_logger
from app.utils.config_loader import load_config
import os

config = load_config()
logger = get_logger(config.get("logging", {}))

# Initialize GE context (file-based, local)
def get_gx_context():
    """Initialize or get existing Great Expectations context"""
    context_root_dir = Path("great_expectations")
    project_root = context_root_dir.parent
    
    try:
        # Try to load existing context
        if context_root_dir.exists():
            context = gx.get_context(context_root_dir=str(context_root_dir))
            logger.info("Loaded existing GE context")
            return context
        else:
            # Create new context
            logger.info("Creating new GE context")
            context = gx.get_context(project_root_dir=str(project_root))
            return context
    except Exception as e:
        logger.warning(f"Error loading GE context, creating new one: {e}")
        try:
            # Try to initialize a new context
            context = gx.get_context(project_root_dir=str(project_root))
            return context
        except Exception as e2:
            logger.error(f"Failed to create GE context: {e2}")
            # Fallback: create minimal context
            raise RuntimeError(f"Could not initialize Great Expectations context: {e2}")


def create_or_get_datasource(context, datasource_name: str = "pandas_datasource"):
    """Create or get a pandas datasource for runtime validation"""
    try:
        datasource = context.get_datasource(datasource_name)
        return datasource
    except Exception:
        # Create new datasource
        datasource = context.sources.add_pandas(datasource_name)
        logger.info(f"Created datasource: {datasource_name}")
        return datasource


def create_or_get_expectation_suite(context, suite_name: str) -> ExpectationSuite:
    """Create or get an expectation suite"""
    try:
        suite = context.get_expectation_suite(suite_name)
        return suite
    except Exception:
        # Create new suite
        suite = context.add_expectation_suite(suite_name)
        logger.info(f"Created expectation suite: {suite_name}")
        return suite


def _add_expectation_to_suite(suite: ExpectationSuite, expectation_type: str, kwargs: Dict[str, Any]):
    """Helper function to add expectation to suite - handles different GE versions"""
    try:
        # Try to import ExpectationConfiguration
        try:
            from great_expectations.core.expectation_configuration import ExpectationConfiguration
            suite.add_expectation(ExpectationConfiguration(expectation_type=expectation_type, kwargs=kwargs))
            return
        except ImportError:
            try:
                from great_expectations.expectations.expectation_configuration import ExpectationConfiguration
                suite.add_expectation(ExpectationConfiguration(expectation_type=expectation_type, kwargs=kwargs))
                return
            except ImportError:
                pass
        
        # Fallback: try using gx.ExpectationConfiguration
        try:
            ExpectationConfiguration = getattr(gx, 'ExpectationConfiguration', None)
            if ExpectationConfiguration:
                suite.add_expectation(ExpectationConfiguration(expectation_type=expectation_type, kwargs=kwargs))
                return
        except:
            pass
        
        # Ultimate fallback: use add_expectation with dict-like object
        # Create a simple object that behaves like ExpectationConfiguration
        class ExpectationConfig:
            def __init__(self, expectation_type, kwargs):
                self.expectation_type = expectation_type
                self.kwargs = kwargs
        
        suite.add_expectation(ExpectationConfig(expectation_type, kwargs))
        
    except Exception as e:
        logger.warning(f"Error adding expectation using standard method: {e}, trying alternative")
        # Last resort: try adding directly as dict if suite supports it
        try:
            suite.add_expectation_configuration(expectation_type=expectation_type, **kwargs)
        except:
            logger.error(f"Failed to add expectation {expectation_type}: {e}")
            raise


def build_default_expectations(suite: ExpectationSuite):
    """Add default expectations to a suite if they don't exist"""
    existing_expectations = {exp.expectation_type for exp in suite.expectations}
    
    # Add expectations only if they don't already exist
    expectations_to_add = [
        {
            "expectation_type": "expect_column_values_to_not_be_null",
            "kwargs": {"column": "PRODUCT_ID"}
        },
        {
            "expectation_type": "expect_column_values_to_be_unique",
            "kwargs": {"column": "PRODUCT_ID"}
        },
        {
            "expectation_type": "expect_column_values_to_be_in_set",
            "kwargs": {"column": "ASSET_TYPE", "value_set": ["image", "video", "pdf", "document"]}
        },
        {
            "expectation_type": "expect_column_values_to_match_regex",
            "kwargs": {"column": "ASSET_NAME", "regex": r"^[A-Za-z0-9_\-\\.]+$"}
        },
        {
            "expectation_type": "expect_column_values_to_be_between",
            "kwargs": {"column": "FILE_SIZE_MB", "min_value": 0.1, "max_value": 500}
        },
        {
            "expectation_type": "expect_column_values_to_be_in_set",
            "kwargs": {"column": "STATUS", "value_set": ["active", "pending", "archived"]}
        },
        {
            "expectation_type": "expect_column_values_to_not_be_null",
            "kwargs": {"column": "PROJECT_ID"}
        },
    ]
    
    for exp_config in expectations_to_add:
        exp_type = exp_config["expectation_type"]
        # Check if this expectation already exists for this column
        column = exp_config["kwargs"].get("column")
        if column:
            column_expectations = [e for e in suite.expectations 
                                 if e.expectation_type == exp_type and 
                                 e.kwargs.get("column") == column]
            if column_expectations:
                continue
        
        _add_expectation_to_suite(suite, exp_type, exp_config["kwargs"])
    
    return suite


def add_expectation_to_suite(suite_name: str, expectation_type: str, column: str, **kwargs):
    """Dynamically add an expectation to a suite"""
    context = get_gx_context()
    suite = create_or_get_expectation_suite(context, suite_name)
    
    kwargs["column"] = column
    _add_expectation_to_suite(suite, expectation_type, kwargs)
    
    context.save_expectation_suite(suite)
    logger.info(f"Added expectation {expectation_type} for column {column} to suite {suite_name}")
    return suite


def validate_dataframe(df: pd.DataFrame, suite_name: Optional[str] = None) -> Dict[str, Any]:
    """
    Validate a pandas DataFrame using Great Expectations
    
    Args:
        df: DataFrame to validate
        suite_name: Name of the expectation suite to use
        
    Returns:
        Dictionary containing validation results
    """
    if suite_name is None:
        suite_name = config.get("gx", {}).get("suite_name", "lumino_asset_suite")
    
    try:
        context = get_gx_context()
        
        # Create or get datasource
        datasource = create_or_get_datasource(context)
        
        # Create or get expectation suite
        suite = create_or_get_expectation_suite(context, suite_name)
        
        # Add default expectations if suite is new
        if len(suite.expectations) == 0:
            suite = build_default_expectations(suite)
            context.save_expectation_suite(suite)
        
        # Create batch request
        batch_request = RuntimeBatchRequest(
            datasource_name=datasource.name,
            data_asset_name="runtime_data_asset",
            runtime_parameters={"batch_data": df},
            batch_identifiers={"run_id": f"run_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}"}
        )
        
        # Get validator and run validation
        validator = context.get_validator(
            batch_request=batch_request,
            expectation_suite_name=suite_name
        )
        
        # Run validation
        checkpoint_result = validator.validate()
        
        # Extract results
        results = {
            "success": checkpoint_result.success,
            "statistics": checkpoint_result.statistics,
            "results": [],
            "failed_expectations": [],
            "passed_expectations": []
        }
        
        # Process results
        for result in checkpoint_result.results:
            exp_result = {
                "expectation_type": result.expectation_config.expectation_type,
                "kwargs": result.expectation_config.kwargs,
                "success": result.success,
                "result": result.result if hasattr(result, 'result') else {}
            }
            
            results["results"].append(exp_result)
            if result.success:
                results["passed_expectations"].append(exp_result)
            else:
                results["failed_expectations"].append(exp_result)
        
        logger.info(f"Validation complete. Success: {checkpoint_result.success}, "
                   f"Passed: {len(results['passed_expectations'])}, "
                   f"Failed: {len(results['failed_expectations'])}")
        
        return results
        
    except Exception as e:
        logger.error(f"Error during validation: {str(e)}", exc_info=True)
        raise


def validate_record(data: Dict[str, Any], suite_name: Optional[str] = None) -> Dict[str, Any]:
    """
    Validate a single record by converting it to a DataFrame
    
    Args:
        data: Dictionary representing a single record
        suite_name: Name of the expectation suite to use
        
    Returns:
        Dictionary containing validation results
    """
    df = pd.DataFrame([data])
    return validate_dataframe(df, suite_name)


def get_expectation_suite_info(suite_name: Optional[str] = None) -> Dict[str, Any]:
    """Get information about an expectation suite"""
    if suite_name is None:
        suite_name = config.get("gx", {}).get("suite_name", "lumino_asset_suite")
    
    try:
        context = get_gx_context()
        suite = context.get_expectation_suite(suite_name)
        
        return {
            "suite_name": suite_name,
            "expectation_count": len(suite.expectations),
            "expectations": [
                {
                    "expectation_type": exp.expectation_type,
                    "kwargs": exp.kwargs
                }
                for exp in suite.expectations
            ]
        }
    except Exception as e:
        logger.error(f"Error getting suite info: {str(e)}")
        return {
            "suite_name": suite_name,
            "expectation_count": 0,
            "expectations": [],
            "error": str(e)
        }
