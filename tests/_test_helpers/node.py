from abc import ABC
import hashlib
import json
import os
from typing import (
    Dict,
    List,
    Optional,
)
import time
import urllib3

import docker
from docker.errors import (
    ImageNotFound,
    NotFound
)

from cfx_account import Account
from cfx_utils.types import Drip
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
     
MANAGED_LABEL_KEY = "conflux_web3.test_node"
MANAGED_LABEL_VALUE = "local"
CONFIG_DIGEST_LABEL_KEY = "conflux_web3.config_digest"


def _compute_volumes_digest(volumes: Dict[str, Dict[str, str]]) -> str:
    hasher = hashlib.sha256()
    for source, spec in sorted(volumes.items(), key=lambda item: item[1]["bind"]):
        hasher.update(spec["bind"].encode("utf-8"))
        hasher.update(b"\0")
        hasher.update(spec.get("mode", "rw").encode("utf-8"))
        hasher.update(b"\0")
        with open(source, "rb") as f:
            hasher.update(f.read())
        hasher.update(b"\0")
    return hasher.hexdigest()


def _is_managed_container(container) -> bool:
    labels = (container.attrs or {}).get("Config", {}).get("Labels") or {}
    return labels.get(MANAGED_LABEL_KEY) == MANAGED_LABEL_VALUE


def _container_matches(
    client: docker.client.DockerClient,
    container,
    image_name: str,
    volumes: Dict[str, Dict[str, str]],
    internal_port: int,
    host_ip: str,
    host_port: int,
    config_digest: str,
) -> bool:
    if container.status != "running":
        return False

    attrs = container.attrs or {}
    config = attrs.get("Config", {})
    labels = config.get("Labels") or {}
    if (
        labels.get(MANAGED_LABEL_KEY) != MANAGED_LABEL_VALUE
        or labels.get(CONFIG_DIGEST_LABEL_KEY) != config_digest
    ):
        return False

    if config.get("Image") != image_name:
        return False

    try:
        expected_image = client.images.get(image_name)
    except ImageNotFound:
        return False
    if attrs.get("Image") != expected_image.id:
        return False

    actual_mounts = {
        (
            os.path.realpath(mount.get("Source", "")),
            mount.get("Destination"),
            bool(mount.get("RW")),
        )
        for mount in attrs.get("Mounts", [])
    }
    for source, spec in volumes.items():
        expected_mount = (
            os.path.realpath(source),
            spec["bind"],
            spec.get("mode", "rw") != "ro",
        )
        if expected_mount not in actual_mounts:
            return False

    port_bindings = (attrs.get("HostConfig", {}).get("PortBindings") or {}).get(
        f"{internal_port}/tcp"
    ) or []
    return any(
        binding.get("HostIp") == host_ip and str(binding.get("HostPort")) == str(host_port)
        for binding in port_bindings
    )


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
    if res.status != 200:
        raise urllib3.exceptions.HTTPError(f"Unexpected HTTP status: {res.status}")
    body = json.loads(res.data)
    if not isinstance(body, dict) or "result" not in body:
        raise ValueError(f"Unexpected cfx_getStatus response: {body!r}")
    return body["result"]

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
        config_digest = _compute_volumes_digest(DEV_VOLUMES)
        container = get_existed_container(self._client, self._node_name)
        
        if container and _container_matches(
            self._client,
            container,
            self._image_name,
            DEV_VOLUMES,
            INTERNAL_PORT,
            LOCAL_HOST,
            host_port,
            config_digest,
        ):
            self._container = container
        else:
            if container:
                if not _is_managed_container(container):
                    raise RuntimeError(
                        f"Existing container {self._node_name!r} is not managed by "
                        f"python-conflux-sdk tests (missing label "
                        f"{MANAGED_LABEL_KEY}={MANAGED_LABEL_VALUE}); remove it manually "
                        f"(`docker rm -f {self._node_name}`) or use a different node_name."
                    )
                container.remove(force=True)  # type: ignore
            pull_image(self._client, self._image_name)
            self._container = self._client.containers.run(self._image_name, 
                                                        name=self._node_name, 
                                                        detach=True, 
                                                        # auto_remove=True,
                                                        labels={
                                                            MANAGED_LABEL_KEY: MANAGED_LABEL_VALUE,
                                                            CONFIG_DIGEST_LABEL_KEY: config_digest,
                                                        },
                                                        volumes=DEV_VOLUMES,  # type: ignore
                                                        ports={
                                                            f"{INTERNAL_PORT}/tcp": (LOCAL_HOST, host_port)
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
        last_error: Optional[Exception] = None

        for _ in range(max_try):
            try:
                status = connect_to_server(self.url)
            except (urllib3.exceptions.HTTPError, OSError) as err:
                last_error = err
                time.sleep(interval)
                continue

            last_error = None
            if (
                not isinstance(status, dict)
                or "latestConfirmed" not in status
                or "latestState" not in status
            ):
                raise ValueError(f"Malformed cfx_getStatus response: {status!r}")
            try:
                latest_confirmed = int(status["latestConfirmed"], 16)
                latest_state = int(status["latestState"], 16)
            except (TypeError, ValueError) as err:
                raise ValueError(
                    f"Malformed epoch fields in cfx_getStatus: {status!r}"
                ) from err

            if latest_confirmed >= 1 and latest_state >= 1:
                break
            time.sleep(interval)
        else:
            if last_error is not None:
                raise ConnectionError("Not connected to node") from last_error
            raise ConnectionError("Node did not reach latestConfirmed >= 1 and latestState >= 1")
        return self._wait_for_embedded_tx_finished()
    
    def _wait_for_embedded_tx_finished(self):
        w3 = Web3(Web3.HTTPProvider(self.url))
        account = w3.account.from_key(self.secrets[0], w3.cfx.chain_id)
        w3.wallet.add_account(account)

        target_accounts = 10
        min_balance = Drip(10**18)
        fund_amount = 100 * 10**18

        accounts = list(w3.cfx.accounts)
        for _ in range(target_accounts - len(accounts)):
            accounts.append(w3.manager.request_blocking("cfx_newAccount", ["123"]))

        managed_accounts = accounts[:target_accounts]
        for addr in managed_accounts:
            w3.manager.request_blocking("cfx_unlockAccount", [addr, "123", "0x0"])

        nonce = w3.cfx.get_next_nonce(account.address)
        last_tx_hash = None
        for addr in managed_accounts:
            if w3.cfx.get_balance(addr) < min_balance:
                last_tx_hash = w3.cfx.send_transaction({
                    "from": account.address,
                    "to": addr,
                    "value": fund_amount,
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
                                                            f"{INTERNAL_PORT}/tcp": (LOCAL_HOST, TESTNET_HOST_PORT) # use a different port on host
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
