from datetime import datetime
import os


LOG_FILE = "logs/audit.log"

if "AWS_LAMBDA_FUNCTION_NAME" in os.environ or os.environ.get("APP_ENV") == "production":
    LOG_FILE = "/tmp/audit.log"



def log_action(
    action,
    result,
    human_decision=None,
    final_outcome=None
):


    timestamp = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )


    log_entry = f"""
=================================================

Timestamp:
{timestamp}


Tool:
{action.tool}


Parameters:
{action.parameters}


Policy Decision:
{result.outcome}


Matched Rule:
{result.matched_rule}


Human Decision:
{human_decision}


Final Outcome:
{final_outcome}


=================================================

"""


    os.makedirs(
        "logs",
        exist_ok=True
    )


    with open(LOG_FILE, "a") as file:

        file.write(log_entry)