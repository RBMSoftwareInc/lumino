"""
FastAPI Main Application
Provides REST API endpoints for validation, stats, and CDC monitoring
"""
from fastapi import FastAPI, Request, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import pandas as pd
import json
from datetime import datetime, timedelta

from app.gx.validator import validate_dataframe, add_expectation_to_suite, get_expectation_suite_info
from app.core.validator import validate_record
from app.utils.config_loader import load_config
from app.utils.logger import get_logger
from app.api.cdc_connectors import router as cdc_connectors_router
from app.api.cdc_test import router as cdc_test_router

app = FastAPI(title="Lumino Validation API", version="1.0.0")
config = load_config()
logger = get_logger(config.get("logging", {}))

# Include CDC routers
app.include_router(cdc_connectors_router)
app.include_router(cdc_test_router)

# In-memory store for demo (replace with database in production)
validation_store = []
notification_log = []

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict to your domains
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============= Request Models =============
class ValidationRequest(BaseModel):
    project_id: str
    asset_type: Optional[str] = None
    records: List[Dict[str, Any]]


class ExpectationRequest(BaseModel):
    column: str
    type: str
    parameters: Optional[Dict[str, Any]] = None


# ============= Validation Endpoints =============
@app.post("/validate")
async def validate_endpoint(
    project_id: str = Form(...),
    asset_type: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None)
):
    """Validate data from file upload or JSON body"""
    try:
        # Handle file upload
        if file:
            if file.filename.endswith('.csv'):
                df = pd.read_csv(file.file)
            elif file.filename.endswith('.json'):
                df = pd.read_json(file.file)
            elif file.filename.endswith(('.xlsx', '.xls')):
                df = pd.read_excel(file.file)
            else:
                raise HTTPException(status_code=400, detail="Unsupported file format")
        else:
            raise HTTPException(status_code=400, detail="No file or records provided")
        
        # Validate using Great Expectations
        results = validate_dataframe(df)
        
        # Store validation result
        summary = {
            "project_id": project_id,
            "asset_type": asset_type,
            "status": "Pass" if results.get("success") else "Fail",
            "timestamp": datetime.now().isoformat(),
            "failed_expectations": len(results.get("failed_expectations", [])),
            "total_expectations": len(results.get("results", [])),
            "results": results
        }
        validation_store.append(summary)
        
        logger.info(f"Validation completed for project {project_id}: {summary['status']}")
        
        return {
            "success": results.get("success"),
            "project_id": project_id,
            "status": summary["status"],
            "timestamp": summary["timestamp"],
            "failed_expectations": summary["failed_expectations"],
            "total_expectations": summary["total_expectations"],
            "failed_rules": [
                f"{exp.get('expectation_type')} on {exp.get('kwargs', {}).get('column', 'unknown')}"
                for exp in results.get("failed_expectations", [])[:5]
            ]
        }
        
    except Exception as e:
        logger.error(f"Validation error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/validate/json")
async def validate_json(req: ValidationRequest):
    """Validate data from JSON body"""
    try:
        df = pd.DataFrame(req.records)
        results = validate_dataframe(df)
        
        summary = {
            "project_id": req.project_id,
            "asset_type": req.asset_type,
            "status": "Pass" if results.get("success") else "Fail",
            "timestamp": datetime.now().isoformat(),
            "failed_expectations": len(results.get("failed_expectations", [])),
            "total_expectations": len(results.get("results", [])),
            "results": results
        }
        validation_store.append(summary)
        
        return {
            "success": results.get("success"),
            "project_id": req.project_id,
            "status": summary["status"],
            "timestamp": summary["timestamp"],
            "failed_expectations": summary["failed_expectations"],
            "total_expectations": summary["total_expectations"]
        }
    except Exception as e:
        logger.error(f"Validation error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/validations")
def get_validations(limit: int = 10):
    """Get recent validation results"""
    return validation_store[-limit:]


@app.get("/validation/{project_id}")
def get_validation_detail(project_id: str):
    """Get validation details for a specific project"""
    for v in reversed(validation_store):
        if v["project_id"] == project_id:
            # Return detailed results
            results = v.get("results", {})
            return {
                "project_id": v["project_id"],
                "status": v["status"],
                "timestamp": v["timestamp"],
                "success": results.get("success"),
                "failed_expectations": results.get("failed_expectations", []),
                "passed_expectations": results.get("passed_expectations", []),
                "all_results": results.get("results", [])
            }
    raise HTTPException(status_code=404, detail="Validation not found")


