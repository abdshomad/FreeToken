from __future__ import annotations

import os
from functools import partial
from typing import Callable, Generic, TypeVar


def load_dotenv(dotenv_path: str | None = None) -> None:
    """Load key-value pairs from a .env file into os.environ if not already set.

    Stdlib-only implementation so it remains strictly torch-free and safe for the daemon.
    """
    if dotenv_path is None:
        cwd_env = os.path.join(os.getcwd(), ".env")
        if os.path.isfile(cwd_env):
            dotenv_path = cwd_env
        else:
            repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            repo_env = os.path.join(repo_root, ".env")
            if os.path.isfile(repo_env):
                dotenv_path = repo_env

    if not dotenv_path or not os.path.isfile(dotenv_path):
        return

    try:
        with open(dotenv_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, val = line.split("=", 1)
                key = key.strip()
                val = val.strip()
                if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
                    val = val[1:-1]
                if key and key not in os.environ:
                    os.environ[key] = val
    except Exception:
        pass


def load_secrets(secrets_dir: str | None = None) -> None:
    """Load secrets from .secrets/ directory (e.g. HF_TOKEN file or key-value files).

    Stdlib-only implementation.
    """
    if secrets_dir is None:
        candidates = [
            os.path.join(os.getcwd(), ".secrets"),
            os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), ".secrets"),
        ]
        for candidate in candidates:
            if os.path.isdir(candidate):
                secrets_dir = candidate
                break

    if not secrets_dir or not os.path.isdir(secrets_dir):
        return

    try:
        # Check specific HF token file names
        for hf_name in ("HF_TOKEN", "hf_token", "HUGGING_FACE_HUB_TOKEN"):
            token_path = os.path.join(secrets_dir, hf_name)
            if os.path.isfile(token_path):
                with open(token_path, "r", encoding="utf-8") as f:
                    token = f.read().strip()
                if token:
                    if "HF_TOKEN" not in os.environ:
                        os.environ["HF_TOKEN"] = token
                    if "HUGGING_FACE_HUB_TOKEN" not in os.environ:
                        os.environ["HUGGING_FACE_HUB_TOKEN"] = token

        # Check any files or .env files in .secrets/
        for fname in os.listdir(secrets_dir):
            fpath = os.path.join(secrets_dir, fname)
            if os.path.isfile(fpath):
                if fname.endswith(".env") or fname == ".env":
                    load_dotenv(fpath)
                elif fname.isupper() and fname not in os.environ:
                    with open(fpath, "r", encoding="utf-8") as f:
                        val = f.read().strip()
                    if val and "\n" not in val and "=" not in val:
                        os.environ[fname] = val
    except Exception:
        pass


# Auto-load .env and .secrets before reading ENV variables
load_dotenv()
load_secrets()


class BaseEnv:
    def _init(self, name: str) -> None:
        raise NotImplementedError


T = TypeVar("T")


class EnvVar(BaseEnv, Generic[T]):
    def __init__(self, default_value: T, fn: Callable[[str], T]):
        self.value = default_value
        self.fn = fn
        super().__init__()

    def _init(self, name: str) -> None:
        env_value = os.getenv(name)
        if env_value is not None:
            try:
                self.value = self.fn(env_value)
            except Exception:
                pass

    def __bool__(self):
        return self.value

    def __str__(self):
        return str(self.value)


_TO_BOOL = lambda x: x.lower() in ("1", "true", "yes")


def _PARSE_MEM_BYTES(mem: str) -> int:
    mem = mem.strip().upper()
    if not mem[-1].isalpha():
        return int(mem)
    if mem.endswith("B"):
        mem = mem[:-1]
    UNIT_MAP = {"K": 1024, "M": 1024**2, "G": 1024**3}
    return int(float(mem[:-1]) * UNIT_MAP[mem[-1]])


ENV_PREFIX = "FREETOKEN_"
EnvInt = partial(EnvVar[int], fn=int)
EnvFloat = partial(EnvVar[float], fn=float)
EnvBool = partial(EnvVar[bool], fn=_TO_BOOL)
EnvOption = partial(EnvVar[bool | None], fn=_TO_BOOL, default_value=None)
EnvMem = partial(EnvVar[int], fn=_PARSE_MEM_BYTES)
EnvStr = partial(EnvVar[str], fn=str)


class EnvClassSingleton:
    _instance: EnvClassSingleton | None = None

    # shell
    SHELL_MAX_TOKENS = EnvInt(2048)
    # None = unset -> resolved from the model's generation_config.json sampling defaults
    # (sglang's sampling_defaults='model'); set the env var to override.
    SHELL_TOP_K = EnvInt(None)
    SHELL_TOP_P = EnvFloat(None)
    SHELL_TEMPERATURE = EnvFloat(None)

    # backend runtime
    FLASHINFER_USE_TENSOR_CORES = EnvOption()
    DISABLE_OVERLAP_SCHEDULING = EnvBool(False)
    PYNCCL_MAX_BUFFER_SIZE = EnvMem(1024**3)
    # GatedDeltaNet recurrent (SSM) state dtype: float32 (default) | bfloat16 | float16.
    # fp32 matches the Qwen3.x configs (mamba_ssm_dtype); fp16/bf16 halves the GDN state
    # pool at some precision cost on the long recurrence (mirrors SGLang's mamba_ssm_dtype).
    MAMBA_SSM_DTYPE = EnvStr("float32")

    def __new__(cls):
        # single instance
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self) -> None:
        for attr_name in dir(self):
            if attr_name.startswith("_"):
                continue
            attr_value = getattr(self, attr_name)
            assert isinstance(attr_value, BaseEnv)
            attr_value._init(f"{ENV_PREFIX}{attr_name}")


ENV = EnvClassSingleton()
