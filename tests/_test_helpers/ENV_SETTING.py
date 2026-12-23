import json
import os

TAG = "3.2.0"
TESTNET_TAG = "2.3.0-3-testnet"
REPO_NAME = "confluxchain/conflux-rust"
DEV_IMAGE_FULL_NAME = f"{REPO_NAME}:{TAG}"
TESTNET_IMAGE_FULL_NAME = f"{REPO_NAME}:{TESTNET_TAG}"
LOCAL_NODE_NAME = "python-sdk-env"
TESTNET_NODE_NAME = "python-sdk-env-testnet"
LOCAL_HOST = "127.0.0.1"
INTERNAL_PORT = 12537
TESTNET_HOST_PORT = 12637

DEV_CONFIG_DIR = os.path.join(
    os.path.dirname(__file__),
    "dev"
)
DEV_VOLUMES = {
    os.path.join(DEV_CONFIG_DIR, "conflux.toml"): {
        "bind": "/root/run/conflux.toml",
        "mode": "ro",
    },
    os.path.join(DEV_CONFIG_DIR, "genesis_secret.txt"): {
        "bind": "/root/run/genesis_secret.txt",
        "mode": "ro",
    },
    os.path.join(DEV_CONFIG_DIR, "initial_nodes.json"): {
        "bind": "/root/run/initial_nodes.json",
        "mode": "ro",
    },
}

TESTNET_CONFIG_DIR = os.path.join(
    os.path.dirname(__file__), 
    "testnet"
)
VOLUMES = {
    TESTNET_CONFIG_DIR: {
        "bind": "/root/run",
        "mode": "rw",
    }
}

HELPER_DIR = os.path.dirname(__file__)