@app.get("/stats")
def get_stats():
    """Get validation statistics"""
    if not validation_store:
        return {
            "total": 0,
            "pass_rate": 0,
            "failures": 0,
            "passed": 0
        }
    
    df = pd.DataFrame(validation_store)
    total = len(df)
    passed = (df["status"] == "Pass").sum()
    failed = total - passed
    pass_rate = (passed / total * 100) if total > 0 else 0
    
    return {
        "total": int(total),
        "passed": int(passed),
        "failures": int(failed),
        "pass_rate": round(pass_rate, 2)
    }


# ============= Expectation Management Endpoints =============
@app.post("/expectation")
async def add_expectation(req: ExpectationRequest):
    """Add a new expectation to the suite"""
    try:
        suite_name = config.get("gx", {}).get("suite_name", "lumino_asset_suite")
        
        # Convert parameters from dict or JSON string
        params = req.parameters if req.parameters else {}
        if isinstance(params, str):
            params = json.loads(params)
        
        suite = add_expectation_to_suite(
            suite_name=suite_name,
            expectation_type=req.type,
            column=req.column,
            **params
        )
        
        logger.info(f"Added expectation {req.type} for column {req.column}")
        
        return {
            "status": "added",
            "expectation_type": req.type,
            "column": req.column,
            "parameters": params
        }
    except Exception as e:
        logger.error(f"Error adding expectation: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/expectations")
def get_expectations():
    """Get all expectations in the suite"""
    try:
        suite_info = get_expectation_suite_info()
        return suite_info
    except Exception as e:
        logger.error(f"Error getting expectations: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============= Notification Endpoints =============
@app.get("/notifications")
def get_notifications(limit: int = 10):
    """Get recent notifications"""
    return notification_log[-limit:]


# ============= CDC Monitoring Endpoints (Mock Data) =============
cdc_topics = [
    {"topic": "product_changes", "consumer_group": "cdc-consumer-1", "sink_routing": "Active", "status": "Active"},
    {"topic": "inventory_updates", "consumer_group": "cdc-consumer-2", "sink_routing": "Active", "status": "Active"},
    {"topic": "pricing_events", "consumer_group": "cdc-consumer-3", "sink_routing": "Inactive", "status": "Warning"},
]

cdc_last_scan = {
    "product_changes": datetime.now().isoformat(),
    "inventory_updates": (datetime.now() - timedelta(seconds=300)).isoformat(),
    "pricing_events": (datetime.now() - timedelta(seconds=3600)).isoformat(),
}

cdc_message_volume = {
    "product_changes": {"5min": 1245, "1hour": 14230, "24hour": 287400},
    "inventory_updates": {"5min": 890, "1hour": 10200, "24hour": 198600},
    "pricing_events": {"5min": 23, "1hour": 145, "24hour": 2340},
}

cdc_operations = [
    {"timestamp": datetime.now().isoformat(), "CREATE": 120, "UPDATE": 450, "DELETE": 30},
    {"timestamp": (datetime.now() - timedelta(seconds=3600)).isoformat(), "CREATE": 135, "UPDATE": 480, "DELETE": 25},
]

cdc_errors = [
    {"timestamp": datetime.now().isoformat(), "topic": "pricing_events", "error_type": "Connection Timeout", "message": "Failed to connect to Kafka broker"},
]

cdc_consumer_lag = [
    {"topic": "product_changes", "partition": 0, "lag": 12, "status": "Healthy"},
    {"topic": "product_changes", "partition": 1, "lag": 245, "status": "Warning"},
    {"topic": "inventory_updates", "partition": 0, "lag": 5, "status": "Healthy"},
]


@app.get("/cdc/topics")
def get_cdc_topics():
    return cdc_topics


@app.get("/cdc/last-scan")
def get_cdc_last_scan():
    return [{"topic": k, "last_message": v} for k, v in cdc_last_scan.items()]


@app.get("/cdc/message-volume")
def get_cdc_message_volume():
    return cdc_message_volume


@app.get("/cdc/operations")
def get_cdc_operations():
    return cdc_operations


@app.get("/cdc/errors")
def get_cdc_errors():
    return cdc_errors


@app.get("/cdc/consumer-lag")
def get_cdc_consumer_lag():
    return cdc_consumer_lag


@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "lumino-api"}
