from abc import ABC
import json
import os
from typing import (
    Dict,
    List,
)
import time
import urllib3

import docker
from docker.errors import (
    ImageNotFound,
    NotFound
)

from cfx_account import Account
from conflux_web3 import (
    Web3,
)
from conflux_web3._utils.decorators import (
    cached_property,
)
from tests._test_helpers.ENV_SETTING import (
    DEV_IMAGE_FULL_NAME,
    TESTNET_IMAGE_FULL_NAME,
    LOCAL_NODE_NAME,
    TESTNET_NODE_NAME,
    LOCAL_HOST,
    INTERNAL_PORT,
    DEV_VOLUMES,
    VOLUMES,
    TESTNET_HOST_PORT
)

def setup_docker_env(client: docker.client.DockerClient, image_name:str, node_name: str):
    try:
        client.images.get(image_name)
    except ImageNotFound:
        client.images.pull(image_name)
    
    # remove the container if existence
    try:
        container = client.containers.get(node_name)
        container.remove(force=True)  # type: ignore
        time.sleep(10)
    except NotFound:
        pass # do nothing
    
def pull_image(client: docker.client.DockerClient, image_name:str):
    try:
        client.images.get(image_name)
    except ImageNotFound:
        client.images.pull(image_name)
    
def get_existed_container(client: docker.client.DockerClient, node_name: str):

    # remove the container if existence
    try:
        container = client.containers.get(node_name)
        # container.remove(force=True)  # type: ignore
        return container
    except NotFound:
        return None
     
def connect_to_server(url: str):
    # http = urllib3.PoolManager()
    payload = {
        "method": "cfx_getStatus",
        "params": [],
        "jsonrpc": "2.0",
        "id": 1,
    }
    header = {
        "Content-Type": "application/json"
    }
    data = json.dumps(payload)
    http = urllib3.PoolManager()
    res = http.request('POST', url, body=data, headers=header, retries=False)
    result = json.loads(res.data)["result"]
    
    return result

class BaseNode(ABC):
    _url: str
    
    @property
    def url(self) -> str:
        return self._url

    def secrets(self) -> List[str]:
        return []
    
    def exit(self):
        pass

class LocalNode(BaseNode):
    """ using docker to start a private local node.
    if container with node_name (default as "python-sdk-env") already exists, no extra work needs be done
    else pull image and create environment
    """
    def __init__(self, image_name: str=DEV_IMAGE_FULL_NAME, node_name: str=LOCAL_NODE_NAME, index: int=0):
        self._image_name = image_name
        self._node_name = node_name
        host_port = INTERNAL_PORT + index
        self._url = f"http://{LOCAL_HOST}:{host_port}"
        self._client = docker.from_env()
        container = get_existed_container(self._client, self._node_name)
        
        if container:
            self._container = container
        else:
            pull_image(self._client, self._image_name)
            self._container = self._client.containers.run(self._image_name, 
                                                        name=self._node_name, 
                                                        detach=True, 
                                                        # auto_remove=True,
                                                        volumes=DEV_VOLUMES,  # type: ignore
                                                        ports={
                                                            f"{INTERNAL_PORT}/tcp": f"{host_port}"
                                                        })  # type: ignore
        self._wait_for_start()

    @cached_property
    def secrets(self) -> List[str]:
        raw = self._container.exec_run("cat genesis_secret.txt").output.decode("utf-8")  # type: ignore
        secrets = [line.strip() for line in raw.splitlines() if line.strip()]
        return secrets
    
    def _wait_for_start(self):
        interval = 1
        max_try = 120
        print("starting test node")
        # time.sleep(10)
        
        for _ in range(max_try):
            try:
                status = connect_to_server(self.url)
                if int(status["latestConfirmed"], 16) >= 1:
                    break
            except Exception:
                pass
            time.sleep(interval)
        else:
            raise ConnectionError("Not connected to node")
        return self._wait_for_embedded_tx_finished()
    
    def _wait_for_embedded_tx_finished(self):
        w3 = Web3(Web3.HTTPProvider(self.url))
        account = w3.account.from_key(self.secrets[0], w3.cfx.chain_id)
        w3.wallet.add_account(account)

        existing = list(w3.cfx.accounts)
        if len(existing) >= 10:
            return

        nonce = w3.cfx.get_next_nonce(account.address)
        last_tx_hash = None
        for _ in range(10 - len(existing)):
            new_addr = w3.manager.request_blocking("cfx_newAccount", ["123"])
            w3.manager.request_blocking("cfx_unlockAccount", [new_addr, "123", "0x0"])
            last_tx_hash = w3.cfx.send_transaction({
                "from": account.address,
                "to": new_addr,
                "value": 100 * 10**18,
                "nonce": nonce,
            })
            nonce += 1

        if last_tx_hash is not None:
            last_tx_hash.executed()
    
    def exit(self):
        if self._container:
            self._container.remove(force=True)  # type: ignore
        if self._client:
            self._client.close()

class LocalTestnetNode(LocalNode):
    def __init__(self,
        image_name: str=TESTNET_IMAGE_FULL_NAME,
        node_name: str=TESTNET_NODE_NAME,
        volumes: Dict[str, Dict[str, str]]=VOLUMES):
        self._image_name = image_name
        self._node_name = node_name
        self._url = f"http://{LOCAL_HOST}:{TESTNET_HOST_PORT}"
        self._client = docker.from_env()
        container = get_existed_container(self._client, self._node_name)
        if container:
            self._container = container
        else:
            pull_image(self._client, self._image_name)
            self._container = self._client.containers.run(self._image_name, 
                                                        name=self._node_name, 
                                                        detach=True, 
                                                        # auto_remove=True,
                                                        volumes=volumes,  # type: ignore
                                                        ports={
                                                            f"{INTERNAL_PORT}/tcp": f"{TESTNET_HOST_PORT}" # use a different port on host
                                                        })  # type: ignore
            self._wait_for_start()
    
    @cached_property
    def secrets(self) -> List[str]:
        secrets = []
        return secrets 
    
    def _wait_for_embedded_tx_finished(self):
        return

class RemoteTestnetNode(BaseNode):
    def __init__(self) -> None:
        self._url = os.environ.get("TESTNET_URL", None) or 'https://test.confluxrpc.com'
    
    @cached_property
    def secrets(self) -> List[str]:
        testnet_secret = os.environ.get("TESTNET_SECRET", None)
        if not testnet_secret:
            return []
        return [testnet_secret]
