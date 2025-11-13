import time
from flask import Flask, jsonify, request, g
import os
import sys
import uuid
from datetime import datetime
from custom_logger import CustomLogger, get_logger, clear_logger

# Create Flask app
app = Flask(__name__)


@app.before_request
def before_request():
    """Set up request-specific logger with context"""
    
    # Generate unique request ID
    request_id = str(uuid.uuid4())
    
    # Create logger with request context
    logger = CustomLogger(
        request_id=request_id,
        method=request.method,
        path=request.path,
        remote_addr=request.remote_addr,
        user_agent=request.headers.get('User-Agent', 'unknown'),
        source="flask_app"
    )
    
    # Store request start time for performance logging
    g.start_time = time.time()
    
    # Log request start
    logger.info("Request started", 
                endpoint=request.endpoint,
                args=dict(request.args))


@app.after_request
def after_request(response):
    """Log request completion and cleanup"""
    logger = get_logger()
    if logger:
        execution_time = time.time() - getattr(g, 'start_time', time.time())
        logger.info("Request completed", 
                   status_code=response.status_code,
                   execution_time_seconds=round(execution_time, 3))
    
    # Clear the logger context
    clear_logger()
    return response


@app.route('/')
def home():
    """
    Basic health check endpoint
    """
    logger = get_logger()
    logger.info("Health check endpoint accessed")
    return jsonify({
        "status": "healthy",
        "message": "Flask app is running",
        "timestamp": datetime.utcnow().isoformat(),
        "environment": os.getenv("ENVIRONMENT", "development")
    })


@app.route('/check')
def check_endpoint():
    """
    Main endpoint that logs numbers 1-1000 and various log statements
    Perfect for testing Azure Container Apps logging capabilities
    """
    logger = get_logger()
    start_time = time.time()
    logger.info("=== Starting check endpoint execution ===")
    logger.info("Request received", request_timestamp=datetime.utcnow().isoformat())
    
    try:
        # Log some initial information
        logger.info("Beginning number logging sequence")
        logger.warning("This is a warning log message for testing")
        
        # Log numbers 1 to 1000 (in batches for better performance)
        batch_size = 50
        for i in range(1, 1001):
            if i % batch_size == 0:
                logger.info("Processed batch", numbers_up_to=i)
            
            # Log every 100th number individually for detail
            if i % 100 == 0:
                logger.info("Milestone reached", number=i)
        
        # Additional diverse log statements for testing
        logger.info("Number logging sequence completed successfully")
        logger.error("This is a test ERROR log message (not a real error)")
        logger.warning("This is a test WARNING log message")
        logger.debug("This DEBUG message might not appear depending on log level")
        
        # Log some system information
        logger.info("System information", 
                   python_version=sys.version,
                   working_directory=os.getcwd(),
                   env_vars_count=len(os.environ))
        
        # Performance logging
        execution_time = time.time() - start_time
        logger.info("Endpoint execution completed", execution_time_seconds=round(execution_time, 2))
        
        # Log completion
        logger.info("=== Check endpoint execution completed ===")
        
        return jsonify({
            "status": "success",
            "message": "Successfully logged numbers 1-1000 and additional statements",
            "numbers_logged": 1000,
            "execution_time_seconds": round(execution_time, 2),
            "timestamp": datetime.utcnow().isoformat(),
            "log_levels_used": ["INFO", "WARNING", "ERROR"]
        })
        
    except Exception as e:
        logger.error("Error in check endpoint", error_message=str(e), exc_info=True)
        return jsonify({
            "status": "error",
            "message": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }), 500


@app.route('/logs/test')
def test_logs():
    """
    Additional endpoint to test different log levels and formats
    """
    logger = get_logger()
    logger.info("Testing different log levels")
    
    # Test all log levels
    logger.debug("This is a DEBUG message")
    logger.info("This is an INFO message")
    logger.warning("This is a WARNING message")
    logger.error("This is an ERROR message")
    logger.critical("This is a CRITICAL message")
    
    # Test structured logging (useful for Azure Log Analytics)
    logger.info("Structured log test", 
               custom_field='custom_value',
               user_id=12345,
               action='test_logging')
    
    return jsonify({
        "status": "success",
        "message": "Log level testing completed",
        "timestamp": datetime.utcnow().isoformat()
    })


if __name__ == '__main__':
    # Create startup logger
    startup_logger = CustomLogger(
        source="startup", 
        context="application_initialization"
    )
    
    # Log startup information
    startup_logger.info("=== Flask Application Starting ===")
    startup_logger.info("System information", 
                       python_version=sys.version,
                       flask_app_name=app.name)
    startup_logger.info("Available endpoints", 
                       endpoints=[
                           "GET / - Health check",
                           "GET /check - Main logging endpoint", 
                           "GET /logs/test - Log level testing"
                       ])
    
    # Get configuration from environment
    host = os.getenv('HOST', '0.0.0.0')
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_DEBUG', 'False').lower() == 'true'
    
    startup_logger.info("Server configuration",
                       host=host,
                       port=port,
                       debug_mode=debug)
    startup_logger.info("=== Application Ready ===")
    
    # Start the Flask application
    app.run(host=host, port=port, debug=debug)