"""Runtime configuration, read from the environment of each job."""

import os

# Base URL of the broker's REST API. The local mock listens on port 8650.
BASE_URL = os.environ.get("BROKERAUTH_BASE_URL", "http://127.0.0.1:8650")

# JSON file holding {"api_key": ..., "api_secret": ...}. Operations replace
# this file when the key pair is rotated in the broker's developer console.
CREDENTIALS_PATH = os.environ.get(
    "BROKERAUTH_CREDENTIALS", "/etc/brokerauth/credentials.json"
)

# Directory where brokerauth may keep state shared by the jobs on this host.
STATE_DIR = os.environ.get("BROKERAUTH_STATE_DIR", "/var/lib/brokerauth")
